"""Run public development pilot only; emit aggregate engineering diagnostics."""
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import time
import pilot_data as data
import dataset as d
import model as b
import pilot_model as p
import supervisor as s
import metrics

def fit(arm,variant,groups):
    start=time.monotonic_ns()
    proc=subprocess.run([sys.executable,str(Path(__file__).with_name("fit_worker.py"))],input=d.dump({"arm":arm,"variant":variant,"groups":groups}),stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={"LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONHASHSEED":"0"},timeout=90,check=True)
    result=json.loads(proc.stdout)
    result["parent_wall_ns"]=time.monotonic_ns()-start
    a=result.pop("artifact")
    if s.admit(a)!=result["artifact_sha256"]:raise ValueError("fit artifact binding")
    return a,result
def freeze_predictions(a,views,table):
    records=[s.decision(a,v["view"],table) for v in views]
    commitment=d.dump({"artifact":s.admit(a),"calibration":table,"views_sha256":d.digest(d.dump(views)),"outputs":records})
    return records,d.digest(commitment)
def score_phase(raw,sha,bundles,phase,a,table,prior):
    views=data.open_bundle(raw,sha,bundles,phase,"views")
    records,commit=freeze_predictions(a,views,table)
    # Exact output commitment retained before label bundle opens (public local exercise).
    if commit!=d.digest(d.dump({"artifact":s.admit(a),"calibration":table,"views_sha256":d.digest(d.dump(views)),"outputs":records})):raise ValueError("prediction commitment")
    labels=data.open_bundle(raw,sha,bundles,phase,"labels")
    report=metrics.assess(a["arm"],views,labels,records,table,prior)
    return report,records,views,labels,commit
def resources(rows):
    vals=[r["decision_ns"]/1e6 for r in rows]
    valid=[r["result"] for r in rows if r["status"]=="ok"]
    return {"decisions":len(rows),"p50_ms":s.nearest(vals,.5),"p95_ms":s.nearest(vals,.95),"p99_ms":s.nearest(vals,.99),"cold_p95_ms":s.nearest([r["cold_ns"]/1e6 for r in rows],.95),"validation_total_ns":sum(r.get("validation_ns",0) for r in rows),"cleanup_max_ns":max(r["cleanup_ns"] for r in rows),"worker_cpu_ns":sum(r["result"]["cpu_ns"] if r["status"]=="ok" else r["cold_ns"]+r["decision_ns"]+r["cleanup_ns"] for r in rows),"cpu_imputed_decisions":sum(r["status"]!="ok" for r in rows),"peak_rss_bytes":max((r["rss_bytes"] for r in valid),default=None),"timeouts":sum(r["status"]=="timeout" for r in rows),"invalid":sum(r["status"]=="invalid" for r in rows)}
def run():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    raw,sha,bundles=data.build();groups=data.training(raw,sha,bundles)
    overlap=data.audit(raw,sha,bundles)
    prior=sum(r["hit"] for g in groups for r in g["rows"])/sum(len(g["rows"]) for g in groups)
    header={"kind":"public_development_only","manifest_sha256":sha,"families":{k:len(v) for k,v in data.plan().items()},"snapshots":{k:len(v)*2 for k,v in data.plan().items()},"branch_outcomes":sum(len(data.open_bundle(raw,sha,bundles,k,"labels")) for k in data.PHASES)*27*data.DRAWS,"training_prior":prior,"overlap":overlap["counts"],"overlap_requires_review":overlap["requires_review"],"python":platform.python_version(),"machine":platform.machine(),"affinity":sorted(os.sched_getaffinity(0)),"seed":0}
    # Header uses counts only; no per-example labels are emitted.
    print("PILOT_HEADER "+d.dump(header).decode(),flush=True)
    for arm in b.ARMS:
        variants=p.VARIANTS if arm in ("A-001","B0") else ("compact",)
        parent_start=time.process_time_ns();trials=[];search_rows=[]
        for variant in variants:
            a,receipt=fit(arm,variant,groups)
            selection,rows,_,_,commit=score_phase(raw,sha,bundles,"selection",a,None,prior)
            search_rows+=rows
            trial={"variant":variant,"artifact":a,"fit":receipt,"selection":selection,"selection_resources":resources(rows),"selection_commitment":commit}
            trials.append(trial)
        selected,eligible=metrics.choose_trial(trials);a=selected["artifact"]
        cal,calrows,calviews,callabels,calcommit=score_phase(raw,sha,bundles,"calibration",a,None,prior)
        table,bin_counts=metrics.fit_calibration(metrics.probability_rows(calviews,callabels,calrows),prior)
        s.valid_table(table)
        tuning_parent=time.process_time_ns()-parent_start
        fit_cpu=sum(t["fit"]["cpu_ns"] for t in trials)
        search_resources=resources(search_rows);cal_resources=resources(calrows)
        cost=fit_cpu+search_resources["worker_cpu_ns"]+cal_resources["worker_cpu_ns"]+tuning_parent
        assessment,assessmentrows,_,_,assessmentcommit=score_phase(raw,sha,bundles,"assessment",a,table,prior)
        output={"arm":arm,"selected":selected["variant"],"selection_eligible":eligible,"trials":[{"variant":t["variant"],"fit":t["fit"],"selection":{k:t["selection"][k] for k in ("raw_decision","raw_brier","timeouts","invalid")},"resources":t["selection_resources"],"commitment":t["selection_commitment"]} for t in trials],"calibration_table":table,"calibration_bin_counts":bin_counts,"calibration_commitment":calcommit,"calibration_resources":cal_resources,"search_cpu_ns_charged":cost,"tuning_parent_cpu_ns":tuning_parent,"budget_1800s_fixture":cost<=1800*10**9,"assessment":assessment,"assessment_resources":resources(assessmentrows),"assessment_commitment":assessmentcommit}
        print("PILOT_RESULT "+d.dump(output).decode(),flush=True)
    print("PASS development-only pilot, 6 trials, 4 calibration tables, separate assessment; no confirmatory hypothesis decision",flush=True)
if __name__=="__main__":run()
