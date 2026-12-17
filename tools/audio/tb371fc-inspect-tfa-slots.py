#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Print TFA9894 PM3_01 device/profile slot fields; never access hardware."""
from pathlib import Path
import sys, struct, zlib, hashlib
FIELDS = {0x2010:'sink0_enable',0x2020:'sink1_enable',0x2183:'TDMSLOTS',0x2204:'TDMSLLN',0x22a4:'TDMSSIZE',
          0x2303:'TDMSPKS',0x2343:'TDMDCS',0x2403:'TDMCSS',0x2443:'TDMVSS',
          0x2483:'TDMCFS',0x24c3:'TDMCF2S'}

def parse(path):
    b = path.read_bytes()
    sz, crc = struct.unpack_from('<II', b, 6)
    ndev, nprof, nlive = struct.unpack_from('<HHH', b, 40)
    print(path.name, 'sha256', hashlib.sha256(b).hexdigest(), 'id/version', repr(b[:6]),
          'size/crc',sz,hex(crc),'payload crc',hex(zlib.crc32(b[14:])), 'counts',ndev,nprof,nlive)
    assert b[:6]==b'PM3_01' and sz==len(b) and ndev==4 and zlib.crc32(b[14:])==crc
    def ref(at):
        tag,=struct.unpack_from('<I',b,at)
        o=tag&0xffffff
        if o>=len(b): raise ValueError((hex(tag),at))
        return tag>>24,o
    def name(at):
        t,o=ref(at)
        assert t==3
        z=b.index(0,o,min(len(b),o+100))
        return b[o:z].decode('ascii')
    def regs(start,n,stop, path_name):
        out=[]
        for i in range(n):
            typ,off=ref(start+4*i)
            if typ in stop:break
            if typ==16:
                v,f=struct.unpack_from('<HH',b,off)
                if f in FIELDS: out.append((FIELDS[f],v))
            elif typ==2:
                r,v,m=struct.unpack_from('<BHH',b,off)
                for f, label in FIELDS.items():
                    s=(f>>4)&15
                    mask=(1<<((f&15)+1))-1
                    covered=(m>>s)&mask
                    if r==f>>8 and covered:
                        out.append((label,(v>>s)&mask,'full' if covered==mask else f'partial 0x{covered:x}'))
        if out: print(' ',path_name,out)
    for d in range(ndev):
        typ,o=ref(46+4*d)
        assert typ==0
        n,bus,addr,func=struct.unpack_from('<BBBB',b,o)
        print('device',hex(addr),'bus',bus,'function',func,'name',name(o+8))
        regs(o+12,n,{1,4,5},'device')
        for i in range(n):
            typ,p=ref(o+12+4*i)
            if typ!=1:continue
            nitem,group,ident=struct.unpack_from('<BBH',b,p)
            assert ident==0x1234 and nitem>0
            regs(p+8,nitem-1,{17},'profile '+name(p+4))
for f in sys.argv[1:]:
    parse(Path(f))
