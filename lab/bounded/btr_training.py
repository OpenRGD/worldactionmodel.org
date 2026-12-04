"""Exact lazy SGD, bounded spool and virtual family bootstrap; research-only."""
from array import array
from bisect import bisect_right
from collections import Counter
import hashlib,os,random,struct,sys,tempfile
import model as b
import pilot_model as p
import risk
import compute as c
RECORD=struct.Struct("<I3b11d")
MAX_FAMILIES=120
MAX_SNAPSHOTS=2400
MAX_ROWS=2073600
MAX_INDEX=3*MAX_ROWS
MAX_SPOOL=256*1024**2
MAX_LINE=1024**2
class Store:
    def __init__(self):
        self.file=tempfile.TemporaryFile(mode="w+b")
        self.hs=[];self.spans={};self.counts={};self.rows=0
        self.bytes=0;self.input_bytes=0;self.input_hash=hashlib.sha256()
        self.index_bytes=0;self.index_allocated=0;self.feature_dim=0
        self.residual_evals=0
    def __enter__(self):return self
    def __exit__(self,*args):self.file.close()
    def add(self,g):
        if type(g) is not dict or set(g)!={"family","view","rows","draws"} or type(g["family"]) is not str or not g["family"] or len(g["family"])>64 or type(g["draws"]) is not int or not 1<=g["draws"]<=32:raise ValueError("training snapshot")
        if type(g["rows"]) is not list or len(g["rows"])!=27*g["draws"]:raise ValueError("snapshot rows")
        raw=b.dump(g)+b"\n"
        n=len(g["rows"]);family=g["family"]
        if len(raw)>MAX_LINE or len(self.hs)>=MAX_SNAPSHOTS or self.rows+n>MAX_ROWS or self.bytes+n*RECORD.size>MAX_SPOOL or (family not in self.spans and len(self.spans)>=MAX_FAMILIES):raise ValueError("spool limit")
        rows=b.prepare([{k:g[k] for k in ("view","rows","draws")}])[0]
        idx=len(self.hs);h=rows[0][0];self.hs.append(h)
        self.spans.setdefault(family,[]).append((self.rows,n))
        self.counts.setdefault(family,Counter())[c.context(h)]+=n
        self.input_hash.update(raw);self.input_bytes+=len(raw)
        for _,seq,t,y in rows:
            self.file.write(RECORD.pack(idx,*seq,*(v for frame in t for v in frame),*y))
        self.rows+=n;self.bytes+=n*RECORD.size
    def finish(self):
        if not self.rows or len(self.spans)<3:raise ValueError("training family coverage")
        self.file.flush()
        if os.fstat(self.file.fileno()).st_size!=self.bytes:raise ValueError("spool size")
    def get(self,i):
        if type(i) is not int or not 0<=i<self.rows:raise IndexError(i)
        raw=os.pread(self.file.fileno(),RECORD.size,i*RECORD.size)
        if len(raw)!=RECORD.size:raise ValueError("spool truncated")
        v=RECORD.unpack(raw)
        return self.hs[v[0]],tuple(v[1:4]),tuple(tuple(v[4+3*k:7+3*k]) for k in range(3)),tuple(v[13:15])
    def rows_for(self,keys):return Rows(self,[span for key in keys for span in self.spans[key]])
    def order(self,n):
        if type(n) is not int or not 1<=n<=MAX_INDEX:raise ValueError("index cap")
        v=array("I",range(n))
        if v.itemsize!=4:raise RuntimeError("uint32 array required")
        self.index_bytes=max(self.index_bytes,len(v)*v.itemsize)
        self.index_allocated=max(self.index_allocated,sys.getsizeof(v))
        return v
    def metrics(self):
        return {"rows":self.rows,"families":len(self.spans),"snapshots":len(self.hs),"spool_bytes":self.bytes,"input_bytes":self.input_bytes,"input_sha256":self.input_hash.hexdigest(),"index_bytes_peak":self.index_bytes,"index_allocated_peak":self.index_allocated,"feature_dim_peak":self.feature_dim,"feature_rows_materialized_at_once":1,"sampled_residual_evaluations":self.residual_evals}
class Rows:
    def __init__(self,store,spans):
        self.store=store;self.spans=spans;self.ends=[];n=0
        for start,count in spans:n+=count;self.ends.append(n)
        self.n=n
    def __len__(self):return self.n
    def __getitem__(self,i):
        if not 0<=i<self.n:raise IndexError(i)
        k=bisect_right(self.ends,i);base=0 if k==0 else self.ends[k-1]
        return self.store.get(self.spans[k][0]+i-base)
    def __iter__(self):
        for start,count in self.spans:
            for i in range(start,start+count):yield self.store.get(i)
def boot(store,keys,seed):
    rng=random.Random(seed)
    return store.rows_for([keys[rng.randrange(len(keys))] for _ in keys])
