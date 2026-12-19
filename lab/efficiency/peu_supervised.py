"""Owner-local adapter: reuse RS-001 transport/deadline and EI-001 policy."""
import os,sys,time,subprocess,tempfile,shutil
from pathlib import Path
import data as dev
import dataset as d
import model as b
import pilot_model as p
import supervisor as rs
import evaluator as e
import risk
import compute as c
LAB=Path(__file__).resolve().parent
LIMIT=rs.LIMIT
def admit(a):
    if type(a) is not dict or set(a)!={"schema","arm","variant","seed","core","risk_heads","contexts"} or a["schema"]!=c.SCHEMA or a["arm"] not in ("A-001","B0") or a["variant"]!="compact" or type(a["seed"]) is not int or a["seed"] not in range(5):raise ValueError("artifact")
    core=a["core"]
    if (core.get("arm"),core.get("variant"),core.get("seed"))!=(a["arm"],a["variant"],a["seed"]):raise ValueError("core binding")
    # Reuse the historic shape checker without changing its seed-0 admission rule.
    rs.admit({**core,"seed":0})
    if not e.matrix(a["risk_heads"],5,99+risk.EXTRA_CONTEXT):raise ValueError("risk heads")
    ctx=a["contexts"]
    if type(ctx) is not list or len(ctx)!=(5 if a["arm"]=="A-001" else 0):raise ValueError("context count")
    for m in ctx:
        if type(m) is not dict or set(m)!=set(c.CONTEXTS):raise ValueError("context fields")
        for banks in m.values():
            if type(banks) is not list or len(banks)!=3 or any(v is not None and not e.matrix(v,64,3) for v in banks):raise ValueError("context shape")
    raw=d.dump(a)
    if len(raw)>LIMIT:raise ValueError("artifact cap")
    return d.digest(raw)
def valid_cal(cal):
    if cal is not None and (type(cal) is not dict or set(cal)!={"slope","offset"} or not e.numeric(cal["slope"]) or not e.numeric(cal["offset"]) or cal["slope"] not in risk.SLOPES or cal["offset"] not in risk.OFFSETS):raise ValueError("calibration")
def validate(a,view,cal,mode,result):
    if type(result) is not dict or set(result)!={"metrics","prediction"}:raise ValueError("envelope")
    x=result["prediction"];m=result["metrics"]
    keys={"active_transitions","reference_active_transitions","context","fallback_member_steps","core_ns","risk_ns","calibration_selection_ns","serialization_ns","prediction_bytes","cpu_ns","rss_bytes","abi"}
    if type(m) is not dict or set(m)!=keys or any(type(m[k]) is not int or m[k]<0 for k in keys-{"context"}) or m["abi"]<3 or m["rss_bytes"]<=0 or m["cpu_ns"]<=0:raise ValueError("diagnostic schema")
    if type(x) is not dict or set(x)!={"raw","head","calibrated","choice"}:raise ValueError("prediction schema")
    e.validate_output(a["arm"],x["raw"],view)
    expect=c.probabilities(a,view)
    if x["head"]!=expect or x["calibrated"]!=[risk.calibrated(q,cal) for q in expect] or x["choice"]!=b.choose(risk.scores_with(x["raw"],x["calibrated"])):raise ValueError("risk/choice binding")
    if m["prediction_bytes"]!=len(d.dump(x)):raise ValueError("serialization count")
    if a["arm"]=="A-001":
        n,cached=c.transition_counts(x["raw"]);z=c.context(b.encode(view))
        fallback=sum(v is None for member in a["contexts"] for v in member[z]) if mode=="context" else 0
        if (m["active_transitions"],m["reference_active_transitions"],m["context"],m["fallback_member_steps"])!=(n if mode=="reference" else cached,n,z,fallback):raise ValueError("operation accounting")
    elif (m["active_transitions"],m["reference_active_transitions"],m["context"],m["fallback_member_steps"])!=(0,0,None,0):raise ValueError("direct accounting")
def launch(mode,a=None,view=None,cal=None,deadline_ms=100):
    if mode!="hang":
        if mode not in ("pooled","context","direct","reference"):raise ValueError("mode")
        admit(a);b.encode(view);valid_cal(cal)
        if (a["arm"]=="B0")!=(mode=="direct"):raise ValueError("arm/mode")
    cold_start=time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix="wam-peu-") as directory:
        stage=Path(directory)
        paths=((LAB/"worker.py","entry.py"),(LAB/"compute.py","compute.py"),(dev.ROOT/"lab/remediation/risk.py","risk.py"),(dev.ROOT/"lab/pilot/pilot_model.py","pilot_model.py"),(dev.ROOT/"lab/comparators/model.py","model.py"),(dev.ROOT/"lab/custody/sandbox_entry.py","sandbox_entry.py"))
        for src,name in paths:
            shutil.copyfile(src,stage/name);(stage/name).chmod(0o400)
        stage.chmod(0o500);proc=None
        try:
            with tempfile.TemporaryFile() as err:
                proc=subprocess.Popen([sys.executable,"-I","-S","-B",str(stage/"entry.py"),"hang" if mode=="hang" else "infer"],cwd=stage,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,close_fds=True,bufsize=0)
                rs.ready(proc,time.monotonic_ns()+3_000_000_000)
                start=time.monotonic_ns();cold=start-cold_start;deadline=start+int(deadline_ms*1e6)
                try:
                    raw=d.dump({"artifact":a,"view":view,"calibration":cal,"mode":mode} if mode!="hang" else {})
                    if len(raw)>LIMIT:raise rs.Stop("invalid")
                    response=rs.exchange(proc,raw,deadline)
                    try:
                        result=d.load(response);validate(a,view,cal,mode,result)
                    except (ValueError,TypeError,KeyError):raise rs.Stop("invalid")
                    elapsed=time.monotonic_ns()-start
                    if time.monotonic_ns()>deadline:raise rs.Stop("timeout")
                    return {"status":"ok","cold_ns":cold,"decision_ns":elapsed,"result":result,"cleanup_ns":0}
                except rs.Stop as stop:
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
