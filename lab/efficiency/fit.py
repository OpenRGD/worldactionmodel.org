"""Seed-aware local extension using existing VP/PRD fit primitives."""
import random
import model as b
import pilot_model as p
import risk
import compute as c
def fit(arm,groups,seed):
    if arm not in ("A-001","B0") or type(seed) is not int or seed not in range(5):raise ValueError("seed/arm")
    fam=p.prepare(groups);keys=sorted(fam);fold=p.folds(keys)
    variant="compact";core={"schema":p.SCHEMA,"arm":arm,"variant":variant,"seed":seed,"members":[]}
    contexts=[];support=[];oof_rows=0
    for m in range(5):
        ms=seed*1009+17+m;rows=p.boot(fam,keys,ms)
        if arm=="B0":
            core["members"].append({"head":b.fit_linear([(p.direct(h,s,variant),y) for h,s,t,y in rows],ms)})
            continue
        pools=[[],[],[]]
        byctx={z:[[],[],[]] for z in c.CONTEXTS}
        sources={z:[set(),set(),set()] for z in c.CONTEXTS}
        for k in range(3):
            train=[f for f in keys if fold[f]!=k];held=[f for f in keys if fold[f]==k]
            if set(train)&set(held):raise AssertionError("OOF leakage")
            w=p.fit_transition(p.boot(fam,train,ms+100*(k+1)),variant,ms+100*(k+1))
            for family in held:
                # The original transition row order is unchanged.
                for h,seq,trace,y in fam[family]:
                    z=c.context(h)
                    for x,target,step in p.transition_rows([(h,seq,trace,y)],variant):
                        error=[t-q for t,q in zip(target,b.linear(w,x))]
                        pools[step].append(error);byctx[z][step].append(error);sources[z][step].add(family);oof_rows+=1
        w=p.fit_transition(rows,variant,ms)
        rng=random.Random(ms+900)
        bank=[[pool[rng.randrange(len(pool))] for _ in range(64)] for pool in pools]
        core["members"].append({"transition":w,"residuals":bank})
        crng=random.Random(ms+1900);context_bank={};receipt={}
        for z in c.CONTEXTS:
            context_bank[z]=[];receipt[z]=[]
            for k,pool in enumerate(byctx[z]):
                n=len(pool);nf=len(sources[z][k]);ok=n>=64 and nf>=2
                context_bank[z].append([pool[crng.randrange(n)] for _ in range(64)] if ok else None)
                receipt[z].append({"rows":n,"families":nf,"fallback":not ok})
        contexts.append(context_bank);support.append(receipt)
    heads=[risk.fit_head(p.boot(fam,keys,seed*1009+17+m),variant,seed*1009+17+m+2000) for m in range(5)]
    a={"schema":c.SCHEMA,"arm":arm,"variant":variant,"seed":seed,"core":core,"risk_heads":heads,"contexts":contexts}
    return a,{"families":len(keys),"fold_counts":[sum(fold[f]==k for f in keys) for k in range(3)],"oof_rows":oof_rows,"context_support":support}