def feature(rows,i,kind):
    if kind=="transition":
        j,k=divmod(i,3);h,s,t,y=rows[j]
        return p.trans(h,s[:k+1],k,None if k==0 else t[k-1],"compact"),t[k]
    h,s,t,y=rows[i]
    if kind=="direct":return p.direct(h,s,"compact"),y
    if kind=="risk":return risk.features(h,s,"compact"),(y[1],)
    raise ValueError("feature kind")
def train(store,rows,kind,seed):
    n=len(rows)*(3 if kind=="transition" else 1);order=store.order(n)
    x,y=feature(rows,0,kind);dim=len(x);heads=len(y)
    store.feature_dim=max(store.feature_dim,dim)
    w=[[0.]*dim for _ in range(heads)];rng=random.Random(seed)
    logistic=kind=="risk"
    for epoch in range(8 if logistic else 4):
        rng.shuffle(order)
        for i in order:
            x,y=feature(rows,i,kind)
            alpha=(.7/(1+epoch/4) if logistic else .35/(1.+epoch))/(1e-6+b.dot(x,x))
            for weights,target in zip(w,y):
                step=alpha*(target-(risk.sigmoid(b.dot(weights,x)) if logistic else b.dot(weights,x)))
                for j,val in enumerate(x):weights[j]=.99999*weights[j]+step*val
    return w[0] if logistic else w
def fit(store,arm,seed):
    if arm not in ("A-001","B0") or type(seed) is not int or seed not in range(5):raise ValueError("fit arm/seed")
    store.finish();keys=sorted(store.spans);fold=p.folds(keys)
    core={"schema":p.SCHEMA,"arm":arm,"variant":"compact","seed":seed,"members":[]}
    contexts=[];support=[];oof=0
    total=store.rows
    ctx_count={z:sum(store.counts[f][z] for f in keys) for z in c.CONTEXTS}
    ctx_fams={z:sum(store.counts[f][z]>0 for f in keys) for z in c.CONTEXTS}
    for m in range(5):
        ms=seed*1009+17+m;rows=boot(store,keys,ms)
        if arm=="B0":
            core["members"].append({"head":train(store,rows,"direct",ms)})
            continue
        rng=random.Random(ms+900)
        wanted=[[rng.randrange(total) for _ in range(64)] for _ in range(3)]
        global_sets=[set(x) for x in wanted];global_found=[{} for _ in range(3)]
        crng=random.Random(ms+1900);c_wanted={};receipt={}
        for z in c.CONTEXTS:
            n=ctx_count[z];nf=ctx_fams[z];ok=n>=64 and nf>=2
            c_wanted[z]=[[crng.randrange(n) for _ in range(64)] if ok else None for _ in range(3)]
            receipt[z]=[{"rows":n,"families":nf,"fallback":not ok} for _ in range(3)]
        c_sets={z:[set(x or []) for x in v] for z,v in c_wanted.items()}
        c_found={z:[{} for _ in range(3)] for z in c.CONTEXTS}
        gi=0;ci=Counter()
        for k in range(3):
            tr=[f for f in keys if fold[f]!=k];held=[f for f in keys if fold[f]==k]
            if set(tr)&set(held):raise AssertionError("OOF overlap")
            fs=ms+100*(k+1);w=train(store,boot(store,tr,fs),"transition",fs)
            for family in held:
                for h,seq,t,y in store.rows_for([family]):
                    z=c.context(h);j=ci[z]
                    for step in range(3):
                        need_global=gi in global_sets[step];need_ctx=j in c_sets[z][step]
                        if need_global or need_ctx:
                            x=p.trans(h,seq[:step+1],step,None if step==0 else t[step-1],"compact")
                            error=[v-q for v,q in zip(t[step],b.linear(w,x))]
                            store.residual_evals+=1
                            if need_global:global_found[step][gi]=error
                            if need_ctx:c_found[z][step][j]=error
                        oof+=1
                    gi+=1;ci[z]+=1
        if gi!=total or any(ci[z]!=ctx_count[z] for z in c.CONTEXTS):raise AssertionError("OOF coverage")
        w=train(store,rows,"transition",ms)
        bank=[[global_found[k][i] for i in wanted[k]] for k in range(3)]
        core["members"].append({"transition":w,"residuals":bank})
        contexts.append({z:[None if indices is None else [c_found[z][k][i] for i in indices] for k,indices in enumerate(c_wanted[z])] for z in c.CONTEXTS})
        support.append(receipt)
    heads=[train(store,boot(store,keys,seed*1009+17+m),"risk",seed*1009+17+m+2000) for m in range(5)]
    a={"schema":c.SCHEMA,"arm":arm,"variant":"compact","seed":seed,"core":core,"risk_heads":heads,"contexts":contexts}
    return a,{"families":len(keys),"fold_counts":[sum(fold[f]==k for f in keys) for k in range(3)],"oof_rows":oof,"context_support":support}
