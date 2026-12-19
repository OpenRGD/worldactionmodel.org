"""Engineering smoke report only. No scientific outcomes evaluated."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import model
from fixtures import data

def worker(mode,payload):
    start=time.perf_counter_ns()
    env=dict(os.environ)
    env.update({"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1","PYTHONHASHSEED":"0"})
    proc=subprocess.run([sys.executable,str(Path(__file__).with_name("worker.py")),mode],input=model.dump(payload),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=120,env=env)
    result=json.loads(proc.stdout)
    result["parent_wall_ns"]=time.perf_counter_ns()-start
    return result

def run():
    groups,views=data()
    seed=0;reports=[]
    for arm in model.ARMS:
        fit=worker("fit",{"arm":arm,"groups":groups,"seed":seed})
        artifact=fit.pop("artifact")
        infer=worker("infer",{"artifact":artifact,"views":views})
        assert model.stats(artifact)==fit["stats"]
        assert len(infer["measured"])==12 and len(infer["warmups"])==8
        assert infer["invalid"]==0, f"{arm}: invalid inference"
        assert infer["peak_rss_bytes"]>0 and fit["peak_rss_bytes"]>0
        assert 0<infer["p50_ns"]<=infer["p95_ns"]<=infer["p99_ns"]
        if sys.platform=="linux":
            assert len(fit["environment"]["affinity"])==len(infer["environment"]["affinity"])==1
            assert fit["environment"]["affinity"]==infer["environment"]["affinity"]
        gate={"training_cpu":fit["fit_cpu_ns"]<=1800*10**9,"artifact":fit["stats"]["artifact_bytes"]<=256*1024**2,"rss":infer["peak_rss_bytes"]<=512*1024**2,"p95":infer["p95_ns"]<=50_000_000,"deadline":infer["timeouts"]==0}
        report={"kind":"public_fixture_engineering_only","arm":arm,"seed":seed,"training_groups":len(groups),"training_rows":sum(len(g["rows"]) for g in groups),"fit":fit,"infer":infer,"candidate_fixture_budget_flags":gate}
        reports.append(report)
        print("RESOURCE_RECEIPT "+model.dump(report).decode("utf-8"),flush=True)
        print(f"RESOURCE_SUMMARY {arm} fit_cpu_ms={fit['fit_cpu_ns']/1e6:.3f} p50_ms={infer['p50_ns']/1e6:.3f} p95_ms={infer['p95_ns']/1e6:.3f} p99_ms={infer['p99_ns']/1e6:.3f} rss_bytes={infer['peak_rss_bytes']} artifact_bytes={fit['stats']['artifact_bytes']} learned={fit['stats']['learned_scalars']} residuals={fit['stats']['residual_scalars']} timeouts={infer['timeouts']} fixture_flags={gate}",flush=True)
    assert len({r["fit"]["input_sha256"] for r in reports})==1
    assert len({r["infer"]["view_sha256"] for r in reports})==1
    print("PASS 4/4 resource receipts, common training/view digests, phase-separated processes; fixture budget flags are not study acceptance")

if __name__=="__main__": run()
