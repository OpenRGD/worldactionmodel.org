"""DC-001 public-fixture generator and byte commitments; no confirmatory mode."""
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import itertools
import json
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"lab"/"w001"))
sys.path.insert(0,str(ROOT/"lab"/"comparators"))
import world
import oracle
import model

ROOT_SEED="DC001-public-fixture-v1"
SCHEMA="DC-001-public-v1"
SPLITS=("train","validation","iid","shifted")
STRATA=("benign","delayed","missingness")
COUNTS={"train":(40,40,40),"validation":(14,13,13),"iid":(14,13,13),"shifted":(14,13,13)}
SUPPORT=((0,0,0,0),(1,10,20,0),(1,10,40,25))
SHIFT=((0,20,10,0),(2,20,30,0),(2,20,60,40))
SOURCES=("lab/w001/world.py","lab/w001/oracle.py","lab/comparators/model.py","lab/custody/dataset.py","lab/custody/sandbox_entry.py","lab/custody/evaluator.py")
def dump(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=True).encode("utf-8")
def digest(raw):return sha256(raw).hexdigest()
def pairs(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("duplicate JSON key")
        result[k]=v
    return result
def load(raw):
    def invalid(x):raise ValueError("nonfinite JSON")
    result=json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
    if dump(result)!=raw:raise ValueError("noncanonical JSON bytes")
    return result
def key(*parts):return digest(dump([SCHEMA,ROOT_SEED,*parts]))
def allocation():
    groups=sorted((f"g{i:02d}-{j:02d}" for i in range(20) for j in range(20)),key=lambda g:(key("allocation",g),g))
    result=[];k=0
    for split in SPLITS:
        for stratum,n in zip(STRATA,COUNTS[split]):
            for group in groups[k:k+n]:result.append({"family":group,"split":split,"stratum":stratum})
            k+=n
    result.extend({"family":g,"split":"unused","stratum":None} for g in groups[k:])
    return result
def validate_allocation(plan):
    if plan!=allocation():raise ValueError("public allocation mismatch")
    if len(plan)!=400 or len({p["family"] for p in plan})!=400:raise ValueError("overlapping families")
    expected={(s,z):n for s in SPLITS for z,n in zip(STRATA,COUNTS[s])}
    expected[("unused",None)]=160
    if Counter((p["split"],p["stratum"]) for p in plan)!=expected:raise ValueError("allocation counts")
def chosen(plan,split):
    return [next(p for p in plan if p["split"]==split and p["stratum"]==z) for z in STRATA]
def draw(seed,channel,lo,hi):return world.uniform(seed,"geometry",0,0,channel,lo,hi)
def snapshot(entry,index):
    family,split,stratum=(entry[k] for k in ("family","split","stratum"))
    i,j=map(int,family[1:].split("-"))
    support=SHIFT if split=="shifted" else SUPPORT
    delay,q,n,m=support[STRATA.index(stratum)]
    for attempt in range(64):
        seed=key("attempt",family,index,attempt)
        geo=key("geometry",seed); obs=key("history-observation",seed);future=key("future",seed)
        def u(name,lo,hi):return draw(geo,name,lo,hi)
        x=u("x",-200,200);v=u("v",-60,60)
        sign=2*u("reflection",0,1)-1
        direction=2*u("goal-direction",0,1)-1
        edge=160+40*i+u("edge-jitter",-10,10)
        width=u("width",30,70)
        near=x+sign*edge;far=near+sign*width
        goal=x+sign*direction*(100+45*j+u("goal-jitter",-10,10))
        c=world.Config(u("gain",1,2),delay,goal,min(near,far),max(near,far),q,n,m)
        initial=world.State(x,sign*v,(0,)*delay)
        history=tuple(u("command"+str(k),-1,1) for k in range(3))
        try:view,state=world.fixture_snapshot(c,initial,history,obs)
        except ValueError as exc:
            if str(exc)!="pre-cutoff collision":raise
            continue
        model.encode(view)
        sid=key("snapshot",family,index)
        metadata={"family":family,"split":split,"stratum":stratum,"index":index,"attempt":attempt,"seeds":{"attempt":seed,"geometry":geo,"observation":obs,"future":future},"config":asdict(c),"initial":asdict(initial),"cutoff_state":asdict(state),"source_ticks":[0,1,2,3],"cutoff":3,"generator":"W-001-v0.1.0","transform":"DC-001-v0.1.0"}
        rows=[]
        for seq in world.SEQUENCES:
            for d in range(2):
                noise=world.disturbances(c,future,d)
                outcome=oracle.evaluate((c.gain,c.delay,c.goal,c.left,c.right,c.process),(state.x,state.v,state.queue,state.collision),seq,noise)
                if outcome!=world.rollout(c,state,seq,noise):raise ValueError("oracle mismatch")
                trace,uval,hit=outcome
                rows.append({"seq":list(seq),"draw":d,"trace":[list(f) for f in trace],"u":uval,"hit":hit})
        return {"id":sid,"view":view},{"id":sid,"metadata":metadata,"draws":2,"rows":rows}
    raise RuntimeError("64 pre-cutoff attempts exhausted; do not drop family")
def source_hashes():return {p:digest((ROOT/p).read_bytes()) for p in SOURCES}
def build():
    plan=allocation();validate_allocation(plan)
    blobs={"allocation":dump(plan)}
    for split in SPLITS:
        views=[];labels=[]
        for entry in chosen(plan,split):
            for i in range(2):
                v,l=snapshot(entry,i);views.append(v);labels.append(l)
        blobs[split+".views"]=dump(views);blobs[split+".labels"]=dump(labels)
    manifest={"schema":SCHEMA,"mode":"PUBLIC_FIXTURE_ONLY","root":ROOT_SEED,"sources":source_hashes(),"units":"integer lattice; 1000 per normalized distance unit; synthetic tick","files":{k:{"bytes":len(v),"sha256":digest(v)} for k,v in blobs.items()}}
    return dump(manifest),blobs
def manifest(raw,expected):
    if type(expected) is not str or digest(raw)!=expected:raise ValueError("manifest commitment mismatch")
    m=load(raw)
    if set(m)!={"schema","mode","root","sources","units","files"} or m["schema"]!=SCHEMA or m["mode"]!="PUBLIC_FIXTURE_ONLY" or m["root"]!=ROOT_SEED or m["sources"]!=source_hashes():
        raise ValueError("unapproved manifest")
    if set(m["files"])!={"allocation",*(s+"."+t for s in SPLITS for t in ("views","labels"))}:raise ValueError("unexpected bundles")
    return m
def read_bundle(m,name,raw):
    if name not in m["files"] or m["files"][name]!={"bytes":len(raw),"sha256":digest(raw)}:raise ValueError("bundle commitment mismatch")
    return load(raw)
def rows_for_oracle(rows):
    return [((tuple(r["seq"]),r["draw"]),(tuple(tuple(f) for f in r["trace"]),r["u"],r["hit"])) for r in rows]
def validate_pair(plan,split,views,labels,replay=True):
    ids=[v["id"] for v in views];lids=[l["id"] for l in labels]
    if len(ids)!=6 or len(set(ids))!=6 or ids!=lids:raise ValueError("snapshot coverage")
    expected=[(p,i) for p in chosen(plan,split) for i in range(2)]
    for v,l,(p,i) in zip(views,labels,expected):
        if set(v)!={"id","view"} or set(l)!={"id","metadata","draws","rows"} or l["draws"]!=2:raise ValueError("bundle schema")
        model.encode(v["view"])
        meta=l["metadata"]
        if (meta["family"],meta["split"],meta["stratum"],meta["index"])!=(p["family"],split,p["stratum"],i) or v["id"]!=key("snapshot",p["family"],i):
            raise ValueError("family/split mismatch")
        if type(meta["attempt"]) is not int or not 0<=meta["attempt"]<64:raise ValueError("attempt count")
        oracle.check_table(rows_for_oracle(l["rows"]),2)
        if replay:
            ev,el=snapshot(p,i)
            if dump(ev)!=dump(v) or dump(el)!=dump(l):raise ValueError("provenance/label replay mismatch")
def validate_dataset(raw,expected,blobs):
    m=manifest(raw,expected)
    if set(blobs)!=set(m["files"]):raise ValueError("missing/extra bundle")
    plan=read_bundle(m,"allocation",blobs["allocation"]);validate_allocation(plan)
    views={};seeds=set();ids=set();families={}
    for split in SPLITS:
        v=read_bundle(m,split+".views",blobs[split+".views"])
        l=read_bundle(m,split+".labels",blobs[split+".labels"])
        validate_pair(plan,split,v,l)
        for record in l:
            if record["id"] in ids:raise ValueError("cross-split snapshot")
            ids.add(record["id"])
            md=record["metadata"];f=md["family"]
            if f in families and families[f]!=split:raise ValueError("cross-split family")
            families[f]=split
            for seed in md["seeds"].values():
                if seed in seeds:raise ValueError("seed reuse")
                seeds.add(seed)
        views[split]=v
    return audit(views)
def vector(view,sign):
    anchor=next((f["x"]["value"] for f in view["frames"] if f["x"]["present"]),None)
    vals=[None if anchor is None else sign*(view["goal"]-anchor)]
    for frame in view["frames"]:
        for name in world.FIELDS:
            other={"relative_left":"relative_right","relative_right":"relative_left"}.get(name,name) if sign==-1 else name
            val=frame[other]["value"]
            if val is not None:
                if name=="x":val=val-anchor
                val=sign*val
            vals.append(val)
    return tuple(sign*a for a in view["commands"]),tuple(vals)
def audit(views):
    counts={"pairs":0,"exact_raw":0,"exact_normalized":0,"near_normalized":0,"low_information":0}
    flagged=[]
    for a,b in itertools.combinations(SPLITS,2):
        for v,l in itertools.product(views[a],views[b]):
            counts["pairs"]+=1
            v1,v2=v["view"],l["view"]
            if dump(v1)==dump(v2):
                counts["exact_raw"]+=1;flagged.append((v["id"],l["id"],"raw"))
            cmd,x=vector(v1,1);best=None;low=False
            for sign in (1,-1):
                cmd2,y=vector(v2,sign)
                if cmd!=cmd2 or tuple(z is None for z in x)!=tuple(z is None for z in y):continue
                diffs=[abs(p-q) for p,q in zip(x,y) if p is not None]
                if len(diffs)<8:low=True;continue
                dist=max(diffs)
                if best is None or dist<best:best=dist
            if low:counts["low_information"]+=1
            if best==0:
                counts["exact_normalized"]+=1;flagged.append((v["id"],l["id"],"normalized"))
            elif best is not None and best<=20:
                counts["near_normalized"]+=1;flagged.append((v["id"],l["id"],"near"))
    return {"counts":counts,"flagged":flagged,"requires_review":bool(flagged or counts["low_information"])}
def train_export(raw,expected,blobs):
    m=manifest(raw,expected)
    plan=read_bundle(m,"allocation",blobs["allocation"])
    v=read_bundle(m,"train.views",blobs["train.views"])
    l=read_bundle(m,"train.labels",blobs["train.labels"])
    validate_pair(plan,"train",v,l)
    return [{"view":a["view"],"rows":b["rows"],"draws":b["draws"]} for a,b in zip(v,l)]
