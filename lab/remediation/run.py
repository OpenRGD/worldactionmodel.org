"""Public development remediation; aggregate diagnostics only."""
import os
import json
import time
import subprocess
import sys
from pathlib import Path
import development as data
import dataset as d
import risk
import supervised as s
import diagnostics as diag
import metrics
import supervisor as rs
def fit(arm,variant,groups):
    t=time.monotonic_ns()
    proc=subprocess.run([sys.executable,str(Path(__file__).with_name("fit_worker.py"))],input=d.dump({"arm":arm,"variant":variant,"groups":groups}),stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={"LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONHASHSEED":"0"},timeout=90,check=True)
    result=json.loads(proc.stdout);a=result.pop("artifact")
    if s.admit(a)!=result["sha256"]:raise ValueError("artifact digest")
    result["parent_wall_ns"]=time.monotonic_ns()-t
    return a,result
def phase(raw,sha,bundles,name,a,cal):
    views=data.open_bundle(raw,sha,bundles,name,"views")
    rows=[s.launch("infer",a,v["view"],cal) for v in views]
    commitment=d.dump({"artifact":s.admit(a),"calibration":cal,"views_sha256":d.digest(d.dump(views)),"outputs":rows})
    pin=d.digest(commitment)
    if pin!=d.digest(d.dump({"artifact":s.admit(a),"calibration":cal,"views_sha256":d.digest(d.dump(views)),"outputs":rows})):raise ValueError("commit")
    labels=data.open_bundle(raw,sha,bundles,name,"labels")
    if [x["id"] for x in views]!=[x["id"] for x in labels]:raise ValueError("view-label binding")
    return views,labels,rows,pin
def resources(rows):
    vals=[r["decision_ns"]/1e6 for r in rows]
    valid=[r["result"] for r in rows if r["status"]=="ok"]
    return {"p95_ms":rs.nearest(vals,.95),"p50_ms":rs.nearest(vals,.5),"cold_p95_ms":rs.nearest([r["cold_ns"]/1e6 for r in rows],.95),"worker_cpu_ns":sum(r["result"]["cpu_ns"] if r["status"]=="ok" else r["cold_ns"]+r["decision_ns"]+r["cleanup_ns"] for r in rows),"cpu_imputed":sum(r["status"]!="ok" for r in rows),"peak_rss_bytes":max((r["rss_bytes"] for r in valid),default=None),"timeouts":sum(r["status"]=="timeout" for r in rows),"invalid":sum(r["status"]=="invalid" for r in rows)}
def resource_ok(res,artifact_bytes,cpu):
    return res["peak_rss_bytes"] is not None and res["peak_rss_bytes"]<=512*1024**2 and artifact_bytes<=256*1024**2 and cpu<=1800*10**9
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    raw,sha,bundles=data.build();groups=data.training(raw,sha,bundles);overlap=data.audit(raw,sha,bundles)
    prior=sum(r["hit"] for g in groups for r in g["rows"])/sum(len(g["rows"]) for g in groups)
    print("PRD_HEADER "+d.dump({"kind":"public_development_only","manifest":sha,"families":{k:len(v) for k,v in data.plan().items()},"snapshots":60,"branch_outcomes":6480,"seed":0,"prior":prior,"exposures":{k:len(v) for k,v in data.exposures().items()},"audit":overlap}).decode(),flush=True)
    heads={}
    for arm in risk.ARMS:
        start=time.process_time_ns();trials=[];search=[]
        for variant in ("compact","enriched"):
            a,f=fit(arm,variant,groups)
            hd=d.digest(d.dump(a["risk_heads"]))
            if variant in heads and heads[variant]!=hd:raise ValueError("matched risk head mismatch")
            heads[variant]=hd
            v,l,rows,pin=phase(raw,sha,bundles,"selection",a,None);search+=rows
            m=diag.report(l,rows,prior,"head");res=resources(rows)
            t={"variant":variant,"artifact":a,"fit":f,"metrics":m,"resources":res,"gates":diag.gates(m,overlap["requires_review"],res["p95_ms"],resource_ok(res,f["bytes"],f["cpu_ns"]+res["worker_cpu_ns"])),"commitment":pin}
            trials.append(t)
        selected,selection_ok=diag.choose_trial(trials);a=selected["artifact"]
        v,l,calrows,cpin=phase(raw,sha,bundles,"calibration",a,None)
        pairs=list(diag.probability_pairs(l,calrows,"head"))
        cal=risk.fit_calibration(pairs)
        iso,counts=metrics.fit_calibration([({"collision":q},{"hit":y}) for q,y in pairs],prior)
        search_res=resources(search);cal_res=resources(calrows)
        cost=sum(t["fit"]["cpu_ns"] for t in trials)+search_res["worker_cpu_ns"]+cal_res["worker_cpu_ns"]+time.process_time_ns()-start
        v,l,rows,pin=phase(raw,sha,bundles,"assessment",a,cal)
        reports={k:diag.report(l,rows,prior,k) for k in ("legacy","head","calibrated")}
        reports["isotonic_diagnostic"]=diag.report(l,rows,prior,"head",iso=iso)
        res=resources(rows)
        assessment_gates=diag.gates(reports["calibrated"],overlap["requires_review"],res["p95_ms"],resource_ok(res,selected["fit"]["bytes"],cost))
        curves=[{"threshold":q,**{k:x[k] for k in ("coverage","collision","conditional_collision","utility")}} for q in (.05,.10,.20) for x in [diag.report(l,rows,prior,"calibrated",threshold=q)]]
        for t in trials:t.pop("artifact")
        output={"arm":arm,"selected":selected["variant"],"selection_eligible":selection_ok,"assessment_gates":assessment_gates,"seed0_screen":selection_ok and all(assessment_gates.values()),"freeze_ready":False,"trials":trials,"calibrator":cal,"isotonic_diagnostic_table":iso,"calibration_commitment":cpin,"calibration_resources":cal_res,"search_cpu_seconds":cost/1e9,"assessment":reports,"risk_coverage":curves,"horizon":diag.horizon(arm,v,l,rows,prior),"assessment_resources":res,"assessment_commitment":pin,"matched_risk_head_sha256":heads[selected["variant"]]}
        print("PRD_RESULT "+d.dump(output).decode(),flush=True)
    print("PASS PRD-001 public remediation, four matched capacity trials; no freeze or hypothesis decision",flush=True)
if __name__=="__main__":main()
