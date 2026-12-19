"""Trusted temporary native build and bounded internal batch buffers."""
from contextlib import contextmanager
import ctypes as ct
import hashlib,os,platform,resource,struct,subprocess,sys,tempfile,time
from pathlib import Path
LAB=Path(__file__).resolve().parent
COMPILER="/usr/bin/gcc"
FLAGS=("-std=c11","-O3","-shared","-fPIC","-fno-fast-math","-ffp-contract=off","-fexcess-precision=standard","-frounding-math","-fno-builtin-exp","-fno-tree-vectorize","-march=x86-64","-mtune=generic","-mfpmath=sse","-Wl,--build-id=none")
MAX_DIM=118
MAX_HEADS=3
MAX_BATCH=128
MAX_BINARY=2*1024**2
def digest(path):
    if not path.is_file() or path.stat().st_size>MAX_BINARY:raise ValueError("local file cap")
    return hashlib.sha256(path.read_bytes()).hexdigest()
def child_cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return round((r.ru_utime+r.ru_stime)*1e9)
def environment():
    if (sys.platform,platform.machine(),platform.python_implementation(),sys.version_info[:3])!=("linux","x86_64","CPython",(3,14,4)) or sys.float_info.mant_dig!=53 or sys.float_info.radix!=2 or struct.calcsize("d")!=8:
        raise RuntimeError("unqualified numerical runtime: expected Linux x86_64 CPython 3.14.4 binary64")
    return {"python":sys.version,"machine":platform.machine(),"libc":platform.libc_ver(),"kernel":platform.release(),"affinity":sorted(os.sched_getaffinity(0))}
@contextmanager
def build():
    env=environment();source=LAB/"dnk_kernel.c"
    with tempfile.TemporaryDirectory(prefix="wam-dnk-") as directory:
        path=Path(directory)/"kernel.so"
        start=time.monotonic_ns();cpu=time.process_time_ns();child=child_cpu()
        ver=subprocess.run([COMPILER,"--version"],capture_output=True,check=True,timeout=5,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"}).stdout.decode().splitlines()[0]
        subprocess.run([COMPILER,*FLAGS,str(source),"-o",str(path),"-lm"],check=True,timeout=20,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
        sha=digest(path);path.chmod(0o400)
        receipt={"runtime":env,"compiler":ver,"compiler_sha256":None,"flags":list(FLAGS),"source_sha256":digest(source),"binary_sha256":sha,"binary_bytes":path.stat().st_size,"compile_child_cpu_ns":child_cpu()-child,"compile_parent_cpu_ns":time.process_time_ns()-cpu,"compile_wall_ns":time.monotonic_ns()-start}
        # Compiler executable may be a symlink; hash actual bytes in bounded chunks.
        with open(COMPILER,"rb") as stream:
            receipt["compiler_sha256"]=hashlib.file_digest(stream,"sha256").hexdigest()
        yield path,sha,receipt
class Kernel:
    def __init__(self,path,sha):
        environment()
        path=Path(path)
        if digest(path)!=sha:raise ValueError("native binary binding")
        self.lib=ct.CDLL(str(path.resolve()))
        P=ct.POINTER(ct.c_double);S=ct.c_size_t
        self.lib.dnk_environment.argtypes=[];self.lib.dnk_environment.restype=ct.c_int
        self.lib.dnk_dot.argtypes=[P,P,S,P];self.lib.dnk_dot.restype=ct.c_int
        self.lib.dnk_batch.argtypes=[P,P,S,S,S,ct.c_double,ct.c_int];self.lib.dnk_batch.restype=ct.c_int
        if self.lib.dnk_environment()!=1:raise RuntimeError("native floating environment")
    def dot(self,w,x):
        if not 1<=len(w)==len(x)<=MAX_DIM:raise ValueError("dot dimensions")
        W=ct.c_double*len(w);out=ct.c_double()
        if self.lib.dnk_dot(W(*w),W(*x),len(w),ct.byref(out)):raise ValueError("native dot rejected")
        return out.value
class Batch:
    def __init__(self,kernel,dim,heads,logistic,capacity=MAX_BATCH,weights=None):
        if type(dim) is not int or type(heads) is not int or type(capacity) is not int or not 1<=dim<=MAX_DIM or not 1<=heads<=MAX_HEADS or not 1<=capacity<=MAX_BATCH or type(logistic) is not bool or logistic and heads!=1:raise ValueError("batch dimensions")
        self.kernel=kernel;self.dim=dim;self.heads=heads;self.logistic=logistic;self.capacity=capacity;self.n=0;self.failed=False
        self.stride=1+heads+dim
        self.buf=(ct.c_double*(capacity*self.stride))()
        self.pack=struct.Struct("="+str(self.stride)+"d")
        self.w=(ct.c_double*(dim*heads))()
        if weights is not None:
            if len(weights)!=heads or any(len(row)!=dim for row in weights):raise ValueError("weights shape")
            for h,row in enumerate(weights):
                for j,v in enumerate(row):self.w[h*dim+j]=v
        self.calls=0;self.updates=0
    @property
    def bytes(self):return ct.sizeof(self.buf)+ct.sizeof(self.w)
    def append(self,x,y,den):
        if self.failed or self.n>=self.capacity or len(x)!=self.dim or len(y)!=self.heads:raise ValueError("batch row")
        self.pack.pack_into(self.buf,self.n*self.pack.size,den,*y,*x)
        self.n+=1
    def flush(self,rate):
        if self.failed or not self.n:raise ValueError("batch state")
        rc=self.kernel.lib.dnk_batch(self.w,self.buf,self.n,self.dim,self.heads,rate,int(self.logistic))
        self.calls+=1
        if rc:
            self.failed=True;raise ValueError("native update rejected: "+str(rc))
        self.updates+=self.n;self.n=0
    def result(self):
        if self.failed or self.n:raise ValueError("unfinished or rejected batch")
        w=[list(self.w[h*self.dim:(h+1)*self.dim]) for h in range(self.heads)]
        return w[0] if self.logistic else w
