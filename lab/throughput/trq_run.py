"""Exact historical engineering comparison, no outcome scoring or new allocation."""
import os,sys,time,tempfile,subprocess,resource,json
from pathlib import Path
import trq_fixture as fx
import dataset as d
import model as b
import compute as c
import btr_run as old
import btr_training as t
import peu_supervised as peu
import trq_compute as opt
import trq_ledger as ledger
import supervisor as rs
import resources as planning
LAB=Path(__file__).resolve().parent
def fit(arm,groups,seed):
    start=time.monotonic_ns();cpu=time.process_time_ns()
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        nbytes=0
        for g in groups:
            raw=b.dump(g)+b"\n";inp.write(raw);nbytes+=len(raw)
        inp.seek(0)
        proc=subprocess.run([sys.executable,str(LAB/"trq_fit_worker.py"),"optimized",arm,str(seed)],stdin=inp,stdout=out,stderr=err,env={"LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONHASHSEED":"0"},timeout=90)
        if proc.returncode:
            err.seek(0);raise RuntimeError("fit failed: "+err.read(1000).decode(errors="replace"))
        out.seek(0);raw=out.read(2*1024**2+1)
        if len(raw)>2*1024**2:raise ValueError("fit output cap")
        x=d.load(raw.rstrip(b"\n"));a=x.pop("artifact")
        if peu.admit(a)!=x["artifact_sha256"] or x["storage"]["input_bytes"]!=nbytes:raise ValueError("fit binding")
        x["parent_wall_ns"]=time.monotonic_ns()-start;x["parent_cpu_ns"]=time.process_time_ns()-cpu
        return a,x
class Repeated:
    """Load-test indexing only, no new records, family IDs or fitted model evidence."""
    def __init__(self,rows,factor):self.rows=rows;self.factor=factor
    def __len__(self):return len(self.rows)*self.factor
    def __getitem__(self,i):
        if not 0<=i<len(self):raise IndexError(i)
        return self.rows[i%len(self.rows)]
