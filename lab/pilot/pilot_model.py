"""VP-001 development candidates, pure Python; no simulator/evaluator imports."""
import math
import random
import model as b

SCHEMA="VP-001-pilot-v1"
VARIANTS=("compact","enriched")
def extra(h,seq):
    z=h[32:42:2];prev=h[22:32:2]
    return [max(0.,x) for x in z]+[max(0.,-x) for x in z]+[x-y for x,y in zip(z,prev)]+[z[i]*z[j] for i in range(5) for j in range(i+1,5)]+[abs(a)*abs(x) for a in seq for x in z]
EXTRA=40
def direct(h,seq,variant):
    return b.basis(h,seq)+(extra(h,seq) if variant=="enriched" else [])
def trans(h,prefix,k,previous,variant):
    seq=tuple(prefix)+(0,)*(3-len(prefix))
    return b.transition(h,prefix,k,previous)+(extra(h,seq) if variant=="enriched" else [])
def first(w,h,seq,variant):
    x,v,p=b.linear(w,trans(h,seq[:1],0,None,variant))
    return [b.clip(x,-20.,20.),b.clip(v,-1.,1.),b.clip(p,0.,1.)]
def folds(families):
    ordered=sorted(set(families))
    if len(ordered)<3:raise ValueError("three families required")
    return {f:i%3 for i,f in enumerate(ordered)}
def prepare(groups):
    family={}
    for g in groups:
        if set(g)!={"family","view","rows","draws"} or type(g["family"]) is not str:raise ValueError("family training schema")
        rows=b.prepare([{k:g[k] for k in ("view","rows","draws")}])[0]
        family.setdefault(g["family"],[]).extend(rows)
    return family
def boot(family,keys,seed):
    rng=random.Random(seed)
    return [r for _ in keys for r in family[keys[rng.randrange(len(keys))]]]
def transition_rows(rows,variant,first_only=False):
    return [(trans(h,s[:k+1],k,None if k==0 else t[k-1],variant),t[k],k) for h,s,t,y in rows for k in (range(1) if first_only else range(3))]
def fit_transition(rows,variant,seed,first_only=False):
    return b.fit_linear([(x,y) for x,y,k in transition_rows(rows,variant,first_only)],seed)
def fit(arm,variant,groups,seed=0):
    if arm not in b.ARMS or variant not in VARIANTS or (arm in ("B1","B2") and variant!="compact") or seed!=0:raise ValueError("pilot config")
    fam=prepare(groups);keys=sorted(fam);fold=folds(keys)
    a={"schema":SCHEMA,"arm":arm,"variant":variant,"seed":seed,"members":[]}
    receipt={"families":len(keys),"fold_counts":[sum(fold[k]==i for k in keys) for i in range(3)],"oof_rows":0,"fold_overlap":0,"fold_receipts":[]}
    if arm=="B2":
        a["means"]=b.fit("B2",[{k:g[k] for k in ("view","rows","draws")} for g in groups],seed)["means"]
        return a,receipt
    for m in range(5):
        ms=seed*1009+17+m;rows=boot(fam,keys,ms)
        if arm=="B0":
            a["members"].append({"head":b.fit_linear([(direct(h,s,variant),y) for h,s,t,y in rows],ms)})
            continue
        first_only=arm=="B1"
        oof={};residuals=[[],[],[]]
        for k in range(3):
            train=[f for f in keys if fold[f]!=k];held=[f for f in keys if fold[f]==k]
            if set(train)&set(held):raise AssertionError("fold leakage")
            w=fit_transition(boot(fam,train,ms+100*(k+1)),variant,ms+100*(k+1),first_only)
            for family in held:
                source=fam[family]
                if first_only:oof[family]=[(direct(h,s,variant)+first(w,h,s,variant),y) for h,s,t,y in source]
                else:
                    for x,y,step in transition_rows(source,variant):
                        residuals[step].append([target-p for target,p in zip(y,b.linear(w,x))])
            count=sum(len(fam[f]) for f in held)
            receipt["oof_rows"]+=count*(1 if first_only else 3)
            receipt["fold_receipts"].append({"member":m,"fold":k,"train_families":len(train),"held_families":len(held),"held_rows":count,"overlap":len(set(train)&set(held))})
        w=fit_transition(rows,variant,ms,first_only)
        rng=random.Random(ms+900)
        if arm=="A-001":
            bank=[[pool[rng.randrange(len(pool))] for _ in range(64)] for pool in residuals]
            a["members"].append({"transition":w,"residuals":bank})
        else:
            if set(oof)!=set(keys):raise AssertionError("OOF coverage")
            terminal_rng=random.Random(ms)
            terminal=[r for _ in keys for r in oof[keys[terminal_rng.randrange(len(keys))]]]
            a["members"].append({"one":w,"head":b.fit_linear(terminal,ms+1000)})
    return a,receipt
