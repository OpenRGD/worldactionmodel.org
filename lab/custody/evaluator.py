"""EI-001 bounded worker, data-only admission and public commit-before-score."""
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import dataset as d
import model
import oracle

LAB=Path(__file__).resolve().parent
LIMIT=2*1024**2
def numeric(x):return type(x) in (float,int) and math.isfinite(x) and abs(x)<=1e6
def matrix(m,rows,cols):
    return type(m) is list and len(m)==rows and all(type(row) is list and len(row)==cols and all(numeric(v) for v in row) for row in m)
def admit(a):
    if type(a) is not dict or a.get("schema")!=model.SCHEMA or a.get("arm") not in model.ARMS or type(a.get("seed")) is not int or a["seed"] not in range(5):raise ValueError("artifact identity")
    arm=a["arm"];expected={"schema","arm","seed","members"}|({"means"} if arm=="B2" else set())
    if set(a)!=expected or type(a["members"]) is not list:raise ValueError("artifact fields")
    if arm=="B2":
        if a["members"] or not matrix(a["means"],27,2) or any(not -1.1<=u<=1 or not 0<=p<=1 for u,p in a["means"]):raise ValueError("statistical artifact")
    else:
        if len(a["members"])!=5:raise ValueError("ensemble size")
        shapes={"A-001":{"transition":(3,108),"residuals":(64,3)},"B0":{"head":(2,99)},"B1":{"one":(3,108),"head":(2,102)}}[arm]
        for m in a["members"]:
            if type(m) is not dict or set(m)!=set(shapes) or not all(matrix(m[k],*shape) for k,shape in shapes.items()):raise ValueError("artifact tensor shape/value")
    raw=d.dump(a)
    if len(raw)>LIMIT:raise ValueError("artifact size")
    return d.digest(raw)
def validate_output(arm,out,view):
    if type(out) is not dict or set(out)!={"scores","choice","status"} or type(out["scores"]) is not list or len(out["scores"])!=27:raise ValueError("decision schema")
    h=model.encode(view)
    expected={"seq","utility","collision","member_utility_range"}|({"samples"} if arm=="A-001" else {"first_step"} if arm=="B1" else set())
    for seq,row in zip(model.SEQS,out["scores"]):
        if type(row) is not dict or set(row)!=expected or not model.valid_seq(row["seq"]) or tuple(row["seq"])!=seq or not all(numeric(row[k]) for k in ("utility","collision","member_utility_range")) or not -1.1<=row["utility"]<=1 or not 0<=row["collision"]<=1 or not 0<=row["member_utility_range"]<=2.1+1e-12:raise ValueError("score schema")
        if arm=="A-001":
            samples=row["samples"]
            if type(samples) is not list or len(samples)!=32:raise ValueError("trajectory count")
            for trace in samples:
                if not matrix(trace,3,3):raise ValueError("trajectory shape")
                for k,frame in enumerate(trace):
                    if abs(frame[0])>20 or abs(frame[1])>1 or frame[2] not in (0,1) or (frame[2] and (frame[1]!=0 or any(p!=frame for p in trace[k:]))):raise ValueError("trajectory domain")
            if not math.isclose(row["collision"],sum(t[-1][2] for t in samples)/32,abs_tol=1e-12) or not math.isclose(row["utility"],sum(model.sample_utility(t,h,seq) for t in samples)/32,abs_tol=1e-12):raise ValueError("trajectory score mismatch")
        elif arm=="B1":
            if not matrix(row["first_step"],5,3) or any(abs(x)>20 or abs(v)>1 or not 0<=p<=1 for x,v,p in row["first_step"]):raise ValueError("first step domain")
    choice=model.choose(out["scores"])
    if (out["choice"] is not None and not model.valid_seq(out["choice"])) or out["choice"]!=choice or out["status"]!=("selected" if choice is not None else "abstain"):raise ValueError("choice mismatch")
    return choice
