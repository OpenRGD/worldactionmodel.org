"""Single decision under the reviewed EI-001 boundary."""
import os
import sys
import time
import json
import resource
sys.path[:]=[os.path.dirname(os.path.abspath(__file__))]+sys.path
import sandbox_entry as policy
def main():
    stage=os.path.dirname(os.path.abspath(__file__))
    sys.path[:]=[stage]
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    policy.limits();abi=policy.restrict(stage)
    import pilot_model as p
    import model as b
    print("READY",flush=True)
    raw=sys.stdin.buffer.read(2*1024**2+1)
    if len(raw)>2*1024**2:raise ValueError("input cap")
    mode=sys.argv[1]
    if mode=="hang":
        while True:pass
    if mode=="oversize":
        sys.stdout.buffer.write(b"x"*(2*1024**2+1));sys.stdout.flush();return
    if mode!="infer":raise ValueError("mode")
    x=json.loads(raw)
    if set(x)!={"artifact","view","calibration"}:raise ValueError("payload")
    out=p.predict(x["artifact"],x["view"]);choice=p.calibrate(out,x["calibration"])
    result={"abi":abi,"raw":out,"choice":choice,"cpu_ns":time.process_time_ns(),"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
    sys.stdout.buffer.write(b.dump(result));sys.stdout.flush()
if __name__=="__main__":main()
