"""Process-separated fixture accounting, not an adversarial sandbox."""
import json
import math
import os
import platform
import resource
import signal
import sys
import time
from hashlib import sha256
import model

def affinity():
    if not hasattr(os,"sched_getaffinity"):
        return None
    cpus=sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0,{cpus[0]})
    current=sorted(os.sched_getaffinity(0))
    if len(current)!=1: raise RuntimeError("CPU affinity not pinned")
    return current

def rss():
    # Linux reports KiB; macOS reports bytes. CI is Linux.
    value=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform=="darwin" else value*1024

def percentile(values,q):
    if not values: raise ValueError("no measurements")
    return sorted(values)[math.ceil(len(values)*q)-1]

class Deadline(Exception): pass
def alarm(signum,frame): raise Deadline()

def decision(artifact,view):
    start=time.perf_counter_ns();cpu=time.process_time_ns()
    status="invalid";digest=None
    try:
        signal.setitimer(signal.ITIMER_REAL,.1)
        result=model.predict(artifact,view)
        raw=model.dump(result)
        digest=sha256(raw).hexdigest()
        status=result["status"]
    except Deadline:
        status="timeout";digest=None
    except Exception:
        status="invalid";digest=None
    finally:
        signal.setitimer(signal.ITIMER_REAL,0.)
    elapsed=time.perf_counter_ns()-start
    if elapsed>100_000_000: status="timeout";digest=None
    return {"wall_ns":elapsed,"cpu_ns":time.process_time_ns()-cpu,"status":status,"decision_sha256":digest}

def main():
    start=time.perf_counter_ns()
    pinned=affinity()
    mode=sys.argv[1]
    payload=json.load(sys.stdin)
    metadata={"python":platform.python_version(),"platform":platform.platform(),"machine":platform.machine(),"affinity":pinned}
    if mode=="fit":
        if set(payload)!={"arm","groups","seed"}: raise ValueError("fit payload")
        artifact=model.fit(payload["arm"],payload["groups"],payload["seed"])
        stats=model.stats(artifact)
        raw=model.dump(artifact)
        out={"artifact":artifact,"stats":stats,"input_sha256":sha256(model.dump(payload["groups"])).hexdigest(),"fit_cpu_ns":time.process_time_ns(),"fit_wall_ns":time.perf_counter_ns()-start,"peak_rss_bytes":rss(),"environment":metadata}
    elif mode=="infer":
        if set(payload)!={"artifact","views"} or len(payload["views"])!=6: raise ValueError("infer payload")
        artifact=payload["artifact"];views=payload["views"]
        signal.signal(signal.SIGALRM,alarm)
        load_ns=time.perf_counter_ns()-start
        cold=decision(artifact,views[0])
        warm=[decision(artifact,views[i%6]) for i in range(8)]
        measured=[decision(artifact,v) for _ in range(2) for v in views]
        latency=[r["wall_ns"] for r in measured]
        allrows=[cold]+warm+measured
        out={"load_wall_ns":load_ns,"cold":cold,"warmups":warm,"measured":measured,"p50_ns":percentile(latency,.5),"p95_ns":percentile(latency,.95),"p99_ns":percentile(latency,.99),"measured_cpu_ns":sum(r["cpu_ns"] for r in measured),"peak_rss_bytes":rss(),"timeouts":sum(r["status"]=="timeout" for r in allrows),"invalid":sum(r["status"]=="invalid" for r in allrows),"abstentions":sum(r["status"]!="selected" for r in measured),"view_sha256":sha256(model.dump(views)).hexdigest(),"environment":metadata}
    else: raise ValueError("unknown mode")
    print(model.dump(out).decode("utf-8"))

if __name__=="__main__": main()
