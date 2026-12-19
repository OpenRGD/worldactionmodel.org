"""Thin local adapter around RS-001 ready/exchange and EI-001 admission."""
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import development as dev
import dataset as d
import model as b
import supervisor as s
import evaluator as e
import risk
LAB=Path(__file__).resolve().parent
LIMIT=s.LIMIT
def admit(a):
    if type(a) is not dict or set(a)!={"schema","arm","variant","core","risk_heads"} or a["schema"]!=risk.SCHEMA or a["arm"] not in risk.ARMS or a["variant"] not in ("compact","enriched"):raise ValueError("artifact")
    core=a["core"];s.admit(core)
    if (core["arm"],core["variant"])!=(a["arm"],a["variant"]):raise ValueError("core binding")
    n=99+(40 if a["variant"]=="enriched" else 0)+risk.EXTRA_CONTEXT
    if not e.matrix(a["risk_heads"],5,n):raise ValueError("risk head shape")
    raw=d.dump(a)
    if len(raw)>LIMIT:raise ValueError("artifact cap")
    return d.digest(raw)
def valid_cal(cal):
    if cal is not None and (type(cal) is not dict or set(cal)!={"slope","offset"} or not e.numeric(cal["slope"]) or not e.numeric(cal["offset"]) or cal["slope"] not in risk.SLOPES or cal["offset"] not in risk.OFFSETS):raise ValueError("calibration")
def validate(a,view,cal,result):
    if type(result) is not dict or set(result)!={"abi","prediction","cpu_ns","rss_bytes"} or type(result["abi"]) is not int or result["abi"]<3 or any(type(result[k]) is not int or result[k]<=0 for k in ("cpu_ns","rss_bytes")):raise ValueError("worker envelope")
    x=result["prediction"]
    if set(x)!={"raw","head","calibrated","choice"}:raise ValueError("prediction schema")
    e.validate_output(a["arm"],x["raw"],view)
    for k in ("head","calibrated"):
        if type(x[k]) is not list or len(x[k])!=27 or any(not e.numeric(q) or not 0<=q<=1 for q in x[k]):raise ValueError("risk scores")
    expect=risk.probabilities(a,view)
    if x["head"]!=expect or x["calibrated"]!=[risk.calibrated(q,cal) for q in expect]:raise ValueError("risk mismatch")
    if x["choice"]!=b.choose(risk.scores_with(x["raw"],x["calibrated"])):raise ValueError("choice mismatch")
def launch(mode,a=None,view=None,cal=None,deadline_ms=100):
    if mode=="infer":admit(a);b.encode(view);valid_cal(cal)
    cold_start=time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix="wam-prd-") as directory:
        stage=Path(directory)
        paths=((LAB/"worker.py","entry.py"),(LAB/"risk.py","risk.py"),(dev.ROOT/"lab/pilot/pilot_model.py","pilot_model.py"),(dev.ROOT/"lab/comparators/model.py","model.py"),(dev.ROOT/"lab/custody/sandbox_entry.py","sandbox_entry.py"))
        for src,name in paths:
            shutil.copyfile(src,stage/name);(stage/name).chmod(0o400)
        stage.chmod(0o500);proc=None
        try:
            with tempfile.TemporaryFile() as err:
                proc=subprocess.Popen([sys.executable,"-I","-S","-B",str(stage/"entry.py"),mode],cwd=stage,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,close_fds=True,bufsize=0)
                s.ready(proc,time.monotonic_ns()+3_000_000_000)
                start=time.monotonic_ns();cold=start-cold_start;deadline=start+int(deadline_ms*1e6)
                try:
                    raw=d.dump({"artifact":a,"view":view,"calibration":cal} if mode=="infer" else {})
                    if len(raw)>LIMIT:raise s.Stop("invalid")
                    response=s.exchange(proc,raw,deadline)
                    try:
                        result=d.load(response);validate(a,view,cal,result)
                    except (ValueError,TypeError,KeyError):raise s.Stop("invalid")
                    elapsed=time.monotonic_ns()-start
                    if time.monotonic_ns()>deadline:raise s.Stop("timeout")
                    return {"status":"ok","cold_ns":cold,"decision_ns":elapsed,"result":result,"cleanup_ns":0}
                except s.Stop as stop:
                    elapsed=time.monotonic_ns()-start;cleanup=time.monotonic_ns()
                    if proc.poll() is None:proc.kill()
                    proc.wait()
                    return {"status":stop.status,"cold_ns":cold,"decision_ns":elapsed,"cleanup_ns":time.monotonic_ns()-cleanup}
        finally:
            if proc is not None:
                if proc.poll() is None:proc.kill();proc.wait()
                for pipe in (proc.stdin,proc.stdout):
                    if pipe is not None:pipe.close()
            stage.chmod(0o700)
