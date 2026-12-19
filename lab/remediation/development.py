"""PRD-001 fresh public development only; reuse the historical generator."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"lab/pilot"))
import pilot_data as old
import dataset as d
import fixtures
PHASES=old.PHASES

def exposures():
    allocation=d.allocation()
    vp={x["family"] for rows in old.plan().values() for x in rows}
    dc={x["family"] for split in d.SPLITS for x in d.chosen(allocation,split)}
    smoke=set()
    # Geometry bins conservatively matching the prior hand-authored fixtures.
    for i in range(6):
        edge=510+40*i;goal=370+55*i
        for j in range(20):
            for k in range(20):
                if abs(160+40*j-edge)<=30 and abs(100+45*k-goal)<=33:
                    smoke.add(f"g{j:02d}-{k:02d}")
    return {"vp":sorted(vp),"dc":sorted(dc),"smoke":sorted(smoke)}

def plan():
    allocation=d.allocation();d.validate_allocation(allocation)
    excluded=set().union(*map(set,exposures().values()))
    out={p:[] for p in PHASES}
    for stratum in d.STRATA:
        def eligible(split):
            return [x for x in allocation if x["split"]==split and x["stratum"]==stratum and x["family"] not in excluded]
        tr=eligible("train")[:4];va=eligible("validation")[:6]
        if len(tr)!=4 or len(va)!=6:raise ValueError("insufficient fresh development families")
        out["train"]+=tr
        for i,phase in enumerate(PHASES[1:]):out[phase]+=va[2*i:2*i+2]
    allids=[x["family"] for rows in out.values() for x in rows]
    if len(allids)!=30 or len(set(allids))!=30 or set(allids)&excluded:raise ValueError("family exposure")
    return out

def build():
    pl=plan();bundles={}
    for phase in PHASES:
        vs=[];ls=[]
        for entry in pl[phase]:
            if entry["split"] not in ("train","validation"):raise ValueError("development scope")
            for i in range(2):
                v,l=old.record(entry,i);vs.append(v);ls.append(l)
        bundles[phase+".views"]=d.dump(vs);bundles[phase+".labels"]=d.dump(ls)
    paths=["lab/custody/dataset.py","lab/w001/world.py","lab/w001/oracle.py","lab/comparators/model.py","lab/comparators/fixtures.py","lab/pilot/pilot_data.py","lab/pilot/pilot_model.py","lab/pilot/supervisor.py","lab/pilot/metrics.py","lab/custody/evaluator.py","lab/custody/sandbox_entry.py"]
    paths+=["lab/remediation/"+p for p in ("development.py","risk.py","supervised.py","worker.py","fit_worker.py","diagnostics.py","run.py")]
    m={"schema":"PRD-001-development-v1","plan":pl,"exposures":exposures(),"allocation_sha256":d.digest(d.dump(d.allocation())),"sources":{p:d.digest((ROOT/p).read_bytes()) for p in paths},"bundles":{k:{"bytes":len(v),"sha256":d.digest(v)} for k,v in bundles.items()}}
    raw=d.dump(m)
    return raw,d.digest(raw),bundles

def open_bundle(raw,sha,bundles,phase,kind):
    if phase not in PHASES or kind not in ("views","labels"):raise ValueError("development scope")
    if d.digest(raw)!=sha:raise ValueError("manifest digest")
    m=d.load(raw)
    if m["schema"]!="PRD-001-development-v1" or m["plan"]!=plan() or m["exposures"]!=exposures():raise ValueError("plan binding")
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
    for group in old.plan().values():
        for entry in group:
            for i in range(2):
                # VP-001 already exposed these development observations.
                v,_=d.snapshot(entry,i);historical.append(v)
    for phase in ("train","validation"):
        for i in range(6):
            _,_,v,_=fixtures.example(i,phase)
            historical.append({"id":f"historical-smoke-{phase}-{i}","view":v})
    cross=d.audit({"train":[v for group in views.values() for v in group],"validation":historical,"iid":[],"shifted":[]})
    return {"within":within["counts"],"historical":cross["counts"],"requires_review":within["requires_review"] or cross["requires_review"],"historical_views":len(historical)}
