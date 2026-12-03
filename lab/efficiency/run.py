"""Five paired seeds, fresh public development only; no hypothesis decision."""
import os,sys,time,subprocess,json
from pathlib import Path
import data
import dataset as d
import model as b
import pilot_model as p
import risk
import compute as c
import peu_supervised as s
import supervisor as rs
import diagnostics as diag
MODES=("pooled","context","direct")
def fit_arm(arm,seed,groups):
    start=time.monotonic_ns()
    proc=subprocess.run([sys.executable,str(Path(__file__).with_name("fit_worker.py"))],input=d.dump({"arm":arm,"groups":groups,"seed":seed}),stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={"LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONHASHSEED":"0"},timeout=90,check=True)
    result=json.loads(proc.stdout);a=result.pop("artifact")
    if s.admit(a)!=result["sha256"]:raise ValueError("artifact digest")
    result["parent_wall_ns"]=time.monotonic_ns()-start
    return a,result
def phase(raw,sha,bundles,name,arms,modes,cal):
    views=data.open_bundle(raw,sha,bundles,name,"views")
    rows={mode:[] for mode in modes}
    # Interleave modes by view, rotate order deterministically; no retries.
    for i,v in enumerate(views):
        order=list(modes);offset=i%len(order);order=order[offset:]+order[:offset]
        for mode in order:
            rows[mode].append(s.launch(mode,arms[mode],v["view"],cal))
    pin=d.digest(d.dump({"artifacts":{m:s.admit(arms[m]) for m in modes},"views":d.digest(d.dump(views)),"cal":cal,"outputs":rows}))
    labels=data.open_bundle(raw,sha,bundles,name,"labels")
    if [v["id"] for v in views]!=[l["id"] for l in labels]:raise ValueError("view-label binding")
    return views,labels,rows,pin
def resources(rows):
    valid=[r["result"]["metrics"] for r in rows if r["status"]=="ok"]
    vals=[r["decision_ns"]/1e6 for r in rows]
    quant=lambda x:rs.nearest(x,.95)
    return {"decisions":len(rows),"p50_ms":rs.nearest(vals,.5),"p95_ms":quant(vals),"p99_ms":rs.nearest(vals,.99),"cold_p95_ms":quant([r["cold_ns"]/1e6 for r in rows]),"worker_cpu_ns":sum(r["result"]["metrics"]["cpu_ns"] if r["status"]=="ok" else r["cold_ns"]+r["decision_ns"]+r["cleanup_ns"] for r in rows),"cpu_imputed":len(rows)-len(valid),"peak_rss_bytes":max((v["rss_bytes"] for v in valid),default=None),"timeouts":sum(r["status"]=="timeout" for r in rows),"invalid":sum(r["status"]=="invalid" for r in rows),"stage_p95_ms":{k:quant([v[k]/1e6 for v in valid]) for k in ("core_ns","risk_ns","calibration_selection_ns","serialization_ns")},"active_transitions":sum(v["active_transitions"] for v in valid),"reference_active_transitions":sum(v["reference_active_transitions"] for v in valid),"fallback_member_steps":sum(v["fallback_member_steps"] for v in valid),"contexts":{z:sum(v["context"]==z for v in valid) for z in c.CONTEXTS}}
def screen(m,overlap,res,fit,cost):
    ok=res["peak_rss_bytes"] is not None and res["peak_rss_bytes"]<=512*1024**2 and fit["bytes"]<=256*1024**2 and cost<=1800*10**9
    return diag.gates(m,overlap,res["p95_ms"],ok)