def predict(a,view):
    h=b.encode(view);arm=a["arm"];variant=a["variant"];scores=[];indices=[]
    if arm=="A-001":
        for m,count in enumerate(b.DRAWS):
            rng=random.Random(a["seed"]*1009+700+m)
            indices.append([tuple(rng.randrange(64) for _ in range(3)) for _ in range(count)])
    for j,s in enumerate(b.SEQS):
        vals=[];member_means=[];samples=[];firsts=[]
        if arm=="A-001":
            for member,drawset in zip(a["members"],indices):
                current=[]
                for draw in drawset:
                    prev=None;trace=[]
                    for k,i in enumerate(draw):
                        if prev is None or prev[2]==0:
                            raw=b.linear(member["transition"],trans(h,s[:k+1],k,prev,variant))
                            x,v,p=[x+r for x,r in zip(raw,member["residuals"][k][i])]
                            hit=float(b.clip(p,0.,1.)>=.5)
                            prev=(b.clip(x,-20.,20.),0. if hit else b.clip(v,-1.,1.),hit)
                        trace.append(prev)
                    u=b.sample_utility(trace,h,s);vals.append((u,trace[-1][2]));current.append(u);samples.append(trace)
                member_means.append(sum(current)/len(current))
        elif arm=="B2":vals=[a["means"][j]];member_means=[vals[0][0]]
        else:
            x=direct(h,s,variant)
            for member in a["members"]:
                inp=x
                if arm=="B1":
                    state=first(member["one"],h,s,variant);firsts.append(state);inp=x+state
                u,p=b.linear(member["head"],inp)
                vals.append((b.clip(u,-1.1,1.),b.clip(p,0.,1.)));member_means.append(vals[-1][0])
        score={"seq":list(s),"utility":b.clip(sum(u for u,p in vals)/len(vals),-1.1,1.),"collision":b.clip(sum(p for u,p in vals)/len(vals),0.,1.),"member_utility_range":max(member_means)-min(member_means)}
        if arm=="A-001":score["samples"]=samples
        if arm=="B1":score["first_step"]=firsts
        scores.append(score)
    choice=b.choose(scores)
    return {"scores":scores,"choice":choice,"status":"selected" if choice is not None else "abstain"}
def bin_index(p):
    if not math.isfinite(p) or not 0<=p<=1:raise ValueError("invalid probability")
    return min(9,int(p*10))
def calibrate(out,table):
    if table is None:return out["choice"]
    return b.choose([{"seq":row["seq"],"utility":row["utility"],"collision":table[bin_index(row["collision"])]} for row in out["scores"]])
def stats(a):
    learned=0;residuals=0
    for m in a["members"]:
        for k,v in m.items():
            if k=="residuals":residuals+=sum(len(row) for pool in v for row in pool)
            else:learned+=sum(map(len,v))
    if a["arm"]=="B2":learned=54
    return {"learned":learned,"residuals":residuals}
