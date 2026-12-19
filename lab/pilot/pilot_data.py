"""Public development only; never instantiate IID or shifted snapshots."""
import sys
from pathlib import Path
from dataclasses import asdict
from collections import Counter
import itertools
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"lab/custody"))
import dataset as d
import world
import oracle

PHASES=("train","selection","calibration","assessment")
DRAWS=4
def plan():
    allocation=d.allocation();d.validate_allocation(allocation)
    out={p:[] for p in PHASES}
    for stratum in d.STRATA:
        tr=[x for x in allocation if x["split"]=="train" and x["stratum"]==stratum][:4]
        va=[x for x in allocation if x["split"]=="validation" and x["stratum"]==stratum][:6]
        out["train"]+=tr
        for k,phase in enumerate(PHASES[1:]):out[phase]+=va[k*2:k*2+2]
    allfamilies=[x["family"] for group in out.values() for x in group]
    if len(allfamilies)!=30 or len(set(allfamilies))!=30:raise ValueError("pilot family separation")
    return out

def record(entry,index):
    if entry["split"] not in ("train","validation"):raise ValueError("test generation prohibited")
    v,l=d.snapshot(entry,index)
    md=l["metadata"];c=world.Config(**md["config"])
    state=md["cutoff_state"];s=world.State(state["x"],state["v"],tuple(state["queue"]),state["collision"])
    rows=[]
    for seq in world.SEQUENCES:
        for draw in range(DRAWS):
            noise=world.disturbances(c,md["seeds"]["future"],draw,"VP001-development-future")
            t,u,h=oracle.evaluate((c.gain,c.delay,c.goal,c.left,c.right,c.process),(s.x,s.v,s.queue,s.collision),seq,noise)
            if (t,u,h)!=world.rollout(c,s,seq,noise):raise ValueError("oracle mismatch")
            rows.append({"seq":list(seq),"draw":draw,"trace":[list(f) for f in t],"u":u,"hit":h})
    oracle.check_table(d.rows_for_oracle(rows),DRAWS)
    return {"id":v["id"],"view":v["view"]},{"id":v["id"],"family":entry["family"],"metadata":md,"draws":DRAWS,"rows":rows}

def build():
    p=plan();bundles={};private={};views={}
    for phase in PHASES:
        v=[];l=[]
        for entry in p[phase]:
            for i in range(2):
                a,b=record(entry,i);v.append(a);l.append(b)
        views[phase]=v;private[phase]=l
        bundles[phase+".views"]=d.dump(v);bundles[phase+".labels"]=d.dump(l)
    sources=("lab/w001/world.py","lab/w001/oracle.py","lab/comparators/model.py","lab/custody/dataset.py","lab/custody/sandbox_entry.py","lab/pilot/pilot_data.py","lab/pilot/pilot_model.py","lab/pilot/supervisor.py","lab/pilot/worker.py","lab/pilot/fit_worker.py","lab/pilot/metrics.py","lab/pilot/run.py")
    manifest={"schema":"VP-001-public-development-v1","allocation_sha256":d.digest(d.dump(d.allocation())),"plan":p,"sources":{s:d.digest((ROOT/s).read_bytes()) for s in sources},"bundles":{k:{"bytes":len(v),"sha256":d.digest(v)} for k,v in bundles.items()}}
    raw=d.dump(manifest);return raw,d.digest(raw),bundles

def open_bundle(raw,sha,bundles,phase,kind):
    if phase not in PHASES or kind not in ("views","labels"):raise ValueError("development phases only")
    if d.digest(raw)!=sha:raise ValueError("manifest digest")
    m=d.load(raw);name=phase+"."+kind;value=bundles[name]
    if m["schema"]!="VP-001-public-development-v1" or m["bundles"][name]!={"bytes":len(value),"sha256":d.digest(value)}:raise ValueError("bundle binding")
    records=d.load(value)
    expected=[d.key("snapshot",g["family"],i) for g in m["plan"][phase] for i in range(2)]
    if [v["id"] for v in records]!=expected or len(set(expected))!=len(expected):raise ValueError("coverage")
    return records

def training(raw,sha,bundles):
    v=open_bundle(raw,sha,bundles,"train","views");l=open_bundle(raw,sha,bundles,"train","labels")
    return [{"family":b["family"],"view":a["view"],"rows":b["rows"],"draws":b["draws"]} for a,b in zip(v,l)]

def audit(raw,sha,bundles):
    # Reuse DC-001 view normalization and exact comparisons, mapping only phase names.
    mapped={s:open_bundle(raw,sha,bundles,p,"views") for s,p in zip(d.SPLITS,PHASES)}
    return d.audit(mapped)
