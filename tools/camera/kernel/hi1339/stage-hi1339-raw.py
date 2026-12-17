#!/usr/bin/env python3
"""Offline v11 DT-only HI1339 RAW trial, preserving the entire kernel and ramdisk."""
import hashlib, pathlib, re, struct, subprocess, sys, tempfile

def sha(b): return hashlib.sha256(b).hexdigest()
root=pathlib.Path(sys.argv[1])
b=(root/'boot-integrated-v11-hi1339-id.img').read_bytes()
assert sha(b)=='e085751f5e4b10cd566f1e6e9a7cece57ccfea124c110e8ed093d490fc3a4e78'
u=lambda p:struct.unpack_from('<I',b,p)[0]
page=u(36)
align=lambda n:(n+page-1)//page*page
assert page==4096 and u(40)==2 and u(24)==u(1632)==0 and b[:8]==b'ANDROID!'
k=b[page:page+u(8)]
r0=page+align(len(k)); r=b[r0:r0+u(16)]
dt0=r0+align(len(r)); dt=b[dt0:dt0+u(1648)]
assert not any(b[dt0+len(dt):])
def boot_id(tree):
    h=hashlib.sha1()
    for x in (k,r,b'',b'',tree):
        h.update(x); h.update(struct.pack('<I',len(x)))
    return h.digest()
assert b[576:596]==boot_id(dt)
def cmd(*argv): return subprocess.check_output(argv,text=True).strip()
with tempfile.TemporaryDirectory() as td:
    f=pathlib.Path(td)/'front.dtb'; f.write_bytes(dt)
    rd=lambda n,k,t='s':cmd('fdtget','-t',t,str(f),n,k)
    sub=lambda n:cmd('fdtget','-l',str(f),n).splitlines()
    put=lambda n,k,t,*v:cmd('fdtput','-t',t,str(f),n,k,*map(str,v))
    create=lambda n:cmd('fdtput','-c',str(f),n)
    hx=lambda n,k:int(rd(n,k,'x'),16)
    soc='/soc@0'; pin=soc+'/pinctrl@f100000'; cc=soc+'/clock-controller@ad00000'
    c0=soc+'/cci@ac4f000'; c1=soc+'/cci@ac50000'; cam=soc+'/camss@ac6a000'
    pc=soc+'/rsc@18200000/regulators-1'
    assert 'lenovo,tb371fc' in rd('/','compatible').split()
    assert rd(c0,'status')==rd(cc,'status')==rd(cam,'status')=='okay'

    assert rd(c1,'status')=='okay'
    assert 'camera@10' in sub(c0+'/i2c-bus@0')
    n=c1+'/i2c-bus@0/camera@20'
    assert rd(n,'compatible')=='lenovo,tb371fc-hi1339-id' and hx(n,'reg')==32 and not sub(n)
    assert hx(pc+'/ldo2','regulator-min-microvolt')==1100000
    assert hx(pc+'/ldo4','regulator-min-microvolt')==2800000
    dst=cam+'/ports/port@1'
    assert not sub(dst)
    old=cmd('dtc','-q','-I','dtb','-O','dts',str(f))
    nxt=max(int(v,16) for v in re.findall(r'\bphandle = <(0x[0-9a-f]+)>;',old))+1
    put(n,'compatible','s','lenovo,tb371fc-hi1339-raw')
    cmd('fdtput','-d',str(f),n,'lenovo,id-only')
    create(n+'/port'); src=n+'/port/endpoint'; dst+='/endpoint'
    create(src);create(dst)
    put(src,'phandle','x',f'{nxt:x}'); put(dst,'phandle','x',f'{nxt+1:x}')
    put(src,'remote-endpoint','x',f'{nxt+1:x}'); put(dst,'remote-endpoint','x',f'{nxt:x}')
    put(src,'clock-lanes','u',0);put(src,'data-lanes','u',1,2,3,4)
    put(src,'link-frequencies','x','0',f'{624000000:x}')
    put(dst,'clock-lanes','u',7);put(dst,'data-lanes','u',0,1,2,3);put(dst,'bus-type','u',4)
    assert rd(c0+'/i2c-bus@0/camera@10','compatible')=='samsung,s5k4h7'
    assert sub(cam+'/ports/port@0')==['endpoint']
    tree=f.read_bytes()
hdr=bytearray(b[:page]); struct.pack_into('<I',hdr,1648,len(tree)); hdr[576:596]=boot_id(tree)
pad=lambda x:x+b'\0'*(align(len(x))-len(x))
out=bytes(hdr)+pad(k)+pad(r)+tree
assert len(out)<len(b)
out+=b'\0'*(len(b)-len(out))
assert out[page:page+len(k)]==k and out[r0:r0+len(r)]==r
(root/'boot-integrated-v12-hi1339-raw.img').write_bytes(out)
(pathlib.Path(__file__).parent/'v12-hi1339-raw.dtb').write_bytes(tree)
print('FRONT_RAW_TRIAL',sha(out), 'FDT',sha(tree),'KERNEL_RAMDISK_PRESERVED')
