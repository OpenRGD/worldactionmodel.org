import os,sys,time,json,resource
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for folder in ("pilot","remediation","comparators"):
    sys.path.insert(0,str(root/folder))
import fit
import model as b
import pilot_model as p
from hashlib import sha256
def main():
    start=time.monotonic_ns()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    x=json.load(sys.stdin)
    a,fold=fit.fit(x["arm"],x["groups"],x["seed"])
    raw=b.dump(a)
    out={"artifact":a,"sha256":sha256(raw).hexdigest(),"bytes":len(raw),"core_stats":p.stats(a["core"]),"risk_coefficients":sum(map(len,a["risk_heads"])),"context_residual_scalars":sum(len(row) for m in a["contexts"] for banks in m.values() for bank in banks if bank is not None for row in bank),"fold":fold,"cpu_ns":time.process_time_ns(),"wall_ns":time.monotonic_ns()-start,"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
    print(b.dump(out).decode())
if __name__=="__main__":main()
