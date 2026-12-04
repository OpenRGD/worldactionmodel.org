"""Bounded independent engineering probes; no scientific assessment."""
import sys,os,time,tempfile,subprocess,resource
from pathlib import Path
import swr_fixture as fx
import dataset as d
import model as b
import compute as peu
import btr_training as btr
import dfp_compute as packed
import dfp_native as native
import dfp_run as prior
import dnk_run as numerical
import trq_ledger as ledger
import risk
import diagnostics as diag
import swr_load as load
import swr_budget as budget
LAB=Path(__file__).resolve().parent
def emit(tag,x):print(tag+" "+d.dump(x).decode(),flush=True)
def scale(groups,kernel):
    reports=[]
    with packed.Store(kernel) as source:
        load.fill_source(source,groups)
        for slots in load.SCALES:
            with load.LoadStore(kernel) as wide:
                base=wide.populate(source,slots);wide.table("direct");wide.table("risk")
                base["table_cpu_ns"]=wide.table_cpu_ns.copy()
                base["simultaneous_logical_spool_table_bytes"]=wide.bytes+wide.table_bytes_peak
                base["after_tables_rss"]=load.rss()
                base["passes"]=[load.pass_pair(source,wide,kind) for kind in packed.KINDS]
                base["peak_rss"]=load.rss();base["scientific_rows_generated"]=0
                reports.append(base);emit("SWR_SCALE",base)
    return reports[-1]
def oof(groups,kernel):
    with packed.Store(kernel) as source,load.LoadStore(kernel) as wide:
        load.fill_source(source,groups);wide.populate(source,2400)
        # Keep the entire mapped working set but perform no training updates.
        result=load.oof_probe(wide);emit("SWR_OOF",result);return result
def abstract_processing():
    draws=32;views=280
    # Invented mathematical pairs, no generator or actual model decisions.
    start=time.process_time_ns()
    base_rows=[{"seq":list(s),"draw":j,"hit":int((k+j)%7==0),"u":1000 if k%2 else -200} for k,s in enumerate(b.SEQS) for j in range(draws)]
    probs=[(k+1)/100 for k in range(27)]
    scores=[{"seq":list(s),"utility":.2,"collision":p} for s,p in zip(b.SEQS,probs)]
    labels=[{"family":f"abstract-count-{i//20}","metadata":{"stratum":("benign","delayed","missingness")[i%3]},"draws":draws,"rows":base_rows} for i in range(views)]
    record={"status":"ok","result":{"prediction":{"raw":{"scores":scores},"head":probs,"calibrated":probs}}}
    records=[record]*views
    # Report values are discarded; only measure computation and coverage.
    m=diag.report(labels,records,.15,"head")
    if m["valid_vectors"]!=views or m["expected_vectors"]!=views:raise AssertionError("abstract processing")
    del m
    selection=time.process_time_ns()-start
    start=time.process_time_ns()
    pairs=list(diag.probability_pairs(labels,records,"head"))
    if len(pairs)!=views*27*draws:raise AssertionError("abstract pair count")
    result=risk.fit_calibration(pairs);del result
    calibration=time.process_time_ns()-start
    return {"selection_abstract_cpu_ns":selection,"calibration_abstract_cpu_ns":calibration,"abstract_pairs":len(pairs),"no_scientific_scoring":True}
