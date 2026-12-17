#!/usr/bin/env python3
"""Pinned boot-v2 ramdisk replacement. Host files only; no device access."""
import hashlib, struct, sys
from pathlib import Path
P = 4096
SIZE = 100663296
SHA = "ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112"
def align(n): return (n + P - 1) & -P
def digest(k,r,d):
    s=hashlib.sha1(usedforsecurity=False)
    for b in (k,r,b"",b"",d):
        s.update(b)
        s.update(struct.pack("<I",len(b)))
    return s.digest().ljust(32,b"\0")
def split(b):
    if len(b)!=SIZE or b[:8]!=b"ANDROID!" or struct.unpack_from("<II",b,36)!=(P,2):
        raise ValueError("not expected boot-v2")
    if struct.unpack_from("<I",b,24)!=(0,) or struct.unpack_from("<IQI",b,1632)!=(0,0,1660):
        raise ValueError("unexpected second stage or recovery DTBO")
    parts=[]
    pos=P
    for field in (8,16,1648):
        n,=struct.unpack_from("<I",b,field)
        if not n or pos+align(n)>len(b): raise ValueError("bad payload length")
        parts.append(b[pos:pos+n])
        pos+=align(n)
    if any(b[pos:]) or b[576:608]!=digest(*parts): raise ValueError("bad ID or partition tail")
    return b[:P],*parts
def main():
    src,rd,out=map(Path,sys.argv[1:])
    b=src.read_bytes()
    if hashlib.sha256(b).hexdigest()!=SHA: raise ValueError("expected exact verified 281")
    h,k,_,d=split(b)
    r=rd.read_bytes()
    if r[:2]!=b"\x1f\x8b": raise ValueError("ramdisk not gzip")
    nh=bytearray(h)
    struct.pack_into("<I",nh,16,len(r))
    nh[576:608]=digest(k,r,d)
    new=bytes(nh)+b"".join(p.ljust(align(len(p)),b"\0") for p in (k,r,d))
    if len(new)>SIZE: raise ValueError("would exceed boot_a")
    with out.open("xb") as f: f.write(new.ljust(SIZE,b"\0"))
    match=out.read_bytes()
    if split(match)!=(bytes(nh),k,r,d): raise ValueError("output readback mismatch")
    if h[:16]!=nh[:16] or h[20:576]!=nh[20:576] or h[608:]!=nh[608:]: raise ValueError("other boot header fields changed")
    print(hashlib.sha256(match).hexdigest(),out.name)
if __name__=="__main__": main()
