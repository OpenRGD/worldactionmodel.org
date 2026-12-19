"""W-001 public-fixture reference forward world; no runtime or model API."""
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json

A = (-1, 0, 1)
SEQUENCES = tuple(product(A, repeat=3))
FIELDS = ("x", "v", "relative_goal", "relative_left", "relative_right")

@dataclass(frozen=True)
class Config:
    gain: int
    delay: int
    goal: int
    left: int
    right: int
    process: int = 0
    sensor: int = 0
    missing: int = 0

@dataclass(frozen=True)
class State:
    x: int
    v: int
    queue: tuple
    collision: bool = False

def integer(x):
    return type(x) is int

def commands(seq, length):
    if type(seq) is not tuple or len(seq) != length or any(not integer(a) or a not in A for a in seq):
        raise ValueError("invalid symbolic command sequence")

def validate(c, s):
    if not all(integer(x) for x in (c.gain,c.delay,c.goal,c.left,c.right,c.process,c.sensor,c.missing,s.x,s.v)):
        raise ValueError("integer lattice required")
    if c.gain not in (1,2) or c.delay not in (0,1,2) or c.left >= c.right or min(c.process,c.sensor)<0 or not 0<=c.missing<=100:
        raise ValueError("invalid configuration")
    commands(s.queue,c.delay)
    if type(s.collision) is not bool or abs(s.v)>240:
        raise ValueError("invalid state")
    if s.collision:
        if s.v != 0 or s.x not in (c.left,c.right):
            raise ValueError("invalid absorbed state")
    elif c.left<=s.x<=c.right:
        raise ValueError("initial contact requires absorbed state")

def step(c,s,a,w):
    validate(c,s)
    commands((a,),1)
    if not integer(w) or abs(w)>c.process:
        raise ValueError("invalid disturbance")
    if s.collision:
        return s
    if c.delay:
        effective, queue = s.queue[0], s.queue[1:]+(a,)
    else:
        effective, queue = a, ()
    v=max(-240,min(240,s.v+40*c.gain*effective+w))
    target=s.x+v
    if max(s.x,target)>=c.left and min(s.x,target)<=c.right:
        return State(c.left if s.x<c.left else c.right,0,queue,True)
    return State(target,v,queue,False)

def rollout(c,s,seq,noise):
    validate(c,s)
    commands(seq,3)
    if type(noise) is not tuple or len(noise)!=3:
        raise ValueError("three disturbances required")
    trace=[]
    for a,w in zip(seq,noise):
        s=step(c,s,a,w)
        trace.append((s.x,s.v,s.collision))
    numerator=3000-3*min(1000,abs(s.x-c.goal))-100*sum(map(abs,seq))-3000*int(s.collision)
    return tuple(trace),numerator,int(s.collision)

def uniform(seed,namespace,draw,tick,channel,lo,hi):
    if not all(type(v) is str and v.isascii() and v for v in (seed,namespace,channel)):
        raise ValueError("ASCII fixture identifiers required")
    if not all(integer(v) for v in (draw,tick,lo,hi)) or min(draw,tick)<0 or not 1<=hi-lo+1<=2**64:
        raise ValueError("invalid uniform range")
    span=hi-lo+1
    limit=(2**64//span)*span
    retry=0
    while True:
        key=json.dumps(["W001-v1",seed,namespace,draw,tick,channel,retry],separators=(",",":"),ensure_ascii=True).encode("ascii")
        n=int.from_bytes(sha256(key).digest()[:8],"big")
        if n<limit:
            return lo+n%span
        retry+=1

def disturbances(c,seed,draw,namespace="future-process"):
    return tuple(uniform(seed,namespace,draw,t,"w",-c.process,c.process) for t in range(3))

def observe(c,s,seed,tick):
    validate(c,s)
    values=(s.x,s.v,c.goal-s.x,c.left-s.x,c.right-s.x)
    frame={}
    for name,value in zip(FIELDS,values):
        present=uniform(seed,"observation",0,tick,name+":mask",0,99)>=c.missing
        noise=uniform(seed,"observation",0,tick,name+":noise",-c.sensor,c.sensor)
        frame[name]={"value":value+noise if present else None,"present":present}
    return frame

def fixture_snapshot(c,initial,history,seed):
    """Public synthetic fixture only; no split assignment or sealed dataset generation."""
    commands(history,3)
    validate(c,initial)
    if initial.collision or initial.queue!=(0,)*c.delay:
        raise ValueError("fresh uncollided episode required")
    state=initial
    frames=[observe(c,state,seed,0)]
    for i,(a,w) in enumerate(zip(history,disturbances(c,seed,0,"history-process"))):
        state=step(c,state,a,w)
        if state.collision:
            raise ValueError("pre-cutoff collision")
        frames.append(observe(c,state,seed,i+1))
    return {"frames":frames,"commands":list(history),"goal":c.goal},state

def branches(c,s,seed,draws,order=SEQUENCES):
    """Public fixture labels only; order is not a random stream input."""
    if not integer(draws) or draws<=0 or len(order)!=27 or set(order)!=set(SEQUENCES):
        raise ValueError("complete sequence set and positive draws required")
    return {(seq,d):rollout(c,s,seq,disturbances(c,seed,d)) for seq in order for d in range(draws)}
