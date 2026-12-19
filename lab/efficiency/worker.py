"""Bounded staged one-view worker using unchanged EI-001 policy."""
import os,sys,time,json,resource
sys.path[:]=[os.path.dirname(os.path.abspath(__file__))]+sys.path
import sandbox_entry as policy
def main():
    stage=os.path.dirname(os.path.abspath(__file__));sys.path[:]=[stage]
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    policy.limits();abi=policy.restrict(stage)
    import model as b
    import compute as c
    print("READY",flush=True)
    raw=sys.stdin.buffer.read(2*1024**2+1)
    if len(raw)>2*1024**2:raise ValueError("input cap")
    if sys.argv[1]=="hang":
        while True:pass
    if sys.argv[1]!="infer":raise ValueError("mode")
    x=json.loads(raw)
    if set(x)!={"artifact","view","calibration","mode"}:raise ValueError("payload")
    out,stats=c.predict(x["artifact"],x["view"],x["calibration"],x["mode"])
    start=time.monotonic_ns();encoded=b.dump(out);stats["serialization_ns"]=time.monotonic_ns()-start
    stats["prediction_bytes"]=len(encoded);stats["cpu_ns"]=time.process_time_ns();stats["rss_bytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    stats["abi"]=abi
    # Canonical sorted envelope without serializing the prediction a second time.
    sys.stdout.buffer.write(b'{"metrics":'+b.dump(stats)+b',"prediction":'+encoded+b'}');sys.stdout.flush()
if __name__=="__main__":main()
