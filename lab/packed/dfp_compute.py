"""Exact physical permutation and observation tables; reuse BTR fit/OOF."""
from array import array
from contextlib import contextmanager
import ctypes as ct
import random,struct,sys,threading,time
import btr_training as btr
import trq_compute as trq
import trq_run as prior
import model as b
import pilot_model as p
import risk
import dfp_native as native

KINDS=("transition","direct","risk")
TABLE_CAP=128*1024**2
def table_bytes(snapshots):
    if type(snapshots) is not int or not 1<=snapshots<=btr.MAX_SNAPSHOTS:raise ValueError("snapshot cap")
    return {"direct":snapshots*27*100*8,"risk":snapshots*27*119*8}
class Store(trq.Store):
    def __init__(self,kernel):
        super().__init__(entries=0);self.kernel=kernel;self.tables={};self.table_cpu_ns={k:0 for k in ("direct","risk")};self.table_bytes_peak=0
        self.index_build_ns={k:0 for k in KINDS};self.shuffle_ns={k:0 for k in KINDS};self.gather_ns={k:0 for k in KINDS};self.arithmetic_ns={k:0 for k in KINDS};self.batches={k:0 for k in KINDS}
    def table(self,kind):
        if self.mapping is None:raise ValueError("sealed spool required")
        if kind not in KINDS:raise ValueError("kind")
        key="risk" if kind=="risk" else "direct"
        if key in self.tables:return self.tables[key]
        start=time.process_time_ns();size=table_bytes(len(self.hs))[key]
        if sum(len(x)*8 for x in self.tables.values())+size>TABLE_CAP:raise ValueError("packed table cap")
        result=array("d",[0.])*(size//8)
        if result.itemsize!=8:raise ValueError("binary64 table")
        pack=struct.Struct("="+str(119 if key=="risk" else 100)+"d")
        offset=0
        for h in self.hs:
            for seq in b.SEQS:
                x=risk.features(h,seq,"compact") if key=="risk" else p.direct(h,seq,"compact")
                pack.pack_into(result,offset,1e-6+b.dot(x,x),*x);offset+=pack.size
        if offset!=size:raise AssertionError("table coverage")
        self.tables[key]=result;self.table_cpu_ns[key]+=time.process_time_ns()-start
        self.table_bytes_peak=max(self.table_bytes_peak,sum(len(x)*8 for x in self.tables.values()))
        return result
    def metrics(self):
        return {**super().metrics(),"table_bytes_peak":self.table_bytes_peak,"table_allocated_bytes":sum(sys.getsizeof(x) for x in self.tables.values()),"table_cpu_ns":self.table_cpu_ns.copy(),"physical_index_build_cpu_ns":self.index_build_ns.copy(),"shuffle_cpu_ns":self.shuffle_ns.copy(),"gather_cpu_ns":self.gather_ns.copy(),"native_update_cpu_ns":self.arithmetic_ns.copy(),"native_batches":self.batches.copy(),"native_scratch_bytes":128*122*8,"table_cap_bytes":TABLE_CAP}
def physical_order(store,rows,kind):
    if kind not in KINDS:raise ValueError("kind")
    factor=1
    if isinstance(rows,prior.Repeated):
        factor=rows.factor;rows=rows.rows
    if type(rows) is not btr.Rows or rows.store is not store or type(factor) is not int or factor<1:raise ValueError("rows binding")
    stride=3 if kind=="transition" else 1
    n=len(rows)*factor*stride
    if not 1<=n<=btr.MAX_INDEX:raise ValueError("physical index cap")
    # Preallocate exactly one uint32 vector; repeat spans directly, no second mapping.
    order=array("I",[0])*n
    if order.itemsize!=4:raise ValueError("index width")
    pos=0
    for _ in range(factor):
        for start,count in rows.spans:
            if type(start) is not int or type(count) is not int or start<0 or count<1 or start+count>store.rows:raise ValueError("span bounds")
            for value in range(start*stride,(start+count)*stride):
                if pos>=n:raise ValueError("span coverage")
                order[pos]=value;pos+=1
    if pos!=n:raise ValueError("span coverage")
    store.index_bytes=max(store.index_bytes,len(order)*4);store.index_allocated=max(store.index_allocated,sys.getsizeof(order))
    return order
def train(store,rows,kind,seed):
    start=time.process_time_ns();store.table(kind)
    begin=time.process_time_ns();order=physical_order(store,rows,kind);store.index_build_ns[kind]+=time.process_time_ns()-begin
    mode=native.MODES[kind];dim=native.DIMS[mode];heads=native.HEADS[mode];logistic=mode==2
    store.feature_dim=max(store.feature_dim,dim)
    weights=(ct.c_double*(dim*heads))();rng=random.Random(seed);epochs=8 if logistic else 4
    for epoch in range(epochs):
        begin=time.process_time_ns();rng.shuffle(order);store.shuffle_ns[kind]+=time.process_time_ns()-begin
        rate=.7/(1+epoch/4) if logistic else .35/(1.+epoch)
        gather,arithmetic,batches=store.kernel.epoch(store,kind,order,weights,rate)
        store.gather_ns[kind]+=gather;store.arithmetic_ns[kind]+=arithmetic;store.batches[kind]+=batches
    result=[list(weights[h*dim:(h+1)*dim]) for h in range(heads)]
    store.updates[kind]+=len(order)*epochs;store.cpu_ns[kind]+=time.process_time_ns()-start
    return result[0] if logistic else result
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
