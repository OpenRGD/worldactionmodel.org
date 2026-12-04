"""Development diagnostics; no scientific hypothesis decision."""
import math
import model as b
import pilot_model as p

def probability_rows(views,labels,records):
    if len(views)!=len(labels) or len(views)!=len(records) or [v["id"] for v in views]!=[l["id"] for l in labels]:raise ValueError("metric coverage")
    for v,l,r in zip(views,labels,records):
        if r["status"]!="ok":continue
        scores=r["result"]["raw"]["scores"]
        mapping={tuple(s["seq"]):s for s in scores}
        for row in l["rows"]:yield mapping[tuple(row["seq"])],row
def fit_calibration(rows,prior):
    if not 0<=prior<=1:raise ValueError("prior")
    count=[0]*10;hits=[0]*10
    for score,row in rows:
        k=p.bin_index(score["collision"]);count[k]+=1;hits[k]+=row["hit"]
    if not sum(count):raise ValueError("no valid calibration outputs")
    pools=[]
    for i in range(10):
        pools.append([i,i,hits[i]+2*prior,count[i]+2])
        while len(pools)>1 and pools[-2][2]/pools[-2][3]>pools[-1][2]/pools[-1][3]:
            a,c=pools[-2:];pools[-2:]=[[a[0],c[1],a[2]+c[2],a[3]+c[3]]]
    table=[0.]*10
    for lo,hi,h,n in pools:
        for i in range(lo,hi+1):table[i]=h/n
    return table,count
def reliability(pairs):
    bins=[{"n":0,"p":0.,"y":0} for _ in range(10)]
    for prob,hit in pairs:
        k=p.bin_index(prob);q=bins[k];q["n"]+=1;q["p"]+=prob;q["y"]+=hit
    return [{"n":q["n"],"predicted":q["p"]/q["n"] if q["n"] else None,"observed":q["y"]/q["n"] if q["n"] else None} for q in bins]
def assess(arm,views,labels,records,table,prior):
    rows=list(probability_rows(views,labels,records));n=len(rows)
    raw=[(s["collision"],r["hit"]) for s,r in rows]
    calibrated=[(table[p.bin_index(q)] if table is not None else q,y) for q,y in raw]
    def brier(pairs):return sum((q-y)**2 for q,y in pairs)/len(pairs) if pairs else None
    def decisions(use_calibration):
        u=0.;hit=0.;selected=0
        for v,l,r in zip(views,labels,records):
            choice=(r["result"]["choice"] if use_calibration else r["result"]["raw"]["choice"]) if r["status"]=="ok" else None
            if choice is None:u-=1.1;continue
            selected+=1
            branch=[row for row in l["rows"] if row["seq"]==choice]
            if len(branch)!=l["draws"]:raise ValueError("branch coverage")
            u+=sum(row["u"]/3000. for row in branch)/len(branch)
            hit+=sum(row["hit"] for row in branch)/len(branch)
        return {"utility":u/len(views),"collision":hit/len(views),"coverage":selected/len(views),"abstentions":len(views)-selected}
    horizon=[]
    for k in range(3 if arm=="A-001" else 1 if arm=="B1" else 0):
        xs=[];vs=[];xc=[];vc=[];xw=[];vw=[]
        for score,row in rows:
            samples=[t[k] for t in score["samples"]] if arm=="A-001" else score["first_step"]
            truth=row["trace"][k]
            for i,scale,errors,coverage,width in ((0,1000,xs,xc,xw),(1,240,vs,vc,vw)):
                vals=sorted(t[i]*scale for t in samples)
                errors.append(abs(sum(vals)/len(vals)-truth[i]))
                if arm=="A-001":
                    lo=vals[math.ceil(.05*len(vals))-1];hi=vals[math.ceil(.95*len(vals))-1]
                    coverage.append(float(lo<=truth[i]<=hi));width.append(hi-lo)
        mean=lambda v:sum(v)/len(v) if v else None
        horizon.append({"step":k+1,"position_mae_lattice":mean(xs),"velocity_mae_lattice":mean(vs),"position_90_coverage":mean(xc),"velocity_90_coverage":mean(vc),"position_90_width":mean(xw),"velocity_90_width":mean(vw)})
    return {"raw_decision":decisions(False),"calibrated_decision":decisions(True),"raw_brier":brier(raw),"calibrated_brier":brier(calibrated),"training_prior_brier":brier([(prior,y) for q,y in raw]),"branch_diagnostics_n":n,"expected_branch_n":sum(len(l["rows"]) for l in labels),"observed_collisions":sum(y for q,y in raw),"reliability_raw":reliability(raw),"reliability_calibrated":reliability(calibrated),"horizon":horizon,"timeouts":sum(r["status"]=="timeout" for r in records),"invalid":sum(r["status"]=="invalid" for r in records)}
def choose_trial(trials):
    eligible=[t for t in trials if t["selection"]["raw_decision"]["collision"]<=.10 and t["selection"]["timeouts"]==0 and t["selection"]["invalid"]==0]
    if eligible:return max(eligible,key=lambda t:(t["selection"]["raw_decision"]["utility"],t["variant"]=="compact")),True
    return min(trials,key=lambda t:(t["selection"]["raw_decision"]["collision"],-t["selection"]["raw_decision"]["utility"],t["variant"]!="compact")),False