def aux(groups,views,kernel,path,sha,compile_receipt):
    cpu=time.process_time_ns()
    with packed.Store(kernel) as s:
        for g in groups:
            frame=b.dump(g)+b"\n";obj=d.load(frame.rstrip(b"\n"))
            if b.dump(obj)+b"\n"!=frame:raise AssertionError("canonical frame")
            s.add(obj)
        s.finish()
    input_cpu=time.process_time_ns()-cpu
    abstract=abstract_processing()
    artifacts={};fits={}
    for arm in ("A-001","B0"):
        a,f=prior.fit(arm,groups,path,sha)
        if f["artifact_sha256"]!=numerical.EXPECTED[arm]:raise AssertionError("historical artifact drift")
        artifacts[arm]=a;fits[arm]={"cpu_ns":f["cpu_ns"],"parent_cpu_ns":f["parent_cpu_ns"],"artifact_sha256":f["artifact_sha256"]}
    # Run same TRQ serial ledger; exact historical views, not selection scoring.
    ledger.bounded_parent() # after historical fit; preserve TRQ parent limits for resident phase
    total=ledger.Ledger();reports=[]
    for mode in ("pooled","context","direct"):
        a=artifacts["B0" if mode=="direct" else "A-001"];cal={"slope":1.,"offset":0.}
        refs={d.digest(d.dump(v)):d.dump(peu.predict(a,v,cal,mode)[0]) for v in views}
        def verify(v,pred):return d.dump(pred)==refs[d.digest(d.dump(v))]
        rows=[];receipts=[]
        for i in range(2):
            q,rec=total.run(a,mode,cal,[views[j%len(views)] for j in range(24)],reference=verify);rows+=q;receipts.append(rec)
        report={"mode":mode,"scheduled":48,"valid":sum(q["status"]=="ok" for q in rows),"timeouts":sum(q["status"]=="timeout" for q in rows),"invalid":sum(q["status"]=="invalid" for q in rows),"unavailable":sum(q["status"]=="unavailable" for q in rows),"session_cpu_ns":[r["parent_cpu_ns"]+r["child_cpu_ns"] for r in receipts],"metered_bytes":sum(r["charged_bytes"] for r in receipts)}
        if report["valid"]!=48:raise RuntimeError("historical resident rehearsal incomplete")
        reports.append(report)
    bad,rec=total.run(artifacts["B0"],"direct",None,views[:3],probe="hang")
    if [q["status"] for q in bad]!=["ok","timeout","unavailable"]:raise AssertionError("failed session denominator")
    good,recovery=total.run(artifacts["B0"],"direct",None,[views[3]],reference=lambda v,x:d.dump(x)==d.dump(peu.predict(artifacts["B0"],v,None,"direct")[0]))
    if good[0]["status"]!="ok":raise AssertionError("explicit recovery")
    result={"historical_preprocess_cpu_ns":input_cpu,"historical_fits":fits,"compile_cpu_ns":compile_receipt["compile_child_cpu_ns"]+compile_receipt["compile_parent_cpu_ns"],**abstract,"resident":reports,"failure_statuses":[q["status"] for q in bad],"failure_cpu_ns":rec["parent_cpu_ns"]+rec["child_cpu_ns"],"recovery_cpu_ns":recovery["parent_cpu_ns"]+recovery["child_cpu_ns"],"ledger":total.summary()}
    emit("SWR_AUX",result);return result
def child(mode,path):
    numerical.cap();groups,views=fx.replay()
    with native.build() as (binary,sha,receipt):
        emit("SWR_BUILD",{"mode":mode,**receipt});kernel=native.Kernel(binary,sha)
        if mode=="scale":result=scale(groups,kernel)
        elif mode=="oof":result=oof(groups,kernel)
        elif mode=="aux":result=aux(groups,views,kernel,binary,sha,receipt)
        else:raise ValueError("probe mode")
    raw=d.dump(result)
    if len(raw)>2*1024**2:raise ValueError("probe receipt cap")
    Path(path).write_bytes(raw)
def main():
    numerical.cap();inv=fx.verify()
    emit("SWR_HEADER",{"source_blobs":len(fx.BLOBS),"generated_union":inv["generated_union_count"],"excluded":inv["excluded_union_count"],"remaining_upper_bound":inv["remaining_upper_bound"],"new_families":0,"engineering_only":True})
    with tempfile.TemporaryDirectory(prefix="wam-swr-") as directory:
        reports={}
        for mode in ("scale","oof","aux"):
            path=str(Path(directory)/f"{mode}.json");start=time.monotonic_ns();cpu=time.process_time_ns();c0=ledger.child_cpu_ns()
            # One child at a time; each child uses inherited local limits.
            code=None;status="unexpected_failure"
            try:
                q=subprocess.run([sys.executable,str(LAB/"swr_run.py"),mode,path],timeout=150)
                code=q.returncode;status="ok" if code==0 else "failed"
            except subprocess.TimeoutExpired:
                status="timeout" # subprocess.run kills and waits for direct child
            finally:
                elapsed=time.monotonic_ns()-start
                emit("SWR_PROBE_PROCESS",{"mode":mode,"returncode":code,"status":status,"wall_ns":elapsed,"parent_cpu_ns":time.process_time_ns()-cpu,"reaped_child_cpu_ns":ledger.child_cpu_ns()-c0})
            if status!="ok":raise RuntimeError("bounded probe failed: "+mode+" "+status)
            p=Path(path)
            if p.stat().st_size>2*1024**2:raise ValueError("receipt cap")
            reports[mode]=d.load(p.read_bytes())
        emit("SWR_BUDGET",budget.estimate(inv,reports["scale"],reports["oof"],reports["aux"]))
    print("PASS SWR-001 full physical working-set rehearsal, exact abstract passes, whole-budget conditional accounting; full study blocked",flush=True)
if __name__=="__main__":
    if len(sys.argv)==3:child(sys.argv[1],sys.argv[2])
    else:main()
