"""Shared risk-only research candidate. No generator/evaluator imports."""
import math
import random
import model as b
import pilot_model as p
SCHEMA="PRD-001-development-v1"
ARMS=("A-001","B0")
EXTRA_CONTEXT=19
SLOPES=(.5,1.,2.)
OFFSETS=(-2.,-1.,0.,1.,2.)

def context(h,seq):
    def last(offset):
        for start in (32,22,12,2):
            if h[start+offset+1]:return h[start+offset],1.
        return 0.,0.
    v,vm=last(2);left,lm=last(6);right,rm=last(8)
    present=bool(lm or rm)
    distances=[x for x,m in ((left,lm),(right,rm)) if m]
    near=min(distances,key=abs) if present else 0.
    direction=1. if near>0 else -1. if near<0 else 0.
    approach=v*direction
    cumulative=[sum(seq[:i+1])*direction for i in range(3)]
    previous=sum(h[-3:])*direction
    return [v,vm,left,lm,right,rm,abs(near),float(present),direction,approach,max(0.,approach),previous,*cumulative,*[x/(.1+abs(near)) for x in cumulative],approach/(.1+abs(near))]

def features(h,seq,variant):
    return p.direct(h,seq,variant)+context(h,seq)
def sigmoid(z):
    if z>=0:return 1/(1+math.exp(-min(z,40.)))
    q=math.exp(max(z,-40.));return q/(1+q)
def bounded(q):return max(1e-6,min(1-1e-6,q))
def fit_head(rows,variant,seed):
    pairs=[(features(h,s,variant),y[1]) for h,s,t,y in rows]
    w=[0.]*len(pairs[0][0]);rng=random.Random(seed)
    order=list(range(len(pairs)))
    for epoch in range(8):
        rng.shuffle(order)
        for i in order:
            x,y=pairs[i]
            alpha=.7/(1+epoch/4)/(1e-6+b.dot(x,x))
            step=alpha*(y-sigmoid(b.dot(w,x)))
            for j,z in enumerate(x):w[j]=.99999*w[j]+step*z
    return w
def fit(arm,variant,groups):
    if arm not in ARMS or variant not in p.VARIANTS:raise ValueError("candidate")
    core,fold=p.fit(arm,variant,groups,0)
    family=p.prepare(groups);keys=sorted(family)
    heads=[fit_head(p.boot(family,keys,17+m),variant,17+m+2000) for m in range(5)]
    return {"schema":SCHEMA,"arm":arm,"variant":variant,"core":core,"risk_heads":heads},fold
def probabilities(a,view):
    h=b.encode(view)
    return [bounded(sum(sigmoid(b.dot(w,features(h,s,a["variant"]))) for w in a["risk_heads"])/5) for s in b.SEQS]
def calibrated(q,cal):
    if cal is None:return q
    v=bounded(q)
    return sigmoid(cal["slope"]*math.log(v/(1-v))+cal["offset"])
def scores_with(raw,risks):
    return [{"seq":row["seq"],"utility":row["utility"],"collision":q} for row,q in zip(raw["scores"],risks)]
def predict(a,view,cal):
    raw=p.predict(a["core"],view);head=probabilities(a,view)
    probs=[calibrated(q,cal) for q in head]
    return {"raw":raw,"head":head,"calibrated":probs,"choice":b.choose(scores_with(raw,probs))}
def fit_calibration(pairs):
    if not pairs:raise ValueError("no calibration observations")
    def score(a):
        return sum((calibrated(q,a)-y)**2 for q,y in pairs)/len(pairs)
    candidates=[{"slope":s,"offset":o} for s in SLOPES for o in OFFSETS]
    return min(candidates,key=lambda a:(score(a),abs(math.log(a["slope"])),abs(a["offset"]),a["slope"],a["offset"]))
