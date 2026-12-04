"""Engineering parity on exact historical fixture, no outcome scoring."""
import os,sys,time,subprocess,tempfile
from pathlib import Path
import btr_fixture as fx
import dataset as d
import model as b
import compute as c
import peu_supervised as peu
import supervisor as rs
import btr_resident as resident
LAB=Path(__file__).resolve().parent
def fit(mode,arm,groups,seed):
    start=time.monotonic_ns();cpu=time.process_time_ns()
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        nbytes=0
        for g in groups:
            raw=b.dump(g)+b"\n";inp.write(raw);nbytes+=len(raw)
        inp.seek(0)
        proc=subprocess.run([sys.executable,str(LAB/"btr_fit_worker.py"),mode,arm,str(seed)],stdin=inp,stdout=out,stderr=err,env={"LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONHASHSEED":"0"},timeout=90)
        if proc.returncode:
            err.seek(0);raise RuntimeError("fit failed: "+err.read(1000).decode(errors="replace"))
        out.seek(0);raw=out.read(2*1024**2+1)
        if len(raw)>2*1024**2:raise ValueError("fit output cap")
        x=d.load(raw.rstrip(b"\n"));a=x.pop("artifact")
        if peu.admit(a)!=x["artifact_sha256"] or x["storage"]["input_bytes"]!=nbytes:raise ValueError("fit binding")
        x["parent_wall_ns"]=time.monotonic_ns()-start;x["parent_cpu_ns"]=time.process_time_ns()-cpu
        return a,x
def latency(rows):
    vals=[r["decision_ns"]/1e6 for r in rows]
    return {"attempts":len(rows),"valid":sum(r["status"]=="ok" for r in rows),"timeouts":sum(r["status"]=="timeout" for r in rows),"invalid":sum(r["status"]=="invalid" for r in rows),"p50_ms":rs.nearest(vals,.5),"p95_ms":rs.nearest(vals,.95),"p99_ms":rs.nearest(vals,.99)}
def bench(a,views,mode):
    cal={"slope":1.,"offset":0.}
    refs=[d.dump(c.predict(a,v,cal,mode)[0]) for v in views]
    rows=[];fresh=[];warm=[];parity=0;fresh_parity=0
    with resident.Resident(a,mode,cal) as session:
        for i in range(4):
            q=session.decide(views[i%len(views)]);warm.append(q)
            if q["status"]=="ok" and d.dump(q["result"]["prediction"])!=refs[i%len(views)]:raise AssertionError("warm parity")
            if session.dead:break
        for i,v in enumerate(views):
            if session.dead:rows.append({"status":"unavailable","decision_ns":0,"parent_cpu_ns":0,"worker_cpu_ns":0,"cpu_imputed":False,"request_bytes":0,"response_bytes":0})
            else:
                q=session.decide(v);rows.append(q)
                if q["status"]=="ok":
                    if d.dump(q["result"]["prediction"])!=refs[i]:raise AssertionError("resident prediction drift")
                    parity+=1
    # Separate sessions; no fresh worker concurrently alive during resident RSS samples.
    for i,v in enumerate(views):
        q=peu.launch(mode,a,v,cal);fresh.append(q)
        if q["status"]=="ok":
            if d.dump(q["result"]["prediction"])!=refs[i]:raise AssertionError("fresh prediction drift")
            fresh_parity+=1
    # Unattempted requests after fatal failure separately retained, not zero-latency samples.
    attempted=[r for r in rows if r["status"]!="unavailable"]
    res=latency(attempted);res.update({"scheduled":len(views),"unavailable":len(rows)-len(attempted),"parity":parity,"parent_cpu_ns":sum(r["parent_cpu_ns"] for r in warm+rows),"worker_cpu_ns":sum(r["worker_cpu_ns"] for r in warm+rows),"imputed":sum(r["cpu_imputed"] for r in warm+rows),"session":session.summary(),"warmup":latency(warm)})
    cold=latency(fresh);cold.update({"parity":fresh_parity,"cold_p95_ms":rs.nearest([r["cold_ns"]/1e6 for r in fresh],.95),"offered_artifact_payload_bytes":len(d.dump(a))*len(fresh),"worker_cpu_ns":sum(r["result"]["metrics"]["cpu_ns"] if r["status"]=="ok" else r["cold_ns"]+r["decision_ns"]+r["cleanup_ns"] for r in fresh),"cpu_imputed":sum(r["status"]!="ok" for r in fresh)})
    return {"mode":mode,"resident":res,"fresh":cold,"calibration":cal,"all_resident_valid":parity==len(views),"full_qualification":False}
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    groups,views=fx.replay();print("BTR_HEADER "+d.dump({"historical_manifest":fx.MANIFEST,"inventory":fx.INVENTORY,"new_families":0,"train_snapshots":len(groups),"train_rows":sum(len(g["rows"]) for g in groups),"selection_views":len(views),"seed":0,"no_outcome_scoring":True}).decode(),flush=True)
    artifacts={}
    for arm in ("A-001","B0"):
        a,base=fit("dense",arm,groups,0);new,stream=fit("bounded",arm,groups,0)
        if d.dump(a)!=d.dump(new) or base["fold"]!=stream["fold"] or base["storage"]["input_sha256"]!=stream["storage"]["input_sha256"]:raise AssertionError("exact artifact/OOF/input parity")
        artifacts[arm]=new
        print("BTR_FIT "+d.dump({"arm":arm,"seed":0,"artifact_exact":True,"dense":base,"bounded":stream}).decode(),flush=True)
    if artifacts["A-001"]["risk_heads"]!=artifacts["B0"]["risk_heads"]:raise AssertionError("risk parity")
    for mode in ("pooled","context","direct"):
        print("BTR_RESIDENT "+d.dump(bench(artifacts["B0" if mode=="direct" else "A-001"],views,mode)).decode(),flush=True)
    print("PASS BTR-001 bounded fit parity and resident feasibility diagnostics; no full qualification or scientific decision",flush=True)
if __name__=="__main__":main()
