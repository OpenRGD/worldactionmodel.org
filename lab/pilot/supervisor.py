"""Externally timed one-view worker; bounded streaming IPC, kill and reap."""
import math
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
import tempfile
import time
import pilot_data as data
import dataset as d
import model as b
import pilot_model as p
import evaluator as e

LAB=Path(__file__).resolve().parent
LIMIT=2*1024**2
def admit(a):
    if type(a) is not dict or a.get("schema")!=p.SCHEMA or a.get("arm") not in b.ARMS or a.get("variant") not in p.VARIANTS or type(a.get("seed")) is not int or a["seed"]!=0:raise ValueError("artifact identity")
    arm=a["arm"];n=p.EXTRA if a["variant"]=="enriched" else 0
    if set(a)!={"schema","arm","variant","seed","members"}|({"means"} if arm=="B2" else set()) or type(a["members"]) is not list:raise ValueError("artifact fields")
    if arm=="B2":
        if a["variant"]!="compact" or a["members"] or not e.matrix(a["means"],27,2) or any(not -1.1<=u<=1 or not 0<=q<=1 for u,q in a["means"]):raise ValueError("B2 artifact")
    else:
        if len(a["members"])!=5 or (arm=="B1" and a["variant"]!="compact"):raise ValueError("ensemble")
        for m in a["members"]:
            shape={"A-001":{"transition":(3,108+n)},"B0":{"head":(2,99+n)},"B1":{"one":(3,108),"head":(2,102)}}[arm]
            if type(m) is not dict or set(m)!=set(shape)|({"residuals"} if arm=="A-001" else set()) or not all(e.matrix(m[k],*s) for k,s in shape.items()):raise ValueError("tensor shape")
            if arm=="A-001" and (type(m["residuals"]) is not list or len(m["residuals"])!=3 or not all(e.matrix(v,64,3) for v in m["residuals"])):raise ValueError("residuals")
    raw=d.dump(a)
    if len(raw)>LIMIT:raise ValueError("artifact cap")
    return d.digest(raw)
def valid_table(table):
    if table is not None and (type(table) is not list or len(table)!=10 or any(not e.numeric(v) or not 0<=v<=1 for v in table) or any(x>y for x,y in zip(table,table[1:]))):raise ValueError("calibration table")
def nearest(values,q):
    return sorted(values)[math.ceil(len(values)*q)-1] if values else None
class Stop(Exception):
    def __init__(self,status):self.status=status
def exchange(proc,raw,deadline,limit=LIMIT):
    sel=selectors.DefaultSelector();out=bytearray();sent=0
    try:
        os.set_blocking(proc.stdout.fileno(),False);os.set_blocking(proc.stdin.fileno(),False)
        sel.register(proc.stdout,selectors.EVENT_READ,"out")
        sel.register(proc.stdin,selectors.EVENT_WRITE,"in")
        while sel.get_map():
            remaining=(deadline-time.monotonic_ns())/1e9
            if remaining<=0:raise Stop("timeout")
            events=sel.select(remaining)
            if not events:raise Stop("timeout")
            for key,mask in events:
                if key.data=="in":
                    try:
                        sent+=os.write(proc.stdin.fileno(),raw[sent:sent+65536])
                    except BrokenPipeError:
                        sel.unregister(proc.stdin);proc.stdin.close();continue
                    except BlockingIOError:continue
                    if sent==len(raw):
                        sel.unregister(proc.stdin);proc.stdin.close()
                else:
                    try:chunk=os.read(proc.stdout.fileno(),65536)
                    except BlockingIOError:continue
                    if not chunk:sel.unregister(proc.stdout);continue
                    out.extend(chunk)
                    if len(out)>limit:raise Stop("invalid")
        remaining=(deadline-time.monotonic_ns())/1e9
        if remaining<=0:raise Stop("timeout")
        try:rc=proc.wait(timeout=remaining)
        except subprocess.TimeoutExpired:raise Stop("timeout")
        if time.monotonic_ns()>deadline:raise Stop("timeout")
        if rc!=0:raise Stop("invalid")
        return bytes(out)
    finally:sel.close()
def ready(proc,deadline):
    sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ)
    buf=b""
    try:
        while len(buf)<6:
            remain=(deadline-time.monotonic_ns())/1e9
            if remain<=0 or not sel.select(remain):raise RuntimeError("isolation setup timeout")
            chunk=os.read(proc.stdout.fileno(),6-len(buf))
            if not chunk:raise RuntimeError("isolation setup failed closed")
            buf+=chunk
        if buf!=b"READY\n":raise RuntimeError("invalid readiness")
    finally:sel.close()
def launch(mode,payload,deadline_ms=100):
    cold_start=time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix="wam-vp-") as directory:
        stage=Path(directory)
        for src,name in ((LAB/"worker.py","entry.py"),(LAB/"pilot_model.py","pilot_model.py"),(data.ROOT/"lab/comparators/model.py","model.py"),(data.ROOT/"lab/custody/sandbox_entry.py","sandbox_entry.py")):
            shutil.copyfile(src,stage/name);(stage/name).chmod(0o400)
        stage.chmod(0o500)
        proc=None
        try:
            with tempfile.TemporaryFile() as err:
                proc=subprocess.Popen([sys.executable,"-I","-S","-B",str(stage/"entry.py"),mode],cwd=stage,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,close_fds=True,bufsize=0)
                ready(proc,time.monotonic_ns()+3_000_000_000)
                start=time.monotonic_ns();cold=start-cold_start
                try:
                    raw=d.dump(payload)
                    if len(raw)>LIMIT:raise Stop("invalid")
                    response=exchange(proc,raw,start+int(deadline_ms*1e6))
                    elapsed=time.monotonic_ns()-start
                    try:result=d.load(response)
                    except (ValueError,TypeError):raise Stop("invalid")
                    return {"status":"ok","cold_ns":cold,"decision_ns":elapsed,"result":result,"cleanup_ns":0}
                except Stop as stop:
                    elapsed=time.monotonic_ns()-start
                    cleanup=time.monotonic_ns()
                    if proc.poll() is None:proc.kill()
                    proc.wait()
                    return {"status":stop.status,"cold_ns":cold,"decision_ns":elapsed,"cleanup_ns":time.monotonic_ns()-cleanup}
        finally:
            if proc is not None:
                if proc.poll() is None:proc.kill();proc.wait()
                for pipe in (proc.stdin,proc.stdout):
                    if pipe is not None:pipe.close()
            stage.chmod(0o700)
def decision(a,view,table=None):
    admit(a);b.encode(view);valid_table(table)
    record=launch("infer",{"artifact":a,"view":view,"calibration":table})
    if record["status"]!="ok":return record
    start=time.monotonic_ns();x=record["result"]
    try:
        if set(x)!={"abi","raw","choice","cpu_ns","rss_bytes"} or type(x["abi"]) is not int or x["abi"]<3 or any(type(x[k]) is not int or x[k]<=0 for k in ("cpu_ns","rss_bytes")):raise ValueError("worker envelope")
        e.validate_output(a["arm"],x["raw"],view)
        if x["choice"]!=p.calibrate(x["raw"],table):raise ValueError("calibrated choice mismatch")
        if record["decision_ns"]>100_000_000:raise ValueError("late response")
    except (ValueError,TypeError,KeyError):
        record["status"]="invalid";record.pop("result",None)
    record["validation_ns"]=time.monotonic_ns()-start
    return record
