"""Measured exact kernel feasibility only, no scientific outcomes."""
import os,sys,time,tempfile,subprocess,resource
from pathlib import Path
import dnk_fixture as fx
import dataset as d
import model as b
import compute as peu_compute
import peu_supervised as peu
import trq_compute as trq
import trq_run as prior
import dnk_native as native
import dnk_compute as opt
import resources as planning
LAB=Path(__file__).resolve().parent
EXPECTED={"A-001":"7ee412f99365e6d1f8c550edcd188c67e8960b185e10b092a2f0bcad52d9f30a","B0":"c1fc46c93cd21504bc521eb510ece27a0b03a62d13e9e022d02dedfa1d984cf2"}
def cap():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for k,n in ((resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,256*1024**2)):
        _,hard=resource.getrlimit(k);v=n if hard==resource.RLIM_INFINITY else min(n,hard)
        resource.setrlimit(k,(v,v))
def fit(arm,groups,path,sha):
    start=time.monotonic_ns();cpu=time.process_time_ns()
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        nbytes=0
        for g in groups:
            raw=b.dump(g)+b"\n";inp.write(raw);nbytes+=len(raw)
        inp.seek(0)
        proc=subprocess.run([sys.executable,str(LAB/"dnk_fit_worker.py"),"native",arm,"0",str(path),sha],stdin=inp,stdout=out,stderr=err,env={"LC_ALL":"C","PATH":"/usr/bin:/bin","PYTHONHASHSEED":"0"},timeout=90)
        if proc.returncode:
            err.seek(0);raise RuntimeError("native fit failed: "+err.read(2000).decode(errors="replace"))
        out.seek(0);raw=out.read(2*1024**2+1)
        if len(raw)>2*1024**2:raise ValueError("fit output cap")
        result=d.load(raw.rstrip(b"\n"));a=result.pop("artifact")
        if peu.admit(a)!=result["artifact_sha256"] or result["storage"]["input_bytes"]!=nbytes:raise ValueError("fit binding")
        result["parent_wall_ns"]=time.monotonic_ns()-start;result["parent_cpu_ns"]=time.process_time_ns()-cpu
        return a,result
def stage_profile(groups):
    refs={}
    for kind in opt.KINDS:
        with trq.Store() as s:
            for g in groups:s.add(g)
            s.finish();rows=s.rows_for(sorted(s.spans));w,receipt=opt.profile_python(s,rows,kind,31)
            refs[kind]=d.digest(d.dump(w))
            print("DNK_PROFILE "+d.dump({"kind":kind,"weight_digest":refs[kind],**receipt}).decode(),flush=True)
    return refs
