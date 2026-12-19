"""Abstract full-count table/index allocation; not valid training data."""
from array import array
import os,random,resource,sys,time
import dfp_fixture
import btr_training as btr
import dfp_compute as opt
import dnk_run as prior
import dataset as d
def main():
    prior.cap();start=time.monotonic_ns();cpu=time.process_time_ns()
    sizes=opt.table_bytes(btr.MAX_SNAPSHOTS)
    tables={k:array("d",[0.])*(n//8) for k,n in sizes.items()}
    if sum(sizes.values())>opt.TABLE_CAP or any(x.itemsize!=8 for x in tables.values()):raise AssertionError("table cap")
    for x in tables.values():
        for i in range(0,len(x),512):x[i]=1. # abstract page touch
    idx=array("I",range(btr.MAX_INDEX));random.Random(17).shuffle(idx)
    if idx.itemsize!=4 or len(idx)!=btr.MAX_INDEX or sum(idx)!=(btr.MAX_INDEX-1)*btr.MAX_INDEX//2:raise AssertionError("index probe")
    print("DFP_SCALE "+d.dump({"abstract_only":True,"valid_scientific_rows":0,"table_bytes":sizes,"table_total_bytes":sum(sizes.values()),"table_allocated_bytes":sum(sys.getsizeof(x) for x in tables.values()),"index_entries":len(idx),"index_bytes":len(idx)*4,"index_allocated_bytes":sys.getsizeof(idx),"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"cpu_ns":time.process_time_ns()-cpu,"wall_ns":time.monotonic_ns()-start,"full_fit":False}).decode(),flush=True)
if __name__=="__main__":main()
