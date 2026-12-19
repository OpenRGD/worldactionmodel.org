"""Scoped CPython buffer exports and trusted local gather+DNK compilation."""
from contextlib import contextmanager
from array import array
import ctypes as ct
import hashlib,os,subprocess,tempfile,time
from pathlib import Path
import dnk_native as dnk
LAB=Path(__file__).resolve().parent
MODES={"transition":0,"direct":1,"risk":2}
DIMS=(108,99,118)
HEADS=(3,2,1)
class PyBuffer(ct.Structure):
    _fields_=[("buf",ct.c_void_p),("obj",ct.c_void_p),("len",ct.c_ssize_t),("itemsize",ct.c_ssize_t),("readonly",ct.c_int),("ndim",ct.c_int),("format",ct.c_void_p),("shape",ct.c_void_p),("strides",ct.c_void_p),("suboffsets",ct.c_void_p),("internal",ct.c_void_p)]
_get=ct.pythonapi.PyObject_GetBuffer
_get.argtypes=[ct.py_object,ct.POINTER(PyBuffer),ct.c_int];_get.restype=ct.c_int
_release=ct.pythonapi.PyBuffer_Release
_release.argtypes=[ct.POINTER(PyBuffer)];_release.restype=None
@contextmanager
def borrow(obj,expected_bytes,readonly=False):
    v=PyBuffer()
    if _get(obj,ct.byref(v),0):raise ValueError("buffer export")
    try:
        if v.len!=expected_bytes or not v.buf or readonly and not v.readonly:raise ValueError("buffer length or mutability")
        yield v.buf
    finally:
        _release(ct.byref(v))
@contextmanager
def build():
    env=dnk.environment()
    sources=[dnk.LAB/"dnk_kernel.c",LAB/"dfp_gather.c"]
    with tempfile.TemporaryDirectory(prefix="wam-dfp-") as directory:
        path=Path(directory)/"gather.so"
        start=time.monotonic_ns();cpu=time.process_time_ns();child=dnk.child_cpu()
        clean={"LC_ALL":"C","PATH":"/usr/bin:/bin"}
        compiler=subprocess.run([dnk.COMPILER,"--version"],capture_output=True,check=True,timeout=5,env=clean).stdout.decode().splitlines()[0]
        subprocess.run([dnk.COMPILER,*dnk.FLAGS,*map(str,sources),"-o",str(path),"-lm"],check=True,timeout=20,env=clean)
        sha=dnk.digest(path);path.chmod(0o400)
        with open(dnk.COMPILER,"rb") as stream:compiler_sha=hashlib.file_digest(stream,"sha256").hexdigest()
        model=None
        with open("/proc/cpuinfo",encoding="ascii",errors="replace") as stream:
            for line in stream:
                if line.startswith("model name"):
                    model=line.split(":",1)[1].strip();break
        receipt={"runtime":env,"cpu_model":model,"compiler":compiler,"compiler_sha256":compiler_sha,"flags":list(dnk.FLAGS),"sources":{p.name:dnk.digest(p) for p in sources},"binary_sha256":sha,"binary_bytes":path.stat().st_size,"compile_child_cpu_ns":dnk.child_cpu()-child,"compile_parent_cpu_ns":time.process_time_ns()-cpu,"compile_wall_ns":time.monotonic_ns()-start}
        yield path,sha,receipt
class Kernel(dnk.Kernel):
    def __init__(self,path,sha):
        super().__init__(path,sha)
        V=ct.c_void_p;S=ct.c_size_t;U=ct.c_uint32;I=ct.c_int
        self.lib.dfp_row.argtypes=[V,S,V,S,S,U,I,V,S];self.lib.dfp_row.restype=I
        self.lib.dfp_epoch.argtypes=[V,S,V,S,S,V,S,I,ct.c_double,V,S,V];self.lib.dfp_epoch.restype=I
    def checked_table(self,store,kind):
        if kind not in MODES:raise ValueError("kind")
        table=store.table(kind)
        stride=119 if kind=="risk" else 100
        if type(table) is not array or table.typecode!="d" or table.itemsize!=8 or len(table)!=len(store.hs)*27*stride:
            raise ValueError("packed table shape/type")
        return table
    def row(self,store,kind,index):
        if kind not in MODES:raise ValueError("kind")
        mode=MODES[kind]
        if type(index) is not int or not 0<=index<=0xffffffff:raise ValueError("index domain")
        table=self.checked_table(store,kind);count=1+HEADS[mode]+DIMS[mode];out=(ct.c_double*count)()
        with borrow(store.mapping,store.bytes,True) as sp,borrow(table,len(table)*8) as tab:
            rc=self.lib.dfp_row(sp,store.bytes,tab,len(table),len(store.hs),index,mode,out,count)
        if rc:raise ValueError("packed row rejected: "+str(rc))
        return list(out)
    def epoch(self,store,kind,order,weights,rate):
        if kind not in MODES:raise ValueError("kind")
        mode=MODES[kind];table=self.checked_table(store,kind)
        if type(order) is not array or order.typecode!="I" or order.itemsize!=4 or not 1<=len(order)<=6220800:
            raise ValueError("epoch index shape/type")
        if not isinstance(weights,ct.Array) or weights._type_ is not ct.c_double or len(weights)!=DIMS[mode]*HEADS[mode]:
            raise ValueError("epoch weight shape/type")
        stats=(ct.c_uint64*3)()
        with borrow(store.mapping,store.bytes,True) as sp,borrow(table,len(table)*8) as tab,borrow(order,len(order)*4) as idx:
            rc=self.lib.dfp_epoch(sp,store.bytes,tab,len(table),len(store.hs),idx,len(order),mode,rate,weights,len(weights),stats)
        if rc:raise ValueError("packed epoch rejected; discard weights: "+str(rc))
        return tuple(stats)
