"""Abstract statistical design calculations only; no world/model/evaluator import."""
from math import comb,ceil,sqrt,isfinite
import random

STRATA=("benign","delayed","missingness")
SEEDS=(0,1,2,3,4)
UTILITY_MARGIN=.05
COLLISION_MARGIN=.01
BOOTSTRAP_SEED=20261203
PLANNING_SEED=20261204 # mathematical fixture RNG only, never a world/data seed
REPS=64
INNER=512
def strata_counts(n):
    if type(n) is not int or n<3:raise ValueError("family count")
    return tuple(n//3+int(i<n%3) for i in range(3))
def informative_probability(counts,probs):
    if len(counts)!=3 or len(probs)!=3 or any(type(n) is not int or n<0 for n in counts) or any(not isfinite(p) or not 0<=p<=1 for p in probs):raise ValueError("informative assumptions")
    dp={(0,0):1.}
    for n,p in zip(counts,probs):
        nextdp={}
        for k in range(n+1):
            mass=comb(n,k)*p**k*(1-p)**(n-k)
            for (total,nonzero),v in dp.items():
                key=(min(5,total+k),min(2,nonzero+int(k>0)))
                nextdp[key]=nextdp.get(key,0.)+mass*v
        dp=nextdp
    return dp.get((5,2),0.)
def halfwidth(n,sd):
    if n<=0 or sd<0:raise ValueError("precision assumptions")
    return 1.96*sd/sqrt(n)
def indicative_n(sd,gap):
    if sd<0 or gap<=0:raise ValueError("precision assumptions")
    return ceil((2.802*sd/gap)**2)
def score_fixture(status,u=None,collision=None):
    if status in ("abstain","timeout","crash","invalid"):return (-1.1,0.,0)
    if status!="selected" or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) for x in (u,collision)) or not -1.1<=u<=1 or not 0<=collision<=1:raise ValueError("invalid abstract fixture")
    return (u,collision,1)
def family_pair(seed_pairs):
    # Abstract, already paired scored attempts. No production evidence adapter.
    if set(seed_pairs)!=set(SEEDS):raise ValueError("incomplete paired seeds")
    result=[]
    length=None
    for seed in SEEDS:
        rows=seed_pairs[seed]
        if not rows or (length is not None and len(rows)!=length):raise ValueError("missing paired attempts")
        length=len(rows)
        diffs=[]
        for pair in rows:
            if len(pair)!=2:raise ValueError("unpaired attempt")
            a,b=(score_fixture(*v) for v in pair)
            diffs.append((a[0]-b[0],a[1]-b[1]))
        result.append(tuple(sum(x[i] for x in diffs)/len(diffs) for i in range(2)))
    return tuple(sum(x[i] for x in result)/len(result) for i in range(2))
def nearest(values,q):
    if not values or not 0<q<=1:raise ValueError("quantile")
    return sorted(values)[ceil(q*len(values))-1]
def bootstrap(groups,reps=10000,seed=BOOTSTRAP_SEED):
    # One row=(paired utility, paired collision) per synthetic independent family.
    # Shared sample index for both deltas; exact fixed stratum counts.
    if set(groups)!=set(STRATA) or type(reps) is not int or not 1<=reps<=10000:raise ValueError("abstract bootstrap scope")
    pools=[groups[z] for z in STRATA]
    if any(not pool for pool in pools):raise ValueError("missing stratum")
    if any(len(x)!=2 or not all(isfinite(q) for q in x) or not -2.1<=x[0]<=2.1 or not -1<=x[1]<=1 for pool in pools for x in pool):raise ValueError("pair domain")
    n=sum(map(len,pools));rng=random.Random(seed);us=[];cs=[]
    for _ in range(reps):
        u=c=0.
        for pool in pools:
            length=len(pool)
            for _ in range(length):
                a,b=pool[rng.randrange(length)];u+=a;c+=b
        us.append(u/n);cs.append(c/n)
    return {"utility":(nearest(us,.025),nearest(us,.975)),"collision":(nearest(cs,.025),nearest(cs,.975)),"families":n,"resamples":reps}
