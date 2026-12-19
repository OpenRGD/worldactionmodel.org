"""Real-sized abstract addresses, not scientific rows or family allocation."""
from array import array
from collections import Counter
import ctypes as ct
import os,random,resource,struct,time,sys
import swr_fixture as fx
import dataset as d
import btr_training as btr
import dfp_compute as packed
import dfp_native as native
import compute as peu
import btr_resident as resident

SOURCE_SLOTS=24
SOURCE_ROWS=108
COPIES=8
SLOT_ROWS=SOURCE_ROWS*COPIES
SCALES=(24,240,2400)
def rss():
    return {"current_bytes":resident.rss(os.getpid()).get("VmRSS"),"lifetime_peak_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
def counts(slots):
    if type(slots) is not int or slots not in SCALES:raise ValueError("abstract slot count")
    rows=slots*SLOT_ROWS
    if rows>btr.MAX_ROWS or rows*btr.RECORD.size>btr.MAX_SPOOL or rows*3>btr.MAX_INDEX:raise ValueError("abstract count cap")
    return {"slots":slots,"rows":rows,"spool_bytes":rows*btr.RECORD.size,"table_bytes":packed.table_bytes(slots),"max_index_entries":rows*3}
def fill_source(s,groups):
    if len(groups)!=SOURCE_SLOTS:raise ValueError("source fixture")
    for g in groups:
        if g["draws"]!=4 or len(g["rows"])!=SOURCE_ROWS:raise ValueError("source snapshot")
        s.add(g)
    s.finish()
    if s.rows!=SOURCE_SLOTS*SOURCE_ROWS or len(s.hs)!=SOURCE_SLOTS:raise ValueError("source coverage")
    for i in range(s.rows):
        if struct.unpack_from("<I",s.mapping,i*btr.RECORD.size)[0]!=i//SOURCE_ROWS:raise ValueError("source physical order")
class LoadStore(packed.Store):
    """Private repeated address space. Not valid input to a trained-model fit."""
    def add(self,g):raise ValueError("no scientific ingestion in abstract store")
    def populate(self,source,slots):
        expected=counts(slots)
        if self.rows or self.hs or self.mapping is not None:raise ValueError("abstract store already populated")
        if source.rows!=SOURCE_SLOTS*SOURCE_ROWS or len(source.hs)!=SOURCE_SLOTS:raise ValueError("source binding")
        cpu=time.process_time_ns();wall=time.monotonic_ns()
        block_slots=2 if slots==24 else 20
        stride=btr.RECORD.size
        for slot in range(slots):
            origin=slot%SOURCE_SLOTS;start=origin*SOURCE_ROWS*stride
            data=bytearray(source.mapping[start:start+SOURCE_ROWS*stride])
            for i in range(SOURCE_ROWS):
                at=i*stride
                if struct.unpack_from("<I",data,at)[0]!=origin:raise ValueError("source record binding")
                struct.pack_into("<I",data,at,slot)
            self.file.write(data*COPIES)
            h=source.hs[origin];self.hs.append(h)
            # Load blocks are addresses only; copies overlap, no scientific family IDs.
            block=f"load-block-{slot//block_slots:03d}"
            self.spans.setdefault(block,[]).append((self.rows,SLOT_ROWS))
            self.counts.setdefault(block,Counter())[peu.context(h)]+=SLOT_ROWS
            self.rows+=SLOT_ROWS;self.bytes+=SLOT_ROWS*stride
        self.finish()
        if (self.rows,self.bytes,len(self.hs))!=(expected["rows"],expected["spool_bytes"],slots):raise AssertionError("abstract population")
        return {"copy_cpu_ns":time.process_time_ns()-cpu,"copy_wall_ns":time.monotonic_ns()-wall,"blocks":len(self.spans),**expected}
def collapse(i,kind,slots):
    stride=3 if kind=="transition" else 1
    if kind not in packed.KINDS or type(i) is not int or not 0<=i<slots*SLOT_ROWS*stride:raise ValueError("abstract physical index")
    row,step=divmod(i,stride);slot,offset=divmod(row,SLOT_ROWS)
    return ((slot%SOURCE_SLOTS)*SOURCE_ROWS+offset%SOURCE_ROWS)*stride+step
def verify_rows(source,wide,kind):
    stride=3 if kind=="transition" else 1;n=wide.rows*stride
    probes=sorted({0,n-1,n//2,n//3,*[min(n-1,s*SLOT_ROWS*stride+stride-1) for s in range(0,len(wide.hs),max(1,len(wide.hs)//31))]})
    for i in probes:
        x=wide.kernel.row(wide,kind,i);y=source.kernel.row(source,kind,collapse(i,kind,len(wide.hs)))
        fmt="="+str(len(x))+"d"
        if struct.pack(fmt,*x)!=struct.pack(fmt,*y):raise AssertionError("abstract row byte drift")
    return len(probes)
def pass_pair(source,wide,kind,seed=31):
    # All shuffled physical indices, one pass, no scientific model or fit.
    probes=verify_rows(source,wide,kind)
    source.table(kind);wide.table(kind)
    rows=wide.rows_for(sorted(wide.spans))
    cpu=time.process_time_ns();wall=time.monotonic_ns()
    order=packed.physical_order(wide,rows,kind)
    build_ns=time.process_time_ns()-cpu;cpu=time.process_time_ns()
    random.Random(seed).shuffle(order)
    shuffle_ns=time.process_time_ns()-cpu
    stride=3 if kind=="transition" else 1
    if len(order)!=wide.rows*stride:raise AssertionError("full pass count")
    # Full permutation is the same logical index schedule for both address spaces.
    order_hash=d.digest(memoryview(order).cast("B"))
    mode=native.MODES[kind];nweights=native.DIMS[mode]*native.HEADS[mode];rate=.7 if kind=="risk" else .35
    weights=(ct.c_double*nweights)();cpu=time.process_time_ns();w0=time.monotonic_ns()
    stages=wide.kernel.epoch(wide,kind,order,weights,rate)
    scattered={"cpu_ns":time.process_time_ns()-cpu,"wall_ns":time.monotonic_ns()-w0,"gather_ns":stages[0],"arithmetic_ns":stages[1],"batches":stages[2],**rss()}
    full_digest=d.digest(bytes(weights))
    # Reuse the same index array in place, no second full index allocation.
    cpu=time.process_time_ns()
    for j in range(len(order)):order[j]=collapse(order[j],kind,len(wide.hs))
    collapse_ns=time.process_time_ns()-cpu
    weights=(ct.c_double*nweights)();cpu=time.process_time_ns();w0=time.monotonic_ns()
    stages=source.kernel.epoch(source,kind,order,weights,rate)
    hot={"cpu_ns":time.process_time_ns()-cpu,"wall_ns":time.monotonic_ns()-w0,"gather_ns":stages[0],"arithmetic_ns":stages[1],"batches":stages[2],**rss()}
    if d.digest(bytes(weights))!=full_digest:raise AssertionError("scattered/collapsed exact weight parity")
    n=len(order)
    return {"kind":kind,"slots":len(wide.hs),"updates":n,"row_probes":probes,"all_physical_indices_shuffled":True,"paired_order":"scattered_then_collapsed","cache_eviction_controlled":False,"index_bytes":n*4,"index_allocated_bytes":sys.getsizeof(order),"index_build_cpu_ns":build_ns,"shuffle_cpu_ns":shuffle_ns,"collapse_cpu_ns":collapse_ns,"scattered":scattered,"collapsed":hot,"weight_sha256":full_digest,"permutation_sha256":order_hash,"exact":True,"scattered_updates_per_cpu_second":n*1e9/scattered["cpu_ns"],"collapsed_updates_per_cpu_second":n*1e9/hot["cpu_ns"],"pass_total_wall_ns":time.monotonic_ns()-wall,"no_scientific_fit":True}
def oof_probe(store):
    # Reuse entire original traversal. Zero-weight stubs must never become admitted artifacts.
    original=btr.train;calls=Counter();counts_by_kind=Counter()
    def no_train(s,rows,kind,seed):
        if s is not store or not isinstance(s,LoadStore) or kind not in ("transition","risk"):raise ValueError("OOF probe scope")
        calls[kind]+=1;counts_by_kind[kind]+=len(rows)
        return [[0.]*108 for _ in range(3)] if kind=="transition" else [0.]*118
    if original is no_train:raise RuntimeError("nested stub")
    cpu=time.process_time_ns();wall=time.monotonic_ns();btr.train=no_train
    try:
        dummy,receipt=btr.fit(store,"A-001",0)
        del dummy
    finally:btr.train=original
    elapsed=time.process_time_ns()-cpu
    expected=5*3*store.rows
    if receipt["oof_rows"]!=expected or dict(calls)!={"transition":20,"risk":5} or sum(receipt["fold_counts"])!=len(store.spans):raise AssertionError("OOF traversal coverage")
    return {"slots":len(store.hs),"rows":store.rows,"abstract_blocks":len(store.spans),"fold_counts":receipt["fold_counts"],"oof_row_step_visits":receipt["oof_rows"],"sampled_residual_evaluations":store.residual_evals,"stub_calls":dict(calls),"stub_input_branch_rows":dict(counts_by_kind),"optimizer_updates":0,"artifact_discarded":True,"cpu_ns":elapsed,"wall_ns":time.monotonic_ns()-wall,**rss()}