def load_case(groups,kernel,kind,factor,entries):
    receipts=[];ref=None
    for implementation in ("python","native"):
        with (trq.Store(entries=entries) if implementation=="python" else opt.Store(kernel,entries=entries)) as s:
            for g in groups:s.add(g)
            s.finish();rows=prior.Repeated(s.rows_for(sorted(s.spans)),factor)
            start=time.monotonic_ns();cpu=time.process_time_ns()
            w=(trq.train if implementation=="python" else opt.train)(s,rows,kind,31)
            ns=time.process_time_ns()-cpu;elapsed=time.monotonic_ns()-start;sha=d.digest(d.dump(w))
            if ref is None:ref=sha
            elif sha!=ref:raise AssertionError("native repeated-row weight parity")
            updates=s.updates[kind]
            receipts.append({"implementation":implementation,"kind":kind,"factor":factor,"cache_entries":entries,"updates":updates,"cpu_ns":ns,"wall_ns":elapsed,"rate":updates*1e9/ns,"weight_digest":sha,"storage":s.metrics(),"rss_lifetime_peak_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024})
    print("DNK_LOAD "+d.dump({"kind":kind,"factor":factor,"cache_entries":entries,"exact":True,"python":receipts[0],"native":receipts[1],"repetition_not_independent":True}).decode(),flush=True)
    return receipts
def main():
    cap();groups,views=fx.replay()
    print("DNK_HEADER "+d.dump({"source_blobs":len(fx.BLOBS),"historical_manifest":fx.prior.fx.MANIFEST,"inventory":fx.prior.fx.INVENTORY,"new_families":0,"train_rows":sum(len(g["rows"]) for g in groups),"engineering_only":True}).decode(),flush=True)
    refs=stage_profile(groups)
    with native.build() as (path,sha,receipt):
        print("DNK_BUILD "+d.dump(receipt).decode(),flush=True)
        kernel=native.Kernel(path,sha)
        pairs={};records=[]
        for arm in ("A-001","B0"):
            a,base=prior.fit(arm,groups,0);new,fast=fit(arm,groups,path,sha)
            if d.dump(a)!=d.dump(new) or base["fold"]!=fast["fold"] or base["storage"]["input_sha256"]!=fast["storage"]["input_sha256"] or fast["artifact_sha256"]!=EXPECTED[arm]:raise AssertionError("exact artifact/OOF/input parity")
            pairs[arm]=(a,new)
            print("DNK_FIT "+d.dump({"arm":arm,"seed":0,"exact":True,"python":base,"native":fast}).decode(),flush=True)
        if pairs["A-001"][1]["risk_heads"]!=pairs["B0"][1]["risk_heads"]:raise AssertionError("matched risk head")
        parity=0
        for mode in ("pooled","context","direct"):
            a,new=pairs["B0" if mode=="direct" else "A-001"]
            for v in views:
                cal={"slope":1.,"offset":0.}
                if d.dump(peu_compute.predict(a,v,cal,mode)[0])!=d.dump(peu_compute.predict(new,v,cal,mode)[0]):raise AssertionError("prediction parity")
                parity+=1
        print("DNK_PREDICTIONS "+d.dump({"views":len(views),"modes":3,"exact":parity,"no_outcome_scoring":True}).decode(),flush=True)
        for factor,entries in ((1,trq.MAX_ENTRIES),(4,trq.MAX_ENTRIES),(16,trq.MAX_ENTRIES),(4,0)):
            for kind in opt.KINDS:
                result=load_case(groups,kernel,kind,factor,entries)
                if factor==1 and result[0]["weight_digest"]!=refs[kind]:raise AssertionError("profile perturbation")
                records+=result
        counts=planning.report(fx.verify())["one_trial_seed_row_updates"];scenarios=[]
        for factor,entries in ((16,trq.MAX_ENTRIES),(4,0)):
            for implementation in ("python","native"):
                rates={x["kind"]:x["rate"] for x in records if (x["factor"],x["cache_entries"],x["implementation"])==(factor,entries,implementation)}
                tr=counts["A_transition"]/rates["transition"];dr=counts["B0_core"]/rates["direct"];risk=counts["common_risk"]/rates["risk"]
                single={"A":tr+risk,"B0":dr+risk}
                scenarios.append({"implementation":implementation,"factor":factor,"cache_entries":entries,"measured_rates":rates,"one_trial_update_only_cpu_seconds":single,"five_trial_update_only_cpu_seconds":{k:5*v for k,v in single.items()},"remaining_from_1800_after_one_trial_updates":{k:1800-v for k,v in single.items()}})
        print("DNK_BUDGET "+d.dump({"scenarios":scenarios,"required_combined_updates_per_cpu_second":{"A":(counts["A_transition"]+counts["common_risk"])/1800,"B0":(counts["B0_core"]+counts["common_risk"])/1800},"budget_cpu_seconds_entire_arm_seed":1800,"build_cpu_seconds":(receipt["compile_child_cpu_ns"]+receipt["compile_parent_cpu_ns"])/1e9,"omitted":["full preprocessing and generation","OOF residual work","storage","calibration/selection","validation","failed trials and cleanup","all other trials"],"full_qualification":False,"not_runtime_forecast":True}).decode(),flush=True)
    print("PASS DNK-001 exact native kernel candidate on historical fixtures, no full study qualification",flush=True)
if __name__=="__main__":main()
