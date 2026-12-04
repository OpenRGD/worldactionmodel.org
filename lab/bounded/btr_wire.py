"""Private local framing, not a shared API. No filesystem/network capability."""
LIMIT=2*1024**2
def frame(raw):
    if type(raw) is not bytes or not 1<=len(raw)<=LIMIT:raise ValueError("frame length")
    return len(raw).to_bytes(4,"big")+raw
def size(raw):
    if len(raw)!=4:raise ValueError("frame header")
    n=int.from_bytes(raw,"big")
    if not 1<=n<=LIMIT:raise ValueError("frame length")
    return n
def read(stream):
    header=stream.read(4)
    if not header:return None
    n=size(header);raw=stream.read(n)
    if len(raw)!=n:raise ValueError("truncated frame")
    return raw