def conditional_rules(intervals,*,valid=True,a_resource=True,b_resource=True,a_brier=True,coverage=True):
    # Hypothetical rule checks only, no research assessment or evidence record.
    if not valid:return {"utility_A":False,"collision_A":False,"joint_A":False,"utility_B":False,"collision_B":False,"joint_B":False,"valid":False}
    ul,uu=intervals["utility"];cl,cu=intervals["collision"]
    if not all(isfinite(x) for x in (ul,uu,cl,cu)) or ul>uu or cl>cu:raise ValueError("interval")
    ua=ul>=UTILITY_MARGIN;ca=cu<=COLLISION_MARGIN
    ub=uu<UTILITY_MARGIN;cb=-cl<=COLLISION_MARGIN
    return {"utility_A":ua,"collision_A":ca,"joint_A":ua and ca and a_resource and b_resource and a_brier and coverage,"utility_B":ub,"collision_B":cb,"joint_B":ub and cb and b_resource and coverage,"valid":True}
def wilson(k,n):
    if not 0<=k<=n or n<=0:raise ValueError("MC count")
    z=1.96;p=k/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den;radius=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0.,center-radius),min(1.,center+radius)]
SCENARIOS=(
 ("advantage_low_variance",.10,.10,0.,.02),
 ("advantage_mid_variance",.10,.16,0.,.04),
 ("advantage_high_variance",.10,.25,0.,.06),
 ("direct_sufficiency",0.,.16,0.,.04),
 ("margin_and_collision_stress",.05,.16,.015,.04)
)
def simulate(n,scenario,index,reps=REPS,inner=INNER):
    name,mu,su,mc,sc=scenario
    if not 1<=reps<=256 or not 1<=inner<=10000:raise ValueError("planning budget")
    rng=random.Random(PLANNING_SEED+1009*index+17*n);rho=.3;counts=strata_counts(n)
    tally={k:0 for k in ("utility_A","collision_A","joint_A","utility_B","collision_B","joint_B")}
    half_u=[];half_c=[]
    for trial in range(reps):
        groups={}
        for z,count in zip(STRATA,counts):
            rows=[]
            for _ in range(count):
                x=rng.uniform(-sqrt(3),sqrt(3));y=rng.uniform(-sqrt(3),sqrt(3))
                rows.append((mu+su*x,mc+sc*(rho*x+sqrt(1-rho*rho)*y)))
            groups[z]=rows
        intervals=bootstrap(groups,inner,rng.randrange(2**32))
        rules=conditional_rules(intervals)
        for k in tally:tally[k]+=int(rules[k])
        half_u.append((intervals["utility"][1]-intervals["utility"][0])/2)
        half_c.append((intervals["collision"][1]-intervals["collision"][0])/2)
    return {"scenario":name,"families":n,"strata_counts":counts,"assumed":{"utility_mean":mu,"utility_sd":su,"collision_mean":mc,"collision_sd":sc,"correlation":rho},"replicates":reps,"bootstrap_resamples":inner,"mean_halfwidth":{"utility":sum(half_u)/reps,"collision":sum(half_c)/reps},"conditional_rule_fractions":{k:{"count":v,"fraction":v/reps,"wilson_mc_95":wilson(v,reps)} for k,v in tally.items()},"assumes_valid_complete_evidence_and_other_required_guards":True,"not_empirical_power":True}
def report():
    probability=[]
    for n in (6,12,18,24,30,42):
        counts=strata_counts(n)
        probability.append({"families":n,"strata_counts":counts,"p20":informative_probability(counts,(.2,)*3),"p33":informative_probability(counts,(1/3,)*3),"p50":informative_probability(counts,(.5,)*3),"heterogeneous":informative_probability(counts,(.1,.3,.5))})
    approx=[{"families":n,"utility_sd":sd,"halfwidth":halfwidth(n,sd),"n80_utility_true_gap_0_05":indicative_n(sd,.05)} for n in (40,80,120) for sd in (.10,.16,.25)]
    return {"kind":"abstract_planning_only","informative_probability":probability,"normal_approximation":approx,"collision_n80_gap_0_01":[{"sd":sd,"n":indicative_n(sd,.01)} for sd in (.02,.04,.06)],"simulations":[simulate(n,scenario,i) for i,scenario in enumerate(SCENARIOS) for n in (40,80,120)],"guard_examples":{"coverage_failure":conditional_rules({"utility":(.06,.12),"collision":(-.005,.005)},coverage=False),"resource_failure":conditional_rules({"utility":(.06,.12),"collision":(-.005,.005)},a_resource=False),"invalid_evidence":conditional_rules({"utility":(.06,.12),"collision":(-.005,.005)},valid=False)},"freeze_ready":False}
