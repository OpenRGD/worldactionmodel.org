"""Exact local BTR adapter: immutable feature reuse, no learned-state cache."""
from collections import OrderedDict
from contextlib import contextmanager
import mmap,os,random,sys,threading,time
import btr_training as t
import model as b
import pilot_model as p
import risk

MAX_ENTRIES=1024
MAX_BYTES=8*1024**2
def estimate(v):
    # Conservative logical estimate; shared immutable values may count twice.
    return sys.getsizeof(v)+ (sum(estimate(x) for x in v) if isinstance(v,tuple) else 0)
class Cache:
    def __init__(self,entries=MAX_ENTRIES,byte_cap=MAX_BYTES):
        if type(entries) is not int or not 0<=entries<=MAX_ENTRIES or type(byte_cap) is not int or not 0<=byte_cap<=MAX_BYTES:raise ValueError("cache cap")
        self.entries=entries;self.byte_cap=byte_cap;self.data=OrderedDict()
        self.bytes=0;self.peak=0;self.peak_entries=0;self.peak_container=0;self.hits=0;self.misses=0;self.evictions=0;self.norms=0
    def get(self,key,make):
        if key in self.data:
            self.hits+=1;self.data.move_to_end(key);return self.data[key][0]
        self.misses+=1
        x=tuple(make());den=1e-6+b.dot(x,x);self.norms+=1;value=(x,den)
        # Includes estimated entry bookkeeping; report actual container size separately.
        n=estimate(key)+estimate(value)+128
        if not self.entries or n>self.byte_cap:return value
        while self.data and (len(self.data)>=self.entries or self.bytes+n>self.byte_cap):
            _,(_,size)=self.data.popitem(last=False);self.bytes-=size;self.evictions+=1
        self.data[key]=(value,n);self.bytes+=n
        self.peak=max(self.peak,self.bytes);self.peak_entries=max(self.peak_entries,len(self.data));self.peak_container=max(self.peak_container,sys.getsizeof(self.data))
        return value
    def metrics(self):
        return {"hits":self.hits,"misses":self.misses,"evictions":self.evictions,"norm_evaluations":self.norms,"logical_bytes_peak":self.peak,"entries_peak":self.peak_entries,"container_bytes_peak":self.peak_container,"entries_cap":self.entries,"logical_byte_cap":self.byte_cap}
class Store(t.Store):
    def __init__(self,entries=MAX_ENTRIES,byte_cap=MAX_BYTES):
        super().__init__();self.mapping=None;self.cache=Cache(entries,byte_cap);self.updates={k:0 for k in ("transition","direct","risk")};self.cpu_ns={k:0 for k in self.updates}
    def add(self,g):
        if self.mapping is not None:raise ValueError("sealed spool")
        return super().add(g)
    def finish(self):
        super().finish()
        if self.mapping is None:self.mapping=mmap.mmap(self.file.fileno(),self.bytes,access=mmap.ACCESS_READ)
    def get(self,i):
        if self.mapping is None:raise ValueError("spool not sealed")
        if type(i) is not int or not 0<=i<self.rows:raise IndexError(i)
        v=t.RECORD.unpack_from(self.mapping,i*t.RECORD.size)
        return self.hs[v[0]],tuple(v[1:4]),tuple(tuple(v[4+3*k:7+3*k]) for k in range(3)),tuple(v[13:15])
    def __exit__(self,*args):
        try:
            if self.mapping is not None:self.mapping.close();self.mapping=None
        finally:super().__exit__(*args)
    def metrics(self):
        return {**super().metrics(),"mapped_bytes":self.bytes,"cache":self.cache.metrics(),"updates":self.updates.copy(),"update_kernel_cpu_ns":self.cpu_ns.copy(),"active_feature_rows_per_update":1}
def cached_feature(store,rows,i,kind):
    if kind=="transition":
        j,k=divmod(i,3);h,s,tr,y=rows[j]
        prefix=s[:k+1];previous=None if k==0 else tr[k-1]
        key=(kind,id(h),prefix,k,previous)
        x,den=store.cache.get(key,lambda:p.trans(h,prefix,k,previous,"compact"))
        return x,tr[k],den
    h,s,tr,y=rows[i];key=(kind,id(h),s)
    if kind=="direct":
        x,den=store.cache.get(key,lambda:p.direct(h,s,"compact"));return x,y,den
    if kind=="risk":
        x,den=store.cache.get(key,lambda:risk.features(h,s,"compact"));return x,(y[1],),den
    raise ValueError("feature kind")
def train(store,rows,kind,seed):
    start=time.process_time_ns()
    n=len(rows)*(3 if kind=="transition" else 1);order=store.order(n)
    x,y,_=cached_feature(store,rows,0,kind);dim=len(x);heads=len(y)
    store.feature_dim=max(store.feature_dim,dim)
    w=[[0.]*dim for _ in range(heads)];rng=random.Random(seed)
    logistic=kind=="risk";epochs=8 if logistic else 4
    for epoch in range(epochs):
        rng.shuffle(order)
        rate=.7/(1+epoch/4) if logistic else .35/(1.+epoch)
        for i in order:
            x,y,den=cached_feature(store,rows,i,kind)
            alpha=rate/den
            for weights,target in zip(w,y):
                step=alpha*(target-(risk.sigmoid(b.dot(weights,x)) if logistic else b.dot(weights,x)))
                # Same expression and traversal as BTR. No reassociation or reduced precision.
                for j,val in enumerate(x):weights[j]=.99999*weights[j]+step*val
    store.updates[kind]+=n*epochs;store.cpu_ns[kind]+=time.process_time_ns()-start
    return w[0] if logistic else w
@contextmanager
def exact_adapter():
    if threading.active_count()!=1:raise RuntimeError("single-threaded fit adapter only")
    original=t.train
    if original is train:raise RuntimeError("nested adapter")
    t.train=train
    try:yield
    finally:t.train=original
def fit(store,arm,seed):
    with exact_adapter():return t.fit(store,arm,seed)
