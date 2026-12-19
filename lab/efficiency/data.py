"""Fresh public development allocation, extending the prior exposure ledger."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"lab/remediation"))
import development as prd
import pilot_data as vp
import dataset as d
import fixtures
PHASES=("train","selection","calibration","assessment")
def exposures():
    out=prd.exposures()
    out["prd"]=sorted(x["family"] for rows in prd.plan().values() for x in rows)
    return out
def plan():
    alloc=d.allocation();d.validate_allocation(alloc)
    excluded=set().union(*map(set,exposures().values()))
    reserve=sorted((x["family"] for x in alloc if x["split"]=="unused" and x["family"] not in excluded),key=lambda f:(d.key("PEU001-development-reserve",f),f))
    if len(reserve)<24:raise ValueError("insufficient public reserve")
    out={phase:[] for phase in PHASES}
    for i,stratum in enumerate(d.STRATA):
        training=[x for x in alloc if x["split"]=="train" and x["stratum"]==stratum and x["family"] not in excluded][:4]
        if len(training)!=4:raise ValueError("insufficient new training families")
        out["train"]+=training
        v=[{"family":f,"split":"validation","stratum":stratum,"origin":"unused-public-reserve"} for f in reserve[i*8:(i+1)*8]]
        out["selection"]+=v[:2];out["calibration"]+=v[2:4];out["assessment"]+=v[4:]
    ids=[g["family"] for rows in out.values() for g in rows]
    if len(ids)!=36 or len(set(ids))!=36 or set(ids)&excluded:raise ValueError("family exposure")
    return out
def source_hashes():
    inherited=("lab/custody/dataset.py","lab/custody/evaluator.py","lab/custody/sandbox_entry.py","lab/w001/world.py","lab/w001/oracle.py","lab/comparators/model.py","lab/comparators/fixtures.py","lab/pilot/pilot_data.py","lab/pilot/pilot_model.py","lab/pilot/supervisor.py","lab/pilot/metrics.py","lab/remediation/development.py","lab/remediation/risk.py","lab/remediation/diagnostics.py")
    local=tuple("lab/efficiency/"+p for p in ("data.py","compute.py","fit.py","fit_worker.py","worker.py","peu_supervised.py","run.py"))
    return {p:d.digest((ROOT/p).read_bytes()) for p in inherited+local}
def build():
    pl=plan();bundles={}
    for phase in PHASES:
        vs=[];ls=[]
        for entry in pl[phase]:
            if entry["split"] not in ("train","validation"):raise ValueError("test generation forbidden")
            for i in range(2):
                v,l=vp.record(entry,i);vs.append(v);ls.append(l)
        bundles[phase+".views"]=d.dump(vs);bundles[phase+".labels"]=d.dump(ls)
    m={"schema":"PEU001-public-development-v1","plan":pl,"exposures":exposures(),"allocation_sha256":d.digest(d.dump(d.allocation())),"sources":source_hashes(),"bundles":{k:{"bytes":len(v),"sha256":d.digest(v)} for k,v in bundles.items()}}
    raw=d.dump(m);return raw,d.digest(raw),bundles
def open_bundle(raw,sha,bundles,phase,kind):
    if phase not in PHASES or kind not in ("views","labels"):raise ValueError("development scope")
    if d.digest(raw)!=sha:raise ValueError("manifest digest")
    m=d.load(raw)
    if m["schema"]!="PEU001-public-development-v1" or m["plan"]!=plan() or m["exposures"]!=exposures() or m["sources"]!=source_hashes():raise ValueError("manifest binding")
    name=phase+"."+kind;value=bundles[name]
    if m["bundles"][name]!={"bytes":len(value),"sha256":d.digest(value)}:raise ValueError("bundle binding")
    rows=d.load(value)
    expected=[d.key("snapshot",g["family"],i) for g in m["plan"][phase] for i in range(2)]
    if [v["id"] for v in rows]!=expected or len(set(expected))!=len(expected):raise ValueError("bundle coverage")
    return rows
def training(raw,sha,bundles):
    v=open_bundle(raw,sha,bundles,"train","views");l=open_bundle(raw,sha,bundles,"train","labels")
    return [{"family":b["family"],"view":a["view"],"rows":b["rows"],"draws":b["draws"]} for a,b in zip(v,l)]
def audit(raw,sha,bundles):
    views={p:open_bundle(raw,sha,bundles,p,"views") for p in PHASES}
    within=d.audit({s:views[p] for s,p in zip(d.SPLITS,PHASES)})
    historical=[]
    for plan_fn in (vp.plan,prd.plan):
        for group in plan_fn().values():
            for entry in group:
                if entry["split"] not in ("train","validation"):raise ValueError("historical development scope")
                for i in range(2):
                    v,_=d.snapshot(entry,i);historical.append(v)
    for phase in ("train","validation"):
        for i in range(6):
            _,_,v,_=fixtures.example(i,phase)
            historical.append({"id":f"historical-smoke-{phase}-{i}","view":v})
    cross=d.audit({"train":[v for group in views.values() for v in group],"validation":historical,"iid":[],"shifted":[]})
    return {"within":within["counts"],"historical":cross["counts"],"historical_views":len(historical),"requires_review":within["requires_review"] or cross["requires_review"]}
