"""Family-weighted development diagnostics, no hypothesis decision."""
from collections import defaultdict
from itertools import combinations
import model as b
import metrics
import risk

def probability_pairs(labels,records,kind="head"):
    if len(labels)!=len(records):raise ValueError("prediction coverage")
    for label,record in zip(labels,records):
        if record["status"]!="ok":continue
        x=record["result"]["prediction"]
        probs=[r["collision"] for r in x["raw"]["scores"]] if kind=="legacy" else x[kind]
        byseq=dict(zip(b.SEQS,probs))
        for row in label["rows"]:yield byseq[tuple(row["seq"])],row["hit"]
def brier(pairs):
    pairs=list(pairs)
    return sum((q-y)**2 for q,y in pairs)/len(pairs) if pairs else None
def report(labels,records,prior,kind="calibrated",threshold=.1,iso=None):
    if not labels or len(labels)!=len(records):raise ValueError("metric coverage")
    families=defaultdict(list);strata=defaultdict(list);u=[];hits=[];coverage=[];ps=[];discord=[];prob_pairs=[]
    for label,rec in zip(labels,records):
        byseq=defaultdict(list)
        for row in label["rows"]:byseq[tuple(row["seq"])].append(row)
        if set(byseq)!=set(b.SEQS) or any(len(v)!=label["draws"] for v in byseq.values()):raise ValueError("branch coverage")
        choice=None
        if rec["status"]=="ok":
            x=rec["result"]["prediction"];raw=x["raw"]
            probs=[row["collision"] for row in raw["scores"]] if kind=="legacy" else x["head"] if kind=="head" else x["calibrated"]
            if iso is not None:probs=[iso[min(9,int(q*10))] for q in x["head"]]
            ps.extend(probs)
            if kind!="legacy":discord.extend(abs(a-q) for a,q in zip([r["collision"] for r in raw["scores"]],probs))
            for seq,q in zip(b.SEQS,probs):
                prob_pairs.extend((q,row["hit"]) for row in byseq[seq])
            counts=[sum(row["hit"] for row in byseq[seq]) for seq in b.SEQS]
            total=correct=0
            for i,j in combinations(range(27),2):
                if counts[i]==counts[j]:continue
                total+=1
                correct+=.5 if probs[i]==probs[j] else float((probs[i]-probs[j])*(counts[i]-counts[j])>0)
            if total:families[(label["family"],label["metadata"]["stratum"])].append(correct/total)
            # Original utility; only risk gate changes. Tie lexicographic.
            eligible=[(i,r["utility"]) for i,r in enumerate(raw["scores"]) if probs[i]<=threshold]
            if eligible:choice=b.SEQS[max(eligible,key=lambda v:(v[1],-v[0]))[0]]
        selected=choice is not None;coverage.append(int(selected));strata[label["metadata"]["stratum"]].append(int(selected))
        if selected:
            selected_rows=byseq[choice]
            u.append(sum(r["u"]/3000 for r in selected_rows)/len(selected_rows))
            hits.append(sum(r["hit"] for r in selected_rows)/len(selected_rows))
        else:u.append(-1.1);hits.append(0.)
    mean=lambda seq:sum(seq)/len(seq) if seq else None
    con=mean([mean(x) for x in families.values()])
    return {"utility":mean(u),"collision":mean(hits),"conditional_collision":sum(hits)/sum(coverage) if sum(coverage) else None,"coverage":mean(coverage),"stratum_coverage":{k:mean(v) for k,v in sorted(strata.items())},"abstentions":len(labels)-sum(coverage),"brier":brier(prob_pairs),"prior_brier":brier((prior,y) for q,y in prob_pairs),"reliability":metrics.reliability(prob_pairs),"distinct_risks":len(set(ps)),"risk_min":min(ps) if ps else None,"risk_max":max(ps) if ps else None,"concordance":con,"informative_families":len(families),"informative_strata":len({k[1] for k in families}),"risk_vs_legacy_mae":mean(discord),"valid_vectors":sum(r["status"]=="ok" for r in records),"expected_vectors":len(records),"timeouts":sum(r["status"]=="timeout" for r in records),"invalid":sum(r["status"]=="invalid" for r in records)}
def gates(m,overlap,p95,resource_ok):
    return {"coverage_overall":m["coverage"]>=.5,"coverage_strata":len(m["stratum_coverage"])==3 and min(m["stratum_coverage"].values())>=.25,"collision":m["collision"]<=.10,"brier":m["brier"] is not None and m["brier"]<=m["prior_brier"],"discrimination":m["concordance"] is not None and m["concordance"]>.5 and m["informative_families"]>=5 and m["informative_strata"]>=2,"complete":m["valid_vectors"]==m["expected_vectors"] and not m["timeouts"] and not m["invalid"],"overlap":not overlap,"resource":resource_ok and p95 is not None and p95<=50}
def choose_trial(trials):
    good=[t for t in trials if all(t["gates"].values())]
    if good:return max(good,key=lambda t:(t["metrics"]["utility"],t["variant"]=="compact")),True
    return min(trials,key=lambda t:(t["metrics"]["collision"],-t["metrics"]["utility"],t["variant"]!="compact")),False
def horizon(arm,views,labels,records,prior):
    if arm!="A-001":return []
    wrapped=[]
    for row in records:
        if row["status"]!="ok":wrapped.append({"status":row["status"]});continue
        x=row["result"]["prediction"]
        wrapped.append({"status":"ok","result":{"raw":x["raw"],"choice":x["choice"]}})
    return metrics.assess(arm,views,labels,wrapped,None,prior)["horizon"]
