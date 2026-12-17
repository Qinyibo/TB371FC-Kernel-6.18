#!/usr/bin/env python3
"""Check exact byte-addressed built-in firmware records in a local ARM64 Image."""
import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("image",type=Path)
p.add_argument("vmlinux",type=Path)
p.add_argument("firmware_dir",type=Path)
p.add_argument("name_lists",nargs="+",type=Path)
p.add_argument("--nm",default="llvm-nm")
a=p.parse_args()
expected={n for path in a.name_lists for n in path.read_text().splitlines() if n}
need={"_text","__start_builtin_fw","__end_builtin_fw"}
syms={}
for line in subprocess.check_output([a.nm,"--defined-only",str(a.vmlinux)],text=True).splitlines():
    t=line.split()
    if len(t)==3 and t[2] in need:
        syms[t[2]]=int(t[0],16)
if set(syms)!=need:
    raise SystemExit("missing kernel firmware table symbols")
im=a.image.read_bytes()
start=syms["__start_builtin_fw"]-syms["_text"]
stop=syms["__end_builtin_fw"]-syms["_text"]
assert im[56:60]==b"ARM\x64" and 0<=start<=stop<=len(im)
assert (stop-start)%24==0 and (stop-start)//24==len(expected)
actual={}
for i in range(start,stop,24):
    name,data,size=struct.unpack_from("<QQQ",im,i)
    n_off=name-syms["_text"]
    d_off=data-syms["_text"]
    assert 0<=n_off<len(im) and size>0 and 0<=d_off<d_off+size<=len(im)
    n=im[n_off:im.index(b"\0",n_off)].decode("ascii")
    assert n in expected and n not in actual
    f=(a.firmware_dir/n).read_bytes()
    assert f==im[d_off:d_off+size], n
    actual[n]={"bytes":size,"sha256":hashlib.sha256(f).hexdigest()}
assert set(actual)==expected
print(json.dumps(actual,sort_keys=True,indent=2))
