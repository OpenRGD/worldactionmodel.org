"""C-001 public fixture candidates. No imports of world, oracle or runtime."""
from itertools import product
import math
import operator
import random
import json
from hashlib import sha256

ARMS=("A-001","B0","B1","B2")
SEQS=tuple(product((-1,0,1),repeat=3))
FIELDS=("x","v","relative_goal","relative_left","relative_right")
DRAWS=(7,7,6,6,6)
SCHEMA="C-001-fixture-v1"

def dump(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")

def clip(x,lo,hi):
    if not math.isfinite(x):
        raise ValueError("nonfinite prediction")
    return max(lo,min(hi,x))

def valid_seq(seq):
    return type(seq) in (tuple,list) and len(seq)==3 and all(type(a) is int and a in (-1,0,1) for a in seq)

def encode(view):
    if type(view) is not dict or set(view)!={"frames","commands","goal"} or type(view["goal"]) is not int or not valid_seq(view["commands"]) or type(view["frames"]) is not list or len(view["frames"])!=4:
        raise ValueError("invalid or privileged observation fields")
    out=[1.,view["goal"]/1000.]
    for frame in view["frames"]:
        if type(frame) is not dict or set(frame)!=set(FIELDS):
            raise ValueError("invalid frame fields")
        for field in FIELDS:
            pair=frame[field]
            if type(pair) is not dict or set(pair)!={"value","present"} or type(pair["present"]) is not bool:
                raise ValueError("invalid observation mask")
            val=pair["value"]
            if (pair["present"] and type(val) is not int) or (not pair["present"] and val is not None):
                raise ValueError("invalid masked value")
            out.extend((0. if val is None else val/(240. if field=="v" else 1000.),float(pair["present"])))
    out.extend(map(float,view["commands"]))
    if not all(map(math.isfinite,out)): raise ValueError("nonfinite observation")
    return out

def basis(h,seq):
    a,b,c=seq
    recent=h[32:42]
    history=h[-3:]
    return h+[float(a),float(b),float(c),abs(a),abs(b),abs(c),a*b,b*c,a*c,a+b+c]+[x*x for x in recent[::2]]+[a*x for a in seq for x in recent+history]

def transition(h,prefix,k,previous):
    # No future command enters this vector.
    seq=tuple(prefix)+(0,)*(3-len(prefix))
    prev=(0.,0.,0.) if previous is None else previous
    return basis(h,seq)+[float(k==i) for i in range(3)]+list(prev)+[float(previous is not None),prev[0]*seq[k],prev[1]*seq[k]]

def dot(w,x):
    return sum(map(operator.mul,w,x))

def linear(w,x):
    return [dot(row,x) for row in w]

def fit_linear(rows,seed):
    if not rows: raise ValueError("empty fit")
    dim=len(rows[0][0]); heads=len(rows[0][1])
    weights=[[0.]*dim for _ in range(heads)]
    order=list(range(len(rows)));rng=random.Random(seed)
    for epoch in range(4):
        rng.shuffle(order)
        for i in order:
            x,y=rows[i]
            alpha=.35/(1.+epoch)/(1e-6+dot(x,x))
            for w,target in zip(weights,y):
                step=alpha*(target-dot(w,x))
                for j,val in enumerate(x):
                    w[j]=.99999*w[j]+step*val
    return weights

def prepare(groups):
    if type(groups) is not list or not groups: raise ValueError("empty training groups")
    out=[]
    for group in groups:
        if set(group)!={"view","rows","draws"} or type(group["draws"]) is not int or group["draws"]<=0:
            raise ValueError("invalid training group")
        h=encode(group["view"]); rows=[]; seen=set()
        for row in group["rows"]:
            if set(row)!={"seq","draw","trace","u","hit"} or not valid_seq(row["seq"]) or type(row["draw"]) is not int or not 0<=row["draw"]<group["draws"]:
                raise ValueError("invalid training branch")
            seq=tuple(row["seq"]);key=(seq,row["draw"])
            if key in seen: raise ValueError("duplicate branch")
            seen.add(key)
            trace=row["trace"];u=row["u"];hit=row["hit"]
            if type(u) is not int or not -3300<=u<=3000 or type(hit) is not int or hit not in (0,1) or type(trace) is not list or len(trace)!=3:
                raise ValueError("invalid outcome")
            for f in trace:
                if type(f) is not list or len(f)!=3 or type(f[0]) is not int or type(f[1]) is not int or abs(f[1])>240 or type(f[2]) is not bool:
                    raise ValueError("invalid future state")
            if int(trace[-1][2])!=hit: raise ValueError("inconsistent collision")
            rows.append((h,seq,tuple((x/1000.,v/240.,float(c)) for x,v,c in trace),(u/3000.,float(hit))))
        if seen!={(s,k) for s in SEQS for k in range(group["draws"])}: raise ValueError("incomplete branches")
        out.append(rows)
    return out

def fit(arm,groups,seed):
    if arm not in ARMS or type(seed) is not int: raise ValueError("invalid fit")
    grouped=prepare(groups);allrows=[r for g in grouped for r in g]
    artifact={"schema":SCHEMA,"arm":arm,"seed":seed,"members":[]}
    if arm=="B2":
        artifact["means"]=[[sum(y[k] for h,s,t,y in allrows if s==seq)/sum(s==seq for h,s,t,y in allrows) for k in range(2)] for seq in SEQS]
        return artifact
    for m in range(5):
        ms=seed*1009+17+m; rng=random.Random(ms)
        rows=[r for _ in grouped for r in grouped[rng.randrange(len(grouped))]]
        if arm=="A-001":
            trans=[(transition(h,seq[:k+1],k,None if k==0 else trace[k-1]),trace[k]) for h,seq,trace,y in rows for k in range(3)]
            w=fit_linear(trans,ms)
            residuals=[]
            for _ in range(64):
                x,y=trans[rng.randrange(len(trans))]
                residuals.append([target-p for target,p in zip(y,linear(w,x))])
            member={"transition":w,"residuals":residuals}
        elif arm=="B0":
            member={"head":fit_linear([(basis(h,seq),y) for h,seq,t,y in rows],ms)}
        else:
            one=fit_linear([(transition(h,seq[:1],0,None),t[0]) for h,seq,t,y in rows],ms)
            terminal=[(basis(h,seq)+one_state(one,h,seq),y) for h,seq,t,y in rows]
            member={"one":one,"head":fit_linear(terminal,ms+100)}
        artifact["members"].append(member)
    return artifact

def one_state(w,h,seq):
    x,v,p=linear(w,transition(h,seq[:1],0,None))
    return [clip(x,-20.,20.),clip(v,-1.,1.),clip(p,0.,1.)]

def stats(artifact):
    members=artifact["members"]; params=0; residuals=0
    for member in members:
        for key,mat in member.items():
            n=sum(len(row) for row in mat)
            if key=="residuals": residuals+=n
            else: params+=n
    if artifact["arm"]=="B2": params+=sum(map(len,artifact["means"]))
    raw=dump(artifact)
    return {"learned_scalars":params,"residual_scalars":residuals,"artifact_bytes":len(raw),"artifact_sha256":sha256(raw).hexdigest()}

def predicted_trace(member,h,seq,indices):
    prev=None; trace=[]
    for k,index in enumerate(indices):
        if prev is None or prev[2]==0:
            raw=linear(member["transition"],transition(h,seq[:k+1],k,prev))
            x,v,p=[a+b for a,b in zip(raw,member["residuals"][index])]
            hit=float(clip(p,0.,1.)>=.5)
            prev=(clip(x,-20.,20.),0. if hit else clip(v,-1.,1.),hit)
        trace.append(prev)
    return trace

def sample_utility(trace,h,seq):
    x,v,hit=trace[-1]
    return 1.-min(1.,abs(x-h[1]))-.1*sum(map(abs,seq))/3.-hit

def choose(scores):
    if len(scores)!=27 or [tuple(row["seq"]) for row in scores]!=list(SEQS): raise ValueError("incomplete score table")
    best=None; best_u=None
    for row in scores:
        u,p=row["utility"],row["collision"]
        if not math.isfinite(u) or not -1.100000000001<=u<=1.000000000001 or not math.isfinite(p) or not 0<=p<=1:
            raise ValueError("invalid score")
        if p<=.10 and (best_u is None or u>best_u):
            best=list(row["seq"]);best_u=u
    return best

def predict(artifact,view):
    if artifact["schema"]!=SCHEMA or artifact["arm"] not in ARMS: raise ValueError("invalid artifact")
    arm=artifact["arm"];members=artifact["members"];h=encode(view)
    indices=[]
    if arm=="A-001":
        for m,count in enumerate(DRAWS):
            rng=random.Random(artifact["seed"]*1009+700+m)
            indices.append([tuple(rng.randrange(len(members[m]["residuals"])) for _ in range(3)) for _ in range(count)])
    scores=[]
    for j,seq in enumerate(SEQS):
        vals=[];member_means=[];samples=[];first=[]
        if arm=="A-001":
            for member,drawset in zip(members,indices):
                current=[]
                for draw in drawset:
                    trace=predicted_trace(member,h,seq,draw)
                    sample=(sample_utility(trace,h,seq),trace[-1][2])
                    vals.append(sample);current.append(sample[0]);samples.append(trace)
                member_means.append(sum(current)/len(current))
        elif arm=="B2":
            vals=[artifact["means"][j]];member_means=[vals[0][0]]
        else:
            x=basis(h,seq)
            for member in members:
                if arm=="B1":
                    state=one_state(member["one"],h,seq);first.append(state);inp=x+state
                else: inp=x
                u,p=linear(member["head"],inp)
                vals.append((clip(u,-1.1,1.),clip(p,0.,1.)))
                member_means.append(vals[-1][0])
        score={"seq":list(seq),"utility":clip(sum(v[0] for v in vals)/len(vals),-1.1,1.),"collision":clip(sum(v[1] for v in vals)/len(vals),0.,1.),"member_utility_range":max(member_means)-min(member_means)}
        if arm=="A-001": score["samples"]=samples
        if arm=="B1": score["first_step"]=first
        scores.append(score)
    choice=choose(scores)
    return {"scores":scores,"choice":choice,"status":"selected" if choice is not None else "abstain"}
