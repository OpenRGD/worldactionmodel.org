"""Resident public fixture worker under unchanged EI-001 policy."""
import os,sys,time,json,resource,hashlib
sys.path[:]=[os.path.dirname(os.path.abspath(__file__))]+sys.path
import sandbox_entry as policy
import btr_wire as wire
MAX_REQUESTS=24
def main():
    stage=os.path.dirname(os.path.abspath(__file__));sys.path[:]=[stage]
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    policy.limits();abi=policy.restrict(stage)
    import model as b
    import compute as c
    def parse(raw):
        if raw is None:raise ValueError("unexpected EOF")
        x=json.loads(raw)
        if b.dump(x)!=raw:raise ValueError("canonical request")
        return x
    def send(x):
        sys.stdout.buffer.write(wire.frame(b.dump(x)));sys.stdout.flush()
    print("READY",flush=True)
    init=parse(wire.read(sys.stdin.buffer))
    if type(init) is not dict or set(init)!={"artifact","sha256","mode","calibration"}:raise ValueError("init")
    a=init["artifact"];sha=hashlib.sha256(b.dump(a)).hexdigest();mode=init["mode"];cal=init["calibration"]
    if sha!=init["sha256"] or mode not in ("pooled","context","direct") or (a["arm"]=="B0")!=(mode=="direct"):raise ValueError("artifact binding")
    send({"sha256":sha,"mode":mode,"calibration":cal,"abi":abi,"cpu_ns":time.process_time_ns(),"rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024})
    ordinal=0
    while ordinal<MAX_REQUESTS:
        raw=wire.read(sys.stdin.buffer)
        if raw is None:return
        x=parse(raw)
        if type(x) is not dict or set(x)!={"ordinal","view"} or type(x["ordinal"]) is not int or x["ordinal"]!=ordinal+1:raise ValueError("request sequence")
        ordinal+=1
        # Test-only failure modes are fixed at process launch, never view-driven.
        probe=sys.argv[1]
        if probe=="hang" and ordinal==2:
            while True:pass
        if probe=="oversize" and ordinal==2:
            sys.stdout.buffer.write((wire.LIMIT+1).to_bytes(4,"big"));sys.stdout.flush();return
        if probe=="truncated" and ordinal==2:
            sys.stdout.buffer.write((100).to_bytes(4,"big")+b"{}");sys.stdout.flush();return
        out,stats=c.predict(a,x["view"],cal,mode)
        start=time.monotonic_ns();encoded=b.dump(out);stats["serialization_ns"]=time.monotonic_ns()-start
        stats["prediction_bytes"]=len(encoded);stats["cpu_ns"]=time.process_time_ns();stats["rss_bytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;stats["abi"]=abi
        result=b'{"metrics":'+b.dump(stats)+b',"prediction":'+encoded+b'}'
        # Ordered outer keys, canonical nested result.
        response=b'{"ordinal":'+b.dump(ordinal-1 if probe=="stale" and ordinal==2 else ordinal)+b',"result":'+result+b',"sha256":'+b.dump(sha)+b'}'
        sys.stdout.buffer.write(wire.frame(response));sys.stdout.flush()
if __name__=="__main__":main()
