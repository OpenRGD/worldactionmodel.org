"""Exact prefix reuse and observed-context residual selection; no oracle imports."""
import random
import time
import model as b
import pilot_model as p
import risk
SCHEMA="PEU001-public-development-v1"
CONTEXTS=("sparse","near","far")
MODES=("pooled","context","direct")
def context(h):
    if sum(not h[i] for i in (33,35,37,39,41))>=2:return "sparse"
    endpoints=[]
    for offset in (6,8):
        for start in (32,22,12,2):
            if h[start+offset+1]:
                endpoints.append(h[start+offset]);break
    if not endpoints:return "sparse"
    return "near" if min(map(abs,endpoints))<=.45 else "far"
def probabilities(a,view):
    h=b.encode(view)
    # Exact same feature values and dot/sum order; construct once per sequence.
    out=[]
    for seq in b.SEQS:
        x=risk.features(h,seq,a["variant"])
        out.append(risk.bounded(sum(risk.sigmoid(b.dot(w,x)) for w in a["risk_heads"])/5))
    return out
def cached_core(a,view,mode="pooled"):
    if mode not in ("pooled","context"):raise ValueError("predictive mode")
    core=a["core"];h=b.encode(view);variant=core["variant"];bucket=context(h)
    traces={s:[] for s in b.SEQS};counts=0;fallback=0
    member_sizes=[]
    for m,(member,count) in enumerate(zip(core["members"],b.DRAWS)):
        rng=random.Random(core["seed"]*1009+700+m)
        bank=member["residuals"]
        if mode=="context":
            chosen=a["contexts"][m][bucket]
            fallback+=sum(v is None for v in chosen)
            bank=[g if c is None else c for g,c in zip(bank,chosen)]
        member_sizes.append(count)
        for _ in range(count):
            indices=tuple(rng.randrange(64) for _ in range(3));cache={():None}
            for seq in b.SEQS:
                trace=[]
                for k,i in enumerate(indices):
                    prefix=seq[:k+1]
                    if prefix not in cache:
                        prev=cache[prefix[:-1]]
                        if prev is None or prev[2]==0:
                            raw=b.linear(member["transition"],p.trans(h,prefix,k,prev,variant))
                            x,v,q=[x+r for x,r in zip(raw,bank[k][i])]
                            hit=float(b.clip(q,0.,1.)>=.5)
                            prev=(b.clip(x,-20.,20.),0. if hit else b.clip(v,-1.,1.),hit)
                            counts+=1
                        cache[prefix]=prev
                    trace.append(cache[prefix])
                traces[seq].append(trace)
    scores=[]
    # Original seq/member/draw aggregation order, including all ties.
    for seq in b.SEQS:
        samples=traces[seq]
        vals=[(b.sample_utility(t,h,seq),t[-1][2]) for t in samples]
        member_means=[];offset=0
        for n in member_sizes:
            member_means.append(sum(u for u,q in vals[offset:offset+n])/n);offset+=n
        scores.append({"seq":list(seq),"utility":b.clip(sum(u for u,q in vals)/len(vals),-1.1,1.),"collision":b.clip(sum(q for u,q in vals)/len(vals),0.,1.),"member_utility_range":max(member_means)-min(member_means),"samples":samples})
    choice=b.choose(scores)
    raw={"scores":scores,"choice":choice,"status":"selected" if choice is not None else "abstain"}
    return raw,{"active_transitions":counts,"reference_active_transitions":transition_counts(raw)[0],"context":bucket,"fallback_member_steps":fallback}
def transition_counts(raw):
    # Reconstruct active reference and unique active prefixes from retained traces.
    active=0;unique=set()
    for seq,row in zip(b.SEQS,raw["scores"]):
        for draw,trace in enumerate(row["samples"]):
            for k in range(3):
                if k==0 or trace[k-1][2]==0:
                    active+=1;unique.add((draw,seq[:k+1]))
    return active,len(unique)
def predict(a,view,cal,mode):
    start=time.monotonic_ns()
    if mode=="direct":
        if a["arm"]!="B0":raise ValueError("direct arm")
        raw=p.predict(a["core"],view);count={"active_transitions":0,"reference_active_transitions":0,"context":None,"fallback_member_steps":0}
    elif mode=="reference":
        if a["arm"]!="A-001":raise ValueError("reference arm")
        raw=p.predict(a["core"],view);n,_=transition_counts(raw)
        count={"active_transitions":n,"reference_active_transitions":n,"context":context(b.encode(view)),"fallback_member_steps":0}
    else:
        if a["arm"]!="A-001":raise ValueError("predictive arm")
        raw,count=cached_core(a,view,mode)
    t1=time.monotonic_ns()
    head=risk.probabilities(a,view) if mode=="reference" else probabilities(a,view)
    t2=time.monotonic_ns()
    probs=[risk.calibrated(q,cal) for q in head]
    out={"raw":raw,"head":head,"calibrated":probs,"choice":b.choose(risk.scores_with(raw,probs))}
    t3=time.monotonic_ns()
    return out,{**count,"core_ns":t1-start,"risk_ns":t2-t1,"calibration_selection_ns":t3-t2}
