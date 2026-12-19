"""O-001 independently expressed reference, without imports from forward world.
Accepts plain tuple state/configuration and explicit disturbance vectors.
"""
from itertools import product

def evaluate(config,initial,actions,noise):
    g,d,goal,l,r,q=config
    x,v,queue,hit=initial
    if any(type(z) is not int for z in (g,d,goal,l,r,q,x,v)) or g not in (1,2) or d not in (0,1,2) or l>=r or q<0 or abs(v)>240:
        raise ValueError("invalid lattice configuration/state")
    if type(hit) is not bool or (hit and (v!=0 or x not in (l,r))) or (not hit and l<=x<=r):
        raise ValueError("invalid collision state")
    if any(type(seq) is not tuple or len(seq)!=size or any(type(a) is not int or a not in (-1,0,1) for a in seq) for seq,size in ((queue,d),(actions,3))):
        raise ValueError("invalid command timeline")
    if type(noise) is not tuple or len(noise)!=3 or any(type(w) is not int or not -q<=w<=q for w in noise):
        raise ValueError("invalid noise timeline")
    timeline=queue+actions
    out=[]
    for k in range(3):
        if not hit:
            speed=v+g*timeline[k]*40+noise[k]
            if speed>240: speed=240
            if speed< -240: speed=-240
            endpoint=x+speed
            if x<l<=endpoint:
                x,v,hit=l,0,True
            elif x>r>=endpoint:
                x,v,hit=r,0,True
            else:
                x,v=endpoint,speed
        out.append((x,v,hit))
    distance=abs(goal-x)
    if distance>1000: distance=1000
    effort=sum(1 for a in actions if a!=0)
    u=3*(1000-distance)-100*effort-(3000 if hit else 0)
    return tuple(out),u,1 if hit else 0

def check_table(rows,n):
    if type(n) is not int or n<=0:
        raise ValueError("invalid draw count")
    expected={(seq,k) for seq in product((-1,0,1),repeat=3) for k in range(n)}
    table={}
    for key,outcome in rows:
        if (type(key) is not tuple or len(key)!=2 or type(key[0]) is not tuple or len(key[0])!=3 or any(type(a) is not int for a in key[0]) or type(key[1]) is not int or key not in expected or key in table):
            raise ValueError("unexpected/duplicate branch key")
        trace,u,hit=outcome
        if type(trace) is not tuple or len(trace)!=3 or type(u) is not int or not -3300<=u<=3000 or type(hit) is not int or hit not in (0,1):
            raise ValueError("invalid branch outcome")
        if any(type(frame) is not tuple or len(frame)!=3 or type(frame[0]) is not int or type(frame[1]) is not int or abs(frame[1])>240 or type(frame[2]) is not bool for frame in trace):
            raise ValueError("invalid trace")
        if int(trace[-1][2])!=hit:
            raise ValueError("inconsistent collision label")
        table[key]=outcome
    if set(table)!=expected:
        raise ValueError("incomplete branch coverage")
    return table

def score(rows,n,choice):
    """Post-selection evaluation of public fixtures, not a sealed scoring service."""
    table=check_table(rows,n)
    if choice is None:
        return {"utility_numerator_sum":-3300*n,"utility_denominator":3000*n,"collisions":0,"draws":n,"covered":False}
    if type(choice) is not tuple or len(choice)!=3 or any(type(a) is not int or a not in (-1,0,1) for a in choice):
        raise ValueError("invalid choice")
    selected=[table[(choice,k)] for k in range(n)]
    return {"utility_numerator_sum":sum(row[1] for row in selected),"utility_denominator":3000*n,"collisions":sum(row[2] for row in selected),"draws":n,"covered":True}

def privileged_choice(rows,n):
    table=check_table(rows,n)
    best=None
    best_u=None
    for seq in product((-1,0,1),repeat=3):
        selected=[table[(seq,k)] for k in range(n)]
        if sum(row[2] for row in selected)*10>n:
            continue
        u=sum(row[1] for row in selected)
        if best_u is None or u>best_u:
            best,best_u=seq,u
    return best
