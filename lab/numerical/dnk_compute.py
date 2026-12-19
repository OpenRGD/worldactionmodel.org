"""Exact native arithmetic adapter. Reuse TRQ features, BTR fit and OOF."""
from contextlib import contextmanager
import random,threading,time
import btr_training as btr
import trq_compute as trq
import model as b
import risk
import dnk_native as native

KINDS=("transition","direct","risk")
class Store(trq.Store):
    def __init__(self,kernel,entries=trq.MAX_ENTRIES):
        super().__init__(entries=entries);self.kernel=kernel
        self.native_ns={k:0 for k in KINDS};self.pack_ns={k:0 for k in KINDS};self.batches={k:0 for k in KINDS};self.packed_peak=0
    def metrics(self):
        return {**super().metrics(),"native_call_cpu_ns":self.native_ns.copy(),"feature_pack_cpu_ns":self.pack_ns.copy(),"native_batches":self.batches.copy(),"packed_bytes_peak":self.packed_peak,"native_batch_capacity":native.MAX_BATCH}
def train(store,rows,kind,seed):
    start=time.process_time_ns()
    n=len(rows)*(3 if kind=="transition" else 1);order=store.order(n)
    x,y,_=trq.cached_feature(store,rows,0,kind)
    dim=len(x);heads=len(y);store.feature_dim=max(store.feature_dim,dim)
    logistic=kind=="risk";epochs=8 if logistic else 4
    batch=native.Batch(store.kernel,dim,heads,logistic)
    store.packed_peak=max(store.packed_peak,batch.bytes)
    rng=random.Random(seed)
    for epoch in range(epochs):
        rng.shuffle(order)
        rate=.7/(1+epoch/4) if logistic else .35/(1.+epoch)
        begin=time.process_time_ns()
        for i in order:
            x,y,den=trq.cached_feature(store,rows,i,kind)
            batch.append(x,y,den)
            if batch.n==batch.capacity:
                call=time.process_time_ns();store.pack_ns[kind]+=call-begin
                batch.flush(rate);begin=time.process_time_ns();store.native_ns[kind]+=begin-call
        call=time.process_time_ns();store.pack_ns[kind]+=call-begin
        if batch.n:
            batch.flush(rate);store.native_ns[kind]+=time.process_time_ns()-call
    if batch.updates!=n*epochs:raise AssertionError("native update coverage")
    store.updates[kind]+=batch.updates;store.batches[kind]+=batch.calls
    result=batch.result();store.cpu_ns[kind]+=time.process_time_ns()-start
    return result
@contextmanager
def adapter():
    if threading.active_count()!=1:raise RuntimeError("single-threaded adapter")
    original=btr.train
    if original is train:raise RuntimeError("nested adapter")
    btr.train=train
    try:yield
    finally:btr.train=original
def fit(store,arm,seed):
    with adapter():return btr.fit(store,arm,seed)
def profile_python(store,rows,kind,seed):
    """Instrument unchanged mathematical loop; stage timings include timer overhead."""
    start=time.process_time_ns();n=len(rows)*(3 if kind=="transition" else 1);order=store.order(n)
    x,y,_=trq.cached_feature(store,rows,0,kind)
    w=[[0.]*len(x) for _ in y];rng=random.Random(seed)
    logistic=kind=="risk";epochs=8 if logistic else 4
    phases={"shuffle_ns":0,"access_feature_norm_ns":0,"dot_sigmoid_step_ns":0,"coefficient_update_ns":0}
    for epoch in range(epochs):
        s=time.process_time_ns();rng.shuffle(order);phases["shuffle_ns"]+=time.process_time_ns()-s
        rate=.7/(1+epoch/4) if logistic else .35/(1.+epoch)
        for i in order:
            s=time.process_time_ns()
            x,y,den=trq.cached_feature(store,rows,i,kind);alpha=rate/den
            phases["access_feature_norm_ns"]+=time.process_time_ns()-s
            for weights,target in zip(w,y):
                s=time.process_time_ns()
                step=alpha*(target-(risk.sigmoid(b.dot(weights,x)) if logistic else b.dot(weights,x)))
                phases["dot_sigmoid_step_ns"]+=time.process_time_ns()-s
                s=time.process_time_ns()
                for j,val in enumerate(x):weights[j]=.99999*weights[j]+step*val
                phases["coefficient_update_ns"]+=time.process_time_ns()-s
    elapsed=time.process_time_ns()-start
    phases["other_instrumentation_ns"]=max(0,elapsed-sum(phases.values()))
    return (w[0] if logistic else w),{"cpu_ns":elapsed,"updates":n*epochs,"stages":phases,"instrumented":True}