def stress(groups):
    out=[]
    with t.Store() as baseline:
        for g in groups:baseline.add(g)
        baseline.finish();rows=baseline.rows_for(sorted(baseline.spans))
        refs={k:d.digest(d.dump(t.train(baseline,rows,k,31))) for k in ("transition","direct","risk")}
    for factor in (1,4,16):
        for kind in ("transition","direct","risk"):
            with opt.Store() as store:
                for g in groups:store.add(g)
                store.finish();rows=Repeated(store.rows_for(sorted(store.spans)),factor)
                start=time.monotonic_ns();cpu=time.process_time_ns()
                w=opt.train(store,rows,kind,31)
                ns=time.process_time_ns()-cpu;elapsed=time.monotonic_ns()-start
                digest=d.digest(d.dump(w))
                if factor==1 and digest!=refs[kind]:raise AssertionError("stress weight parity")
                updates=store.updates[kind]
                out.append({"kind":kind,"factor":factor,"updates":updates,"cpu_ns":ns,"wall_ns":elapsed,"updates_per_cpu_second":updates*1e9/ns,"weight_digest":digest,"base_parity":digest==refs[kind] if factor==1 else None,"cache":store.cache.metrics(),"index_bytes_peak":store.index_bytes,"rss_lifetime_peak_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"abstract_repetition":True})
    rates={q["kind"]:q["updates_per_cpu_second"] for q in out if q["factor"]==16}
    counts=planning.report(fx.verify())["one_trial_seed_row_updates"]
    ta=counts["A_transition"]/rates["transition"];dr=counts["B0_core"]/rates["direct"];risk=counts["common_risk"]/rates["risk"]
    return {"rows":out,"conditional_update_cpu_seconds":{"A":ta+risk,"B0":dr+risk},"required_combined_updates_per_second":{"A":(counts["A_transition"]+counts["common_risk"])/1800,"B0":(counts["B0_core"]+counts["common_risk"])/1800},"unchanged_cap_cpu_seconds":1800,"no_full_fit":True,"not_runtime_forecast":True,"repeated_rows_may_overstate_cache_reuse":True}
def lifecycle(artifacts,views):
    ledger.bounded_parent()
    total=ledger.Ledger();reports=[]
    for mode in ("pooled","context","direct"):
        a=artifacts["B0" if mode=="direct" else "A-001"];cal={"slope":1.,"offset":0.}
        refs={d.digest(d.dump(v)):d.dump(c.predict(a,v,cal,mode)[0]) for v in views}
        def verify(v,pred):return d.dump(pred)==refs[d.digest(d.dump(v))]
        warm=[];measured=[];sessions=[]
        for i in range(5):
            ordered=[views[(i*24+j)%len(views)] for j in range(24)]
            rows,rec=total.run(a,mode,cal,ordered,reference=verify)
            if len(rows)!=24:raise AssertionError("scheduled coverage")
            warm+=rows[:20];measured+=rows[20:];sessions.append(rec)
        def summary(rows):
            ms=[r["decision_ns"]/1e6 for r in rows if "decision_ns" in r]
            return {"scheduled":len(rows),"valid":sum(r["status"]=="ok" for r in rows),"timeouts":sum(r["status"]=="timeout" for r in rows),"invalid":sum(r["status"]=="invalid" for r in rows),"unavailable":sum(r["status"]=="unavailable" for r in rows),"p95_ms":rs.nearest(ms,.95),"p50_ms":rs.nearest(ms,.5),"p99_ms":rs.nearest(ms,.99)}
        reports.append({"mode":mode,"sessions":5,"warmup":summary(warm),"measured":summary(measured),"continuous_100_warmups":False,"parity_valid":sum(q["status"]=="ok" for q in warm+measured),"session_receipts":sessions})
        print("TRQ_LIFECYCLE "+d.dump(reports[-1]).decode(),flush=True)
    # Actual timeout, no replay of failed attempt, explicit new session with a different view.
    a=artifacts["B0"];cal={"slope":1.,"offset":0.}
    bad,rec=total.run(a,"direct",cal,views[:3],probe="hang")
    if [q["status"] for q in bad]!=["ok","timeout","unavailable"]:raise AssertionError("failure lifecycle")
    good,recovery=total.run(a,"direct",cal,[views[3]],reference=lambda v,x:d.dump(x)==d.dump(c.predict(a,v,cal,"direct")[0]))
    if good[0]["status"]!="ok":raise AssertionError("explicit recovery")
    print("TRQ_FAILURE "+d.dump({"statuses":[q["status"] for q in bad],"failed_session":rec,"recovery_status":good[0]["status"],"recovery":recovery}).decode(),flush=True)
    print("TRQ_AGGREGATE "+d.dump(total.summary()).decode(),flush=True)
def main():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    # Local stress harness ceiling; fit and resident children retain their lower limits.
    for k,n in ((resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0)):
        _,hard=resource.getrlimit(k);v=n if hard==resource.RLIM_INFINITY else min(n,hard)
        resource.setrlimit(k,(v,v))
    groups,views=fx.replay()
    print("TRQ_HEADER "+d.dump({"historical_manifest":fx.fx.MANIFEST,"inventory":fx.fx.INVENTORY,"new_families":0,"train_rows":sum(len(g["rows"]) for g in groups),"source_blobs":len(fx.BLOBS),"engineering_only":True}).decode(),flush=True)
    artifacts={}
    for arm in ("A-001","B0"):
        a,base=old.fit("bounded",arm,groups,0);new,fast=fit(arm,groups,0)
        if d.dump(a)!=d.dump(new) or base["fold"]!=fast["fold"] or base["storage"]["input_sha256"]!=fast["storage"]["input_sha256"]:raise AssertionError("artifact/OOF/input parity")
        artifacts[arm]=new
        print("TRQ_FIT "+d.dump({"arm":arm,"seed":0,"exact":True,"bounded":base,"optimized":fast}).decode(),flush=True)
    if artifacts["A-001"]["risk_heads"]!=artifacts["B0"]["risk_heads"]:raise AssertionError("matched risk head")
    print("TRQ_STRESS "+d.dump(stress(groups)).decode(),flush=True)
    # Separate fresh process for aggregate kernel ceilings; training CPU excluded from lifecycle report.
    with tempfile.TemporaryFile() as inp:
        inp.write(d.dump({"artifacts":artifacts,"views":views}));inp.seek(0)
        subprocess.run([sys.executable,str(LAB/"trq_run.py"),"lifecycle"],stdin=inp,timeout=120,check=True)
    print("PASS TRQ-001 exact compute reuse, abstract throughput and serial lifecycle; full study blocked",flush=True)
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="lifecycle":
        payload=d.load(sys.stdin.buffer.read(2*1024**2+1));lifecycle(payload["artifacts"],payload["views"])
    else:main()
