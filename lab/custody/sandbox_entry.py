"""Trusted Linux x86-64 fixture entry. Fail closed; no unconfined fallback."""
import ctypes
import errno
import hashlib
import itertools
import json
import math
import operator
import os
import platform
import random
import resource
import socket
import subprocess
import sys
import time

# Preload the trusted runtime modules that model.py imports. No repository path.
LIBC=ctypes.CDLL(None,use_errno=True)
LIBC.syscall.restype=ctypes.c_long
SC=ctypes.CDLL("libseccomp.so.2",use_errno=True)
SC.seccomp_init.argtypes=[ctypes.c_uint32];SC.seccomp_init.restype=ctypes.c_void_p
SC.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];SC.seccomp_syscall_resolve_name.restype=ctypes.c_int
SC.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint];SC.seccomp_rule_add.restype=ctypes.c_int
SC.seccomp_load.argtypes=[ctypes.c_void_p];SC.seccomp_load.restype=ctypes.c_int
SC.seccomp_release.argtypes=[ctypes.c_void_p];SC.seccomp_release.restype=None
class PathRule(ctypes.Structure):
    _pack_=1
    _fields_=[("allowed_access",ctypes.c_uint64),("parent_fd",ctypes.c_int32)]
def syscall(number,*args):
    rc=LIBC.syscall(number,*args)
    if rc<0:raise OSError(ctypes.get_errno(),"Landlock syscall failed")
    return rc
def restrict(stage):
    if sys.platform!="linux" or platform.machine()!="x86_64":raise RuntimeError("unsupported isolation platform")
    abi=syscall(444,0,0,1)
    if abi<3:raise RuntimeError("Landlock ABI >=3 required")
    # ABI 3 filesystem rights: includes refer and truncate; no read outside stage.
    access=ctypes.c_uint64((1<<15)-1)
    rules=syscall(444,ctypes.byref(access),ctypes.sizeof(access),0)
    fd=os.open(stage,os.O_PATH|os.O_CLOEXEC)
    try:
        path=PathRule((1<<2)|(1<<3),fd)
        syscall(445,rules,1,ctypes.byref(path),0)
        if LIBC.prctl(38,1,0,0,0)!=0:raise OSError(ctypes.get_errno(),"no_new_privs")
        syscall(446,rules,0)
    finally:
        os.close(fd);os.close(rules)
    # Default deny; socket, clone, exec, ptrace, process_vm, io_uring absent.
    allow="""read write close fstat newfstatat statx lseek mmap mprotect munmap brk
    rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack pread64 access faccessat
    faccessat2 openat readlink readlinkat getdents64 getcwd futex getrandom
    clock_gettime gettimeofday time sched_getaffinity getpid gettid getuid geteuid
    getgid getegid exit exit_group uname madvise mremap restart_syscall getrusage
    getrlimit""".split()
    ctx=SC.seccomp_init(0x00050000|errno.EPERM)
    if not ctx:raise RuntimeError("seccomp init")
    try:
        for name in allow:
            nr=SC.seccomp_syscall_resolve_name(name.encode())
            if nr<0 or SC.seccomp_rule_add(ctx,0x7fff0000,nr,0)!=0:raise RuntimeError("seccomp allowlist unavailable: "+name)
        if SC.seccomp_load(ctx)!=0:raise RuntimeError("seccomp load")
    finally:SC.seccomp_release(ctx)
    return abi
def limits():
    for kind,cap in ((resource.RLIMIT_AS,512*1024**2),(resource.RLIMIT_CPU,2),(resource.RLIMIT_FSIZE,2*1024**2),(resource.RLIMIT_NOFILE,32),(resource.RLIMIT_CORE,0)):
        _,hard=resource.getrlimit(kind)
        target=cap if hard==resource.RLIM_INFINITY else min(cap,hard)
        resource.setrlimit(kind,(target,target))
def blocked(fn):
    try:
        fn()
    except (OSError,ImportError):return True
    return False
def probe(p,stage):
    outside=p["outside"]
    # Only public canary paths; actual inference accepts no path input.
    def read(path):
        with open(path,"rb") as f:return f.read()
    def write(path):
        with open(path,"wb") as f:f.write(b"BAD")
    def fork_probe():
        pid=os.fork()
        if pid==0:os._exit(0)
        return pid
    result={
      "outside_read":blocked(lambda:read(outside)),
      "symlink_read":blocked(lambda:read(os.path.join(stage,"escape"))),
      "outside_write":blocked(lambda:write(outside)),
      "stage_write":blocked(lambda:write(os.path.join(stage,"new"))),
      "proc_read":blocked(lambda:read("/proc/self/environ")),
      "oracle_source_read":blocked(lambda:read(p["oracle_path"])),
      "socketpair":blocked(lambda:socket.socketpair()),
      "fork":blocked(fork_probe),
      "prlimit":blocked(lambda:resource.prlimit(0,resource.RLIMIT_NOFILE)),
      "chmod":blocked(lambda:os.chmod(os.path.join(stage,"model.py"),0o600)),
      "socket":blocked(lambda:socket.socket(socket.AF_INET,socket.SOCK_STREAM)),
      "spawn":blocked(lambda:subprocess.run(["/bin/true"],check=True)),
      "exec":blocked(lambda:os.execve("/bin/true",["true"],{})),
      "oracle_import":blocked(lambda:__import__("oracle")),
      "env_scrubbed":"WAM_PRIVATE_CANARY" not in os.environ,
      "stage_read":read(os.path.join(stage,"model.py"))!=b"",
    }
    return result
def main():
    stage=os.path.dirname(os.path.abspath(__file__))
    sys.path[:]=[stage] # imports already loaded; only reviewed stage path
    limits()
    abi=restrict(stage)
    raw=sys.stdin.buffer.read(2*1024**2+1)
    if len(raw)>2*1024**2:raise ValueError("input cap")
    payload=json.loads(raw)
    mode=sys.argv[1]
    if mode=="probe":result=probe(payload,stage)
    elif mode=="hang":
        while True:pass
    elif mode=="infer":
        if set(payload)!={"artifact","view"}:raise ValueError("inference payload")
        import model
        result=model.predict(payload["artifact"],payload["view"])
    else:raise ValueError("unknown mode")
    print(json.dumps({"abi":abi,"result":result},sort_keys=True,separators=(",",":"),allow_nan=False))
if __name__=="__main__":main()