def launch(mode,payload,timeout=3.0):
    raw=d.dump(payload)
    if len(raw)>LIMIT:raise ValueError("input size")
    with tempfile.TemporaryDirectory(prefix="wam-fixture-") as directory:
        root=Path(directory);stage=root/"stage";stage.mkdir()
        shutil.copyfile(LAB/"sandbox_entry.py",stage/"entry.py")
        shutil.copyfile(d.ROOT/"lab/comparators/model.py",stage/"model.py")
        for p in stage.iterdir():p.chmod(0o400)
        canary=root/"private-canary";canary.write_bytes(b"PUBLIC FIXTURE CANARY")
        if mode=="probe":
            (stage/"escape").symlink_to(canary)
            raw=d.dump({"outside":str(canary),"oracle_path":str(d.ROOT/"lab/w001/oracle.py")})
        stage.chmod(0o500)
        try:
            with tempfile.TemporaryFile() as stdout,tempfile.TemporaryFile() as stderr:
                try:
                    p=subprocess.run([sys.executable,"-I","-S","-B",str(stage/"entry.py"),mode],input=raw,stdout=stdout,stderr=stderr,cwd=stage,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},close_fds=True,timeout=timeout)
                except subprocess.TimeoutExpired:return {"kind":"timeout"}
                if p.returncode!=0:
                    stderr.seek(0)
                    raise RuntimeError("isolated worker failed closed: "+stderr.read(1500).decode("utf-8","replace"))
                stdout.seek(0);response=stdout.read(LIMIT+1)
                if len(response)>LIMIT:raise ValueError("output size")
                result=d.load(response.rstrip(b"\n"))
                if set(result)!={"abi","result"} or type(result["abi"]) is not int or result["abi"]<3:raise ValueError("worker envelope")
                if canary.read_bytes()!=b"PUBLIC FIXTURE CANARY":raise ValueError("canary mutated")
                return {"kind":"ok",**result}
        finally:stage.chmod(0o700)
def infer(artifact,view):
    admit(artifact);model.encode(view)
    result=launch("infer",{"artifact":artifact,"view":view})
    if result["kind"]!="ok":raise RuntimeError("fixture inference timeout")
    validate_output(artifact["arm"],result["result"],view)
    return result
def make_commit(dataset_sha,split,views,artifacts,outputs):
    if split not in ("iid","shifted") or set(artifacts)!=set(model.ARMS):raise ValueError("evaluation scope")
    if len(views)!=6 or len({v["id"] for v in views})!=6:raise ValueError("view coverage")
    entries=[]
    expected={(arm,v["id"]) for arm in model.ARMS for v in views}
    if set(outputs)!=expected:raise ValueError("prediction coverage")
    for arm in model.ARMS:
        a=artifacts[arm];sha=admit(a)
        if a["arm"]!=arm:raise ValueError("arm mismatch")
        for v in views:
            out=outputs[(arm,v["id"])]
            choice=validate_output(arm,out,v["view"])
            entries.append({"arm":arm,"snapshot":v["id"],"artifact_sha256":sha,"decision_sha256":d.digest(d.dump(out)),"choice":choice,"status":out["status"]})
    return d.dump({"schema":"EI-001-public-commit-v1","dataset_sha256":dataset_sha,"split":split,"entries":entries})
def score_after_commit(raw,expected,dataset_raw,dataset_sha,split,views,artifacts,outputs,open_labels):
    # Caller retains expected digest separately. No label callback before all checks.
    if type(expected) is not str or d.digest(raw)!=expected:raise ValueError("prediction commitment mismatch")
    if raw!=make_commit(dataset_sha,split,views,artifacts,outputs):raise ValueError("prediction binding mismatch")
    m=d.manifest(dataset_raw,dataset_sha)
    if d.read_bundle(m,split+".views",d.dump(views))!=views:raise ValueError("view binding mismatch")
    committed=d.load(raw)
    labels=d.read_bundle(m,split+".labels",open_labels())
    plan=d.allocation();d.validate_pair(plan,split,views,labels,replay=False)
    byid={l["id"]:l for l in labels}
    result=[]
    for item in committed["entries"]:
        label=byid[item["snapshot"]]
        choice=None if item["choice"] is None else tuple(item["choice"])
        result.append({"arm":item["arm"],"snapshot":item["snapshot"],"score":oracle.score(d.rows_for_oracle(label["rows"]),label["draws"],choice)})
    return result
