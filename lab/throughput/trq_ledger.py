"""Strict serial reservation/accounting around the existing BTR resident."""
import os,time,resource
import btr_resident as r
import btr_wire as wire
import supervisor as rs
MIB=1024**2
PARENT_AS=512*MIB
CHILD_AS=512*MIB
CHILD_CPU_NS=2_000_000_000
MAX_CHILD_CPU_NS=60_000_000_000
MAX_PIPE_BYTES=512*MIB
MAX_SESSIONS=20
def child_cpu_ns():
    u=resource.getrusage(resource.RUSAGE_CHILDREN)
    return round((u.ru_utime+u.ru_stime)*1e9)
def bounded_parent():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for k,n in ((resource.RLIMIT_AS,PARENT_AS),(resource.RLIMIT_CPU,60),(resource.RLIMIT_CORE,0)):
        _,hard=resource.getrlimit(k);v=n if hard==resource.RLIM_INFINITY else min(n,hard)
        resource.setrlimit(k,(v,v))
class Ledger:
    def __init__(self,*,byte_cap=MAX_PIPE_BYTES,cpu_cap=MAX_CHILD_CPU_NS,session_cap=MAX_SESSIONS,as_cap=PARENT_AS+CHILD_AS):
        if any(type(x) is not int or not 0<=x<=cap for x,cap in zip((byte_cap,cpu_cap,session_cap,as_cap),(MAX_PIPE_BYTES,MAX_CHILD_CPU_NS,MAX_SESSIONS,PARENT_AS+CHILD_AS))):raise ValueError("ledger cap")
        self.byte_cap=byte_cap;self.cpu_cap=cpu_cap;self.session_cap=session_cap;self.as_cap=as_cap
        self.active=None;self.sessions=0;self.denials=0;self.charged_bytes=0;self.actual_bytes=0;self.imputed_bytes=0;self.child_cpu=0
        self.parent_begin=time.process_time_ns();self.wall_begin=time.monotonic_ns();self.child_begin=child_cpu_ns();self.records=[];self.peak_rss=0
    def reserve(self,n):
        if type(n) is not int or not 1<=n<=r.MAX_REQUESTS:raise ValueError("request reservation")
        bound=2*(wire.LIMIT+4)*(1+n)+6 # both directions, init + requests + READY
        if self.active is not None or self.sessions>=self.session_cap or PARENT_AS+CHILD_AS>self.as_cap or self.charged_bytes+bound>self.byte_cap or self.child_cpu+CHILD_CPU_NS>self.cpu_cap:
            self.denials+=1;raise RuntimeError("serial aggregate reservation denied")
        token={"ordinal":self.sessions+1,"requests":n,"bytes":bound,"child_cpu_ns":CHILD_CPU_NS,"child_start":child_cpu_ns(),"parent_start":time.process_time_ns(),"wall_start":time.monotonic_ns()}
        self.active=token;self.sessions+=1;return token
    def settle(self,token,session,*,status):
        if self.active is not token:raise RuntimeError("stale lease")
        # Must have reaped before releasing capacity. Failed constructor closes its own child.
        if session is not None and (not session.dead or session.proc.poll() is None):raise RuntimeError("worker still live")
        actual=child_cpu_ns()-token["child_start"]
        if actual<0:raise RuntimeError("child accounting")
        info=session.summary() if session is not None else None
        observed=info["actual_tx_bytes"]+info["actual_rx_bytes"]+6 if info is not None else None
        charge=token["bytes"] if observed is None else observed
        self.charged_bytes+=charge;self.actual_bytes+=observed or 0
        self.imputed_bytes+=charge if observed is None else 0;self.child_cpu+=actual
        if info:self.peak_rss=max(self.peak_rss,info["peak_sampled_parent_worker_rss"])
        record={"session":token["ordinal"],"scheduled":token["requests"],"reserved_bytes":token["bytes"],"charged_bytes":charge,"actual_bytes":observed,"imputed":observed is None,"child_cpu_ns":actual,"parent_cpu_ns":time.process_time_ns()-token["parent_start"],"wall_ns":time.monotonic_ns()-token["wall_start"],"status":status,"session_metrics":info}
        self.records.append(record);self.active=None
        if charge>token["bytes"] or self.charged_bytes>self.byte_cap or self.child_cpu>self.cpu_cap or actual>CHILD_CPU_NS+20_000_000:raise RuntimeError("aggregate cap exceeded")
        return record
    def run(self,a,mode,cal,views,*,probe="normal",expected_sha=None,reference=None):
        token=self.reserve(len(views));session=None;rows=[];status="ok"
        try:
            session=r.Resident(a,mode,cal,probe=probe,expected_sha=expected_sha)
            with session:
                for i,view in enumerate(views):
                    if session.dead:
                        rows.append({"status":"unavailable"});continue
                    try:q=session.decide(view)
                    except RuntimeError:
                        q={"status":"unavailable"};session.close()
                    if q["status"]=="ok" and reference is not None:
                        if reference(view,q["result"]["prediction"]) is not True:raise AssertionError("resident output parity")
                    rows.append({k:v for k,v in q.items() if k!="result"})
        except AssertionError:
            status="parity_failure";raise
        except (RuntimeError,ValueError,OSError,rs.Stop) as exc:
            status="init_or_session_failure"
            rows.extend({"status":"unavailable"} for _ in range(len(views)-len(rows)))
        except BaseException:
            status="unexpected_failure";raise
        finally:
            if session is not None:session.close()
            if status=="ok" and any(q["status"]!="ok" for q in rows):status="decision_failure"
            rec=self.settle(token,session,status=status)
        return rows,rec
    def summary(self):
        if self.active is not None:raise RuntimeError("unsettled lease")
        total_child=child_cpu_ns()-self.child_begin
        if total_child!=self.child_cpu:
            # rusage is microsecond based; round-to-ns arithmetic is exact on this host.
            if abs(total_child-self.child_cpu)>1000:raise RuntimeError("unaccounted child CPU")
        parent=time.process_time_ns()-self.parent_begin
        return {"sessions":self.sessions,"denials":self.denials,"max_reserved_workers":int(self.sessions>0),"reserved_as_sum_bytes":PARENT_AS+CHILD_AS,"parent_as_cap_bytes":resource.getrlimit(resource.RLIMIT_AS)[0],"parent_cpu_cap_seconds":resource.getrlimit(resource.RLIMIT_CPU)[0],"actual_child_cpu_ns":total_child,"parent_cpu_ns":parent,"aggregate_cpu_ns":parent+total_child,"wall_ns":time.monotonic_ns()-self.wall_begin,"charged_bytes":self.charged_bytes,"actual_metered_bytes":self.actual_bytes,"imputed_bytes":self.imputed_bytes,"peak_sampled_parent_worker_rss":self.peak_rss,"all_reaped":all(q["session_metrics"] is None or q["session_metrics"]["reaped"] for q in self.records),"cgroup_v2_root_visible":os.path.isfile("/sys/fs/cgroup/cgroup.controllers"),"cgroup_root_subtree_control_writable":os.access("/sys/fs/cgroup/cgroup.subtree_control",os.W_OK),"cgroup_dedicated_hard_aggregate_bound":False,"kernel_parent_limits_applied":0<resource.getrlimit(resource.RLIMIT_AS)[0]<=PARENT_AS and 0<resource.getrlimit(resource.RLIMIT_CPU)[0]<=60,"limits":{"sessions":self.session_cap,"child_cpu_ns":self.cpu_cap,"frame_bytes":self.byte_cap,"as_reservation":self.as_cap},"full_qualification":False}