def parity(a,views,cal):
    counts=[0,0];ref_ns=[];fast_ns=[]
    for i,v in enumerate(views):
        # Paired local microbenchmark, rotate reference/cached order.
        outputs={};stats={}
        for mode in (("reference","pooled") if i%2==0 else ("pooled","reference")):
            start=time.monotonic_ns()
            x,m=c.predict(a,v["view"],cal,mode)
            elapsed=time.monotonic_ns()-start
            (ref_ns if mode=="reference" else fast_ns).append(elapsed/1e6)
            outputs[mode]=d.dump(x);stats[mode]=m
        if outputs["reference"]!=outputs["pooled"]:raise AssertionError("exact prefix parity")
        counts[0]+=stats["reference"]["active_transitions"];counts[1]+=stats["pooled"]["active_transitions"]
    return {"views":len(views),"exact":len(views),"reference_transitions":counts[0],"cached_transitions":counts[1],"reference_p95_ms":rs.nearest(ref_ns,.95),"cached_p95_ms":rs.nearest(fast_ns,.95)}
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    raw,sha,bundles=data.build();groups=data.training(raw,sha,bundles);overlap=data.audit(raw,sha,bundles)
    prior=sum(r["hit"] for g in groups for r in g["rows"])/sum(len(g["rows"]) for g in groups)
    print("PEU_HEADER "+d.dump({"kind":"public_development_only","manifest":sha,"families":{k:len(v) for k,v in data.plan().items()},"snapshots":72,"branch_outcomes":7776,"new_public_reserve_exposure":24,"seeds":list(range(5)),"prior":prior,"audit":overlap,"exposures":{k:len(v) for k,v in data.exposures().items()}}).decode(),flush=True)
    screens={m:0 for m in MODES}
    for seed in range(5):
        start=time.process_time_ns()
        a,af=fit_arm("A-001",seed,groups);direct,bf=fit_arm("B0",seed,groups)
        if a["risk_heads"]!=direct["risk_heads"]:raise AssertionError("matched risk head mismatch")
        arms={"pooled":a,"context":a,"direct":direct}
        sv,sl,sel,spin=phase(raw,sha,bundles,"selection",arms,MODES,None)
        cv,cl,cr,cpin=phase(raw,sha,bundles,"calibration",arms,("direct",),None)
        if any(r["status"]!="ok" for r in cr["direct"]):raise RuntimeError("incomplete calibration output; no readiness")
        pairs=list(diag.probability_pairs(cl,cr["direct"],"head"))
        cal=risk.fit_calibration(pairs);s.valid_cal(cal)
        calres=resources(cr["direct"])
        selres={m:resources(sel[m]) for m in MODES}
        parent_cpu=time.process_time_ns()-start
        fits={"pooled":af,"context":af,"direct":bf}
        costs={m:fits[m]["cpu_ns"]+selres[m]["worker_cpu_ns"]+calres["worker_cpu_ns"]+parent_cpu for m in MODES}
        av,al,ass,apin=phase(raw,sha,bundles,"assessment",arms,MODES,cal)
        exact=parity(a,av,cal)
        reports={}
        for m in MODES:
            selection=diag.report(sl,sel[m],prior,"head");assessment=diag.report(al,ass[m],prior,"calibrated");ares=resources(ass[m])
            sg=screen(selection,overlap["requires_review"],selres[m],fits[m],costs[m]);ag=screen(assessment,overlap["requires_review"],ares,fits[m],costs[m])
            passed=all(sg.values()) and all(ag.values());screens[m]+=int(passed)
            reports[m]={"selection":selection,"selection_gates":sg,"assessment":assessment,"assessment_gates":ag,"screen":passed,"selection_resources":selres[m],"assessment_resources":ares,"search_cpu_seconds":costs[m]/1e9,"horizon":diag.horizon(arms[m]["arm"],av,al,ass[m],prior)}
        out={"seed":seed,"risk_head_sha256":d.digest(d.dump(a["risk_heads"])),"fits":{"A-001":af,"B0":bf},"calibrator":cal,"calibration_resources":calres,"selection_commitment":spin,"calibration_commitment":cpin,"assessment_commitment":apin,"parent_cpu_ns":parent_cpu,"parity":exact,"modes":reports,"freeze_ready":False}
        print("PEU_SEED "+d.dump(out).decode(),flush=True)
    print("PEU_SUMMARY "+d.dump({"seeds":5,"screens":screens,"freeze_ready":False}).decode(),flush=True)
    print("PASS PEU-001 five-seed public development screen, exact prefix parity; no freeze or hypothesis decision",flush=True)
if __name__=="__main__":main()
