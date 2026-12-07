"""One-view isolated worker; reuse EI-001 kernel policy."""
import os,sys,time,json,resource
sys.path[:]=[os.path.dirname(os.path.abspath(__file__))]+sys.path
import sandbox_entry as policy
def main():
    stage=os.path.dirname(os.path.abspath(__file__));sys.path[:]=[stage]
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    policy.limits();abi=policy.restrict(stage)
    import model as b
    import risk
    print("READY",flush=True)
    raw=sys.stdin.buffer.read(2*1024**2+1)
    if len(raw)>2*1024**2:raise ValueError("input cap")
    if sys.argv[1]=="hang":
        while True:pass
    if sys.argv[1]!="infer":raise ValueError("mode")
    x=json.loads(raw)
    if set(x)!={"artifact","view","calibration"}:raise ValueError("payload")
    out=risk.predict(x["artifact"],x["view"],x["calibration"])
    result={"abi":abi,"prediction":out,"cpu_ns":time.process_time_ns(),"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
    sys.stdout.buffer.write(b.dump(result));sys.stdout.flush()
if __name__=="__main__":main()
