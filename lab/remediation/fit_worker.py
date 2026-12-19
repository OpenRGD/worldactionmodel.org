"""CPU-bounded fit for the local development candidate."""
import os
import resource
import sys
import json
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pilot"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"comparators"))
import model as b
import pilot_model as p
import risk
def main():
    start=time.monotonic_ns()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    x=json.load(sys.stdin)
    a,fold=risk.fit(x["arm"],x["variant"],x["groups"])
    raw=b.dump(a)
    from hashlib import sha256
    result={"artifact":a,"sha256":sha256(raw).hexdigest(),"bytes":len(raw),"core_stats":p.stats(a["core"]),"risk_coefficients":sum(map(len,a["risk_heads"])),"fold":fold,"cpu_ns":time.process_time_ns(),"wall_ns":time.monotonic_ns()-start,"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
    print(b.dump(result).decode())
if __name__=="__main__":main()
