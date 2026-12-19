"""Bounded line-fed training process; dense comparator only on tiny historical input."""
import os,sys,time,json,resource,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for folder in ("pilot","remediation","comparators","efficiency"):
    sys.path.insert(0,str(root/folder))
import model as b
import fit as dense
import btr_training as t
def main():
    start=time.monotonic_ns();os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_FSIZE,(256*1024**2,256*1024**2))
    mode,arm,seed=sys.argv[1:];seed=int(seed)
    def groups():
        while True:
            raw=sys.stdin.buffer.readline(t.MAX_LINE+1)
            if not raw:return
            if len(raw)>t.MAX_LINE or not raw.endswith(b"\n"):raise ValueError("bounded line")
            value=json.loads(raw)
            if b.dump(value)+b"\n"!=raw:raise ValueError("canonical input")
            yield value
    input_start=time.monotonic_ns()
    if mode=="bounded":
        with t.Store() as store:
            for g in groups():store.add(g)
            store.finish();preprocess_ns=time.monotonic_ns()-input_start
            a,fold=t.fit(store,arm,seed);metrics=store.metrics()
    elif mode=="dense":
        gs=[];h=hashlib.sha256();nbytes=0
        for g in groups():
            if len(gs)>=24:raise ValueError("dense reference restricted to historical fixture")
            raw=b.dump(g)+b"\n";h.update(raw);nbytes+=len(raw);gs.append(g)
        preprocess_ns=time.monotonic_ns()-input_start
        a,fold=dense.fit(arm,gs,seed)
        metrics={"input_bytes":nbytes,"input_sha256":h.hexdigest()}
    else:raise ValueError("fit mode")
    raw=b.dump(a)
    out={"artifact":a,"artifact_sha256":hashlib.sha256(raw).hexdigest(),"artifact_bytes":len(raw),"fold":fold,"cpu_ns":time.process_time_ns(),"wall_ns":time.monotonic_ns()-start,"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"preprocess_wall_ns":preprocess_ns,"storage":metrics}
    print(b.dump(out).decode())
if __name__=="__main__":main()
