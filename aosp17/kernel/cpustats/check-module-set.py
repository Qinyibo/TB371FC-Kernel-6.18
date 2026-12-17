#!/usr/bin/env python3
"""Validate the real deployed module closure against a candidate vmlinux."""
import argparse
from pathlib import Path
import subprocess as sp
import hashlib
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('baseline',type=Path)
p.add_argument('candidate',type=Path)
p.add_argument('ramdisk',type=Path)
p.add_argument('vendor',type=Path)
p.add_argument('upper',type=Path)
a=p.parse_args()
def read(*cmd):
    return sp.check_output(cmd, text=True).strip()
def kernel(d):
    return {w[1]:int(w[0],16) for s in (d/'Module.symvers').read_text().splitlines()
            if (w:=s.split())[2]=='vmlinux'}
def symbols(opt,m):
    return {sym:int(crc,16) for crc,sym in
            (s.split() for s in read('modprobe',opt,m).splitlines())}

base=kernel(a.baseline)
have=kernel(a.candidate)
bad={k for k,v in base.items() if have.get(k)!=v}
print('kernel exports',len(base),len(have),'missing or changed',len(bad), sorted(bad)[:15])
if not base or bad:
    sys.exit('kernel exports are incompatible')
release=(a.candidate/'include/config/kernel.release').read_text().strip()
magic=release+' SMP preempt mod_unload modversions aarch64'
packages=[]
for name,tree in [('boot',a.ramdisk),('vendor',a.vendor),('upper',a.upper)]:
    active=0
    legacy=0
    for m in sorted(tree.rglob('*.ko')):
        v=read('modinfo','-F','vermagic',m)
        sha=hashlib.sha256(m.read_bytes()).hexdigest()
        label=f'{name}/{m.relative_to(tree)}'
        if v==magic:
            packages.append((label,m))
            active+=1
        elif name=='vendor' and v=='4.19.231-perf+ SMP preempt mod_unload modversions aarch64':
            legacy+=1
        else:
            sys.exit(f'unexpected vermagic {label}: {v}')
        print('FILE',sha,label,v)
    print('GROUP',name,active,'legacy not loadable',legacy)
    if not active:
        sys.exit('missing module set '+name)
# Only the packaged .ko files provide non-built-in exports.
for name,m in packages:
    if '__ksymtab' in read('llvm-readelf','-SW',m):
        for sym,crc in symbols('--show-exports',m).items():
            if have.setdefault(sym,crc)!=crc:
                sys.exit(f'conflicting providers {name} {sym}')
errors=0
checked=0
for name,m in packages:
    imports=symbols('--show-modversions',m)
    if 'module_layout' not in imports:
        sys.exit(f'missing module_layout {name}')
    for s,v in imports.items():
        checked+=1
        if have.get(s)!=v or not v:
            print('FAIL',name,s,hex(v),have.get(s))
            errors+=1
print('modules',len(packages),'checked',checked,'errors',errors)
sys.exit(bool(errors))
