"""Trusted CPU-bounded fit, receives development training only."""
import json
import os
import resource
import sys
import time
import hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"comparators"))
import model
import pilot_model as p
def main():
    start=time.monotonic_ns()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(60,60))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    x=json.load(sys.stdin)
    a,fold=p.fit(x["arm"],x["variant"],x["groups"],0)
    raw=model.dump(a)
    out={"artifact":a,"fold":fold,"cpu_ns":time.process_time_ns(),"wall_ns":time.monotonic_ns()-start,"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"artifact_bytes":len(raw),"artifact_sha256":hashlib.sha256(raw).hexdigest(),"stats":p.stats(a)}
    print(model.dump(out).decode())
if __name__=="__main__":main()
