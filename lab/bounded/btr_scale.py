"""Full-count abstract byte/index probe, NOT scientific training or data generation."""
import os,sys,time,tempfile,random,resource
from array import array
import btr_fixture # existing metadata modules only
import btr_training as t
def run():
    start=time.monotonic_ns();cpu=time.process_time_ns()
    target=t.MAX_ROWS*t.RECORD.size
    chunk=b"\0"*(t.RECORD.size*1024)
    with tempfile.TemporaryFile() as f:
        left=target
        while left:
            n=min(left,len(chunk));f.write(chunk[:n]);left-=n
        f.flush()
        if os.fstat(f.fileno()).st_size!=target:raise AssertionError("abstract spool size")
        for i in (0,t.MAX_ROWS//2,t.MAX_ROWS-1):
            if os.pread(f.fileno(),t.RECORD.size,i*t.RECORD.size)!=b"\0"*t.RECORD.size:raise AssertionError("abstract read")
        spool_ns=time.monotonic_ns()-start
        order=array("I",range(t.MAX_INDEX));random.Random(17).shuffle(order)
        if order.itemsize!=4 or len(order)!=t.MAX_INDEX or min(order)!=0 or max(order)!=t.MAX_INDEX-1 or sum(order)!=(t.MAX_INDEX-1)*t.MAX_INDEX//2:raise AssertionError("index sanity")
        result={"abstract_only":True,"record_bytes":t.RECORD.size,"spool_bytes":target,"chunk_bytes":len(chunk),"index_entries":len(order),"index_bytes":len(order)*order.itemsize,"index_allocated":sys.getsizeof(order),"spool_wall_ns":spool_ns,"wall_ns":time.monotonic_ns()-start,"cpu_ns":time.process_time_ns()-cpu,"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"scientific_rows_generated":0,"full_fit":False}
    return result
if __name__=="__main__":
    import dataset as d
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_FSIZE,(256*1024**2,256*1024**2))
    print("BTR_SCALE "+d.dump(run()).decode(),flush=True)
