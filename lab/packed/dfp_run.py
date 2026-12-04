"""Paired DNK/DFP feasibility on historical rows; no outcome scoring."""
import sys,time,tempfile,subprocess,resource,struct
from pathlib import Path
import dfp_fixture as fx
import dataset as d
import model as b
import compute as peu_compute
import peu_supervised as peu
import btr_training as t
import trq_compute as trq
import trq_run as rep
import dnk_run as prior
import dnk_native as dnk
import dnk_compute as old
import dfp_native as native
import dfp_compute as opt
import resources as planning
LAB=Path(__file__).resolve().parent
def fit(arm,groups,path,sha):
    start=time.monotonic_ns();cpu=time.process_time_ns()
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        nbytes=0
        for g in groups:
            raw=b.dump(g)+b"\n";inp.write(raw);nbytes+=len(raw)
        inp.seek(0)
        proc=subprocess.run([sys.executable,str(LAB/"dfp_fit_worker.py"),"packed",arm,"0",str(path),sha],stdin=inp,stdout=out,stderr=err,env={"LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONHASHSEED":"0"},timeout=90)
        if proc.returncode:
            err.seek(0);raise RuntimeError("packed fit failed: "+err.read(2000).decode(errors="replace"))
        out.seek(0);raw=out.read(2*1024**2+1)
        if len(raw)>2*1024**2:raise ValueError("fit output cap")
        result=d.load(raw.rstrip(b"\n"));a=result.pop("artifact")
        if peu.admit(a)!=result["artifact_sha256"] or result["storage"]["input_bytes"]!=nbytes:raise ValueError("fit binding")
        result["parent_wall_ns"]=time.monotonic_ns()-start;result["parent_cpu_ns"]=time.process_time_ns()-cpu
        return a,result
def feature_parity(groups,kernel):
    checked=0;start=time.process_time_ns()
    with opt.Store(kernel) as s:
        for g in groups:s.add(g)
        s.finish();rows=s.rows_for(list(s.spans)) # physical order in replay is grouped; check explicit physical indices below
        class Physical:
            def __len__(self):return s.rows
            def __getitem__(self,i):return s.get(i)
        rows=Physical()
        for kind in opt.KINDS:
            n=s.rows*(3 if kind=="transition" else 1)
            for i in range(n):
                x,y=t.feature(rows,i,kind);expected=[1e-6+b.dot(x,x),*y,*x]
                actual=kernel.row(s,kind,i)
                fmt="="+str(len(expected))+"d"
                if struct.pack(fmt,*expected)!=struct.pack(fmt,*actual):raise AssertionError("packed feature bits: "+kind+" "+str(i))
                checked+=1
        return {"exact_rows":checked,"cpu_ns":time.process_time_ns()-start,"table_bytes":s.table_bytes_peak}
