"""Local resident supervisor, reuse PEU validation and RS readiness/Stop."""
import os,sys,time,subprocess,tempfile,shutil,selectors
from pathlib import Path
import btr_fixture as fx
import dataset as d
import model as b
import peu_supervised as peu
import supervisor as rs
import btr_wire as wire
LAB=Path(__file__).resolve().parent
MAX_REQUESTS=24
SESSION_NS=30_000_000_000
def rss(pid):
    try:
        values={}
        with open(f"/proc/{pid}/status",encoding="ascii",errors="replace") as f:
            for line in f:
                if line.startswith(("VmRSS:","VmHWM:")):values[line.split(":")[0]]=int(line.split()[1])*1024
        return values
    except (OSError,ValueError):return {}
class Resident:
    def __init__(self,a,mode,cal=None,probe="normal",expected_sha=None):
        admission_start=time.monotonic_ns();admission_cpu=time.process_time_ns()
        self.sha=peu.admit(a);peu.valid_cal(cal)
        self.a=d.load(d.dump(a));self.cal=d.load(d.dump(cal));self.mode=mode
        if d.digest(d.dump(self.a))!=self.sha:raise ValueError('artifact copy binding')
        self.admission_ns=time.monotonic_ns()-admission_start;self.admission_cpu_ns=time.process_time_ns()-admission_cpu
        if mode not in ("pooled","context","direct") or (a["arm"]=="B0")!=(mode=="direct") or probe not in ("normal","hang","oversize","truncated","stale"):raise ValueError("session mode")
        self.ordinal=0;self.dead=False;self.proc=None;self.peak_sampled_sum=0;self.sample_count=0;self.request_bytes=0;self.response_bytes=0;self.cleanup_ns=0;self.actual_tx=0;self.actual_rx=0
        self.dir=tempfile.TemporaryDirectory(prefix="wam-btr-");self.stage=Path(self.dir.name);self.err=None
        start=time.monotonic_ns();self.start=start;cpu=time.process_time_ns()
        try:
            paths=((LAB/"btr_worker.py","entry.py"),(LAB/"btr_wire.py","btr_wire.py"),(fx.ROOT/"lab/efficiency/compute.py","compute.py"),(fx.ROOT/"lab/remediation/risk.py","risk.py"),(fx.ROOT/"lab/pilot/pilot_model.py","pilot_model.py"),(fx.ROOT/"lab/comparators/model.py","model.py"),(fx.ROOT/"lab/custody/sandbox_entry.py","sandbox_entry.py"))
            self.staging_bytes=0
            for src,name in paths:
                dst=self.stage/name;shutil.copyfile(src,dst);dst.chmod(0o400);self.staging_bytes+=dst.stat().st_size
            self.stage.chmod(0o500);self.err=tempfile.TemporaryFile()
            self.proc=subprocess.Popen([sys.executable,"-I","-S","-B",str(self.stage/"entry.py"),probe],cwd=self.stage,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.err,close_fds=True,bufsize=0)
            rs.ready(self.proc,start+3_000_000_000)
            os.set_blocking(self.proc.stdout.fileno(),False);os.set_blocking(self.proc.stdin.fileno(),False)
            raw=d.dump({"artifact":self.a,"sha256":self.sha if expected_sha is None else expected_sha,"mode":mode,"calibration":self.cal})
            response=self.exchange(wire.frame(raw),start+3_000_000_000)
            ack=d.load(response)
            if set(ack)!={"sha256","mode","calibration","abi","cpu_ns","rss_bytes"} or (ack["sha256"],ack["mode"],ack["calibration"])!=(self.sha,mode,self.cal) or any(type(ack[k]) is not int or ack[k]<=0 for k in ("abi","cpu_ns","rss_bytes")) or ack["abi"]<3:raise ValueError("initial binding")
            self.init_bytes=len(raw)+4;self.init_response_bytes=len(response)+4;self.worker_cpu=ack["cpu_ns"];self.worker_peak_rss=ack["rss_bytes"];self.init_worker_cpu=self.worker_cpu
            self.cold_ns=time.monotonic_ns()-start;self.cold_parent_cpu_ns=time.process_time_ns()-cpu
            if time.monotonic_ns()>start+3_000_000_000:raise rs.Stop("timeout")
        except BaseException:
            self.close()
            raise
    def sample(self):
        if self.proc is None:return
        a=rss(os.getpid());b=rss(self.proc.pid)
        if "VmRSS" in a and "VmRSS" in b:
            self.peak_sampled_sum=max(self.peak_sampled_sum,a["VmRSS"]+b["VmRSS"]);self.sample_count+=1
    def exchange(self,packet,deadline):
        sel=selectors.DefaultSelector();sent=0;out=bytearray();need=4
        try:
            sel.register(self.proc.stdin,selectors.EVENT_WRITE,"in")
            sel.register(self.proc.stdout,selectors.EVENT_READ,"out")
            while True:
                left=(deadline-time.monotonic_ns())/1e9
                if left<=0:raise rs.Stop("timeout")
                self.sample()
                events=sel.select(min(left,.005))
                if not events:continue
                for key,_ in events:
                    if key.data=="in":
                        try:n=os.write(self.proc.stdin.fileno(),packet[sent:sent+65536])
                        except BlockingIOError:continue
                        except BrokenPipeError:raise rs.Stop("invalid")
                        sent+=n;self.actual_tx+=n
                        if sent==len(packet):sel.unregister(self.proc.stdin)
                    else:
                        try:part=os.read(self.proc.stdout.fileno(),min(65536,need-len(out)))
                        except BlockingIOError:continue
                        if not part:raise rs.Stop("invalid")
                        out.extend(part);self.actual_rx+=len(part)
                        if len(out)==4 and need==4:
                            try:need=4+wire.size(bytes(out))
                            except ValueError:raise rs.Stop("invalid")
                        if len(out)==need:
                            if sent!=len(packet):raise rs.Stop("invalid")
                            if time.monotonic_ns()>deadline:raise rs.Stop("timeout")
                            self.sample()
                            return bytes(out[4:])
        finally:sel.close()
    def decide(self,view,*,ordinal=None,deadline_ms=100):
        if self.dead:raise RuntimeError("session closed")
        if self.ordinal>=MAX_REQUESTS or time.monotonic_ns()>self.start+SESSION_NS:
            self.close();raise RuntimeError("session exhausted")
        if not 0<deadline_ms<=100:raise ValueError("deadline cap")
        start=time.monotonic_ns();cpu=time.process_time_ns();deadline=min(start+int(deadline_ms*1e6),self.start+SESSION_NS);prev=self.worker_cpu
        self.ordinal+=1;sent=received=0;tx0=self.actual_tx;rx0=self.actual_rx
        try:
            b.encode(view)
            raw=d.dump({"ordinal":self.ordinal if ordinal is None else ordinal,"view":view});packet=wire.frame(raw);sent=len(packet);self.request_bytes+=sent
            response=self.exchange(packet,deadline);received=len(response)+4;self.response_bytes+=received
            envelope=d.load(response)
            if set(envelope)!={"ordinal","sha256","result"} or type(envelope["ordinal"]) is not int or envelope["ordinal"]!=self.ordinal or envelope["sha256"]!=self.sha:raise ValueError("response binding")
            result=envelope["result"];peu.validate(self.a,view,self.cal,self.mode,result)
            m=result["metrics"]
            if m["cpu_ns"]<prev:raise ValueError("nonmonotonic worker CPU")
            self.worker_cpu=m["cpu_ns"];self.worker_peak_rss=max(self.worker_peak_rss,m["rss_bytes"])
            elapsed=time.monotonic_ns()-start
            if time.monotonic_ns()>deadline:raise rs.Stop("timeout")
            return {"status":"ok","ordinal":self.ordinal,"decision_ns":elapsed,"parent_cpu_ns":time.process_time_ns()-cpu,"worker_cpu_ns":self.worker_cpu-prev,"cpu_imputed":False,"request_bytes":sent,"response_bytes":received,"actual_tx_bytes":self.actual_tx-tx0,"actual_rx_bytes":self.actual_rx-rx0,"result":result}
        except (ValueError,TypeError,KeyError,rs.Stop,OSError) as exc:
            status=exc.status if isinstance(exc,rs.Stop) else "invalid"
            elapsed=time.monotonic_ns()-start
            self.close()
            return {"status":status,"ordinal":self.ordinal,"decision_ns":elapsed,"parent_cpu_ns":time.process_time_ns()-cpu,"worker_cpu_ns":max(self.worker_cpu-prev,elapsed+self.cleanup_ns),"cpu_imputed":True,"request_bytes":sent,"response_bytes":received,"actual_tx_bytes":self.actual_tx-tx0,"actual_rx_bytes":self.actual_rx-rx0,"cleanup_ns":self.cleanup_ns}
    def close(self):
        if self.dead:return
        self.dead=True;start=time.monotonic_ns()
        if self.proc is not None:
            self.sample()
            if self.proc.poll() is None:self.proc.kill()
            self.proc.wait()
            for pipe in (self.proc.stdin,self.proc.stdout):
                if pipe is not None:pipe.close()
        if self.err is not None:self.err.close()
        self.stage.chmod(0o700);self.dir.cleanup();self.cleanup_ns=time.monotonic_ns()-start
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def summary(self):
        return {"admission_ns":self.admission_ns,"admission_cpu_ns":self.admission_cpu_ns,"actual_tx_bytes":self.actual_tx,"actual_rx_bytes":self.actual_rx,"cold_ns":self.cold_ns,"cold_parent_cpu_ns":self.cold_parent_cpu_ns,"init_worker_cpu_ns":self.init_worker_cpu,"init_bytes":self.init_bytes,"init_response_bytes":self.init_response_bytes,"request_bytes":self.request_bytes,"response_bytes":self.response_bytes,"staging_bytes":self.staging_bytes,"sample_count":self.sample_count,"peak_sampled_parent_worker_rss":self.peak_sampled_sum,"parent_lifetime_peak_rss":rss(os.getpid()).get("VmHWM"),"worker_lifetime_peak_rss":self.worker_peak_rss,"cleanup_ns":self.cleanup_ns,"requests":self.ordinal,"reaped":self.dead and self.proc.poll() is not None}