def load_case(groups,dk,pk,kind,factor,entries):
    receipts=[];ref=None
    for name in ("dnk","packed"):
        with (old.Store(dk,entries=entries) if name=="dnk" else opt.Store(pk)) as s:
            for g in groups:s.add(g)
            s.finish();rows=rep.Repeated(s.rows_for(sorted(s.spans)),factor)
            start=time.monotonic_ns();cpu=time.process_time_ns()
            w=(old.train if name=="dnk" else opt.train)(s,rows,kind,31)
            ns=time.process_time_ns()-cpu;elapsed=time.monotonic_ns()-start;sha=d.digest(d.dump(w))
            if ref is None:ref=sha
            elif sha!=ref:raise AssertionError("packed repeated-row weight parity")
            updates=s.updates[kind]
            receipts.append({"implementation":name,"kind":kind,"factor":factor,"dnk_cache_entries":entries,"updates":updates,"cpu_ns":ns,"wall_ns":elapsed,"rate":updates*1e9/ns,"weight_digest":sha,"storage":s.metrics(),"rss_lifetime_peak_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024})
    print("DFP_LOAD "+d.dump({"kind":kind,"factor":factor,"dnk_cache_entries":entries,"exact":True,"dnk":receipts[0],"packed":receipts[1],"repetition_not_independent":True}).decode(),flush=True)
    return receipts
def main():
    prior.cap();groups,views=fx.replay()
    print("DFP_HEADER "+d.dump({"source_blobs":len(fx.BLOBS),"historical_manifest":fx.prior.prior.fx.MANIFEST,"inventory":fx.prior.prior.fx.INVENTORY,"new_families":0,"train_rows":sum(len(g["rows"]) for g in groups),"engineering_only":True}).decode(),flush=True)
    with dnk.build() as (dp,ds,db),native.build() as (pp,ps,pb):
        print("DFP_BUILD "+d.dump({"dnk":db,"packed":pb}).decode(),flush=True)
        dk=dnk.Kernel(dp,ds);pk=native.Kernel(pp,ps)
        print("DFP_FEATURES "+d.dump(feature_parity(groups,pk)).decode(),flush=True)
        pairs={};records=[]
        for arm in ("A-001","B0"):
            a,base=prior.fit(arm,groups,dp,ds);new,fast=fit(arm,groups,pp,ps)
            if d.dump(a)!=d.dump(new) or base["fold"]!=fast["fold"] or base["storage"]["input_sha256"]!=fast["storage"]["input_sha256"] or fast["artifact_sha256"]!=prior.EXPECTED[arm]:raise AssertionError("exact artifact/OOF/input parity")
            pairs[arm]=(a,new)
            print("DFP_FIT "+d.dump({"arm":arm,"seed":0,"exact":True,"dnk":base,"packed":fast}).decode(),flush=True)
        if pairs["A-001"][1]["risk_heads"]!=pairs["B0"][1]["risk_heads"]:raise AssertionError("matched risk head")
        parity=0
        for mode in ("pooled","context","direct"):
            a,new=pairs["B0" if mode=="direct" else "A-001"]
            for v in views:
                cal={"slope":1.,"offset":0.}
                if d.dump(peu_compute.predict(a,v,cal,mode)[0])!=d.dump(peu_compute.predict(new,v,cal,mode)[0]):raise AssertionError("prediction parity")
                parity+=1
        print("DFP_PREDICTIONS "+d.dump({"views":len(views),"modes":3,"exact":parity,"no_outcome_scoring":True}).decode(),flush=True)
        for factor,entries in ((1,trq.MAX_ENTRIES),(4,trq.MAX_ENTRIES),(16,trq.MAX_ENTRIES),(4,0)):
            for kind in opt.KINDS:records+=load_case(groups,dk,pk,kind,factor,entries)
        counts=planning.report(fx.verify())["one_trial_seed_row_updates"];scenarios=[]
        for factor,entries in ((16,trq.MAX_ENTRIES),(4,0)):
            for implementation in ("dnk","packed"):
                rates={x["kind"]:x["rate"] for x in records if (x["factor"],x["dnk_cache_entries"],x["implementation"])==(factor,entries,implementation)}
                tr=counts["A_transition"]/rates["transition"];dr=counts["B0_core"]/rates["direct"];risk=counts["common_risk"]/rates["risk"]
                single={"A":tr+risk,"B0":dr+risk}
                scenarios.append({"implementation":implementation,"factor":factor,"dnk_cache_entries":entries,"measured_rates":rates,"one_trial_update_only_cpu_seconds":single,"five_trial_update_only_cpu_seconds":{k:5*v for k,v in single.items()},"remaining_from_1800_after_one_trial_updates":{k:1800-v for k,v in single.items()}})
        print("DFP_BUDGET "+d.dump({"scenarios":scenarios,"budget_cpu_seconds_entire_arm_seed":1800,"includes_cold_table_construction_in_each_small_case":True,"full_count_table_bytes":opt.table_bytes(t.MAX_SNAPSHOTS),"omitted":["full-size data generation/preprocessing","OOF residual work","storage","calibration/selection","validation","failed trials and cleanup","all other trials"],"full_qualification":False,"not_runtime_forecast":True}).decode(),flush=True)
    print("PASS DFP-001 exact packed feature access and historical fit feasibility; full study blocked",flush=True)
if __name__=="__main__":main()
