#!/usr/bin/env python3
"""Offline v10 DT-only HI1339 ID trial, preserving the entire kernel and ramdisk."""
import hashlib, pathlib, re, struct, subprocess, sys, tempfile

def sha(b): return hashlib.sha256(b).hexdigest()
root=pathlib.Path(sys.argv[1])
b=(root/'boot-integrated-v10.img').read_bytes()
assert sha(b)=='7c590153f7bf149bc44d4d5f05cb81c7a1a681c45f385a19f9f9e106c6bbf7c7'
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
    assert rd(c1,'status')=='disabled' and 'camera@10' in sub(c0+'/i2c-bus@0')
    assert rd(pc,'qcom,pmic-id')=='c' and rd(pc,'compatible')=='qcom,pm8150l-rpmh-regulators'
    assert hx(pc,'vdd-l2-l3-supply')==hx(pc+'/smps8','phandle')
    assert hx(pc,'vdd-l4-l5-l6-supply')==hx(pc+'/bob','phandle')
    assert not {'ldo2','ldo4'}.intersection(sub(pc))
    assert hx(pc+'/ldo5','regulator-min-microvolt')==hx(pc+'/ldo5','regulator-max-microvolt')==1800000
    reserved=[int(w,16) for w in rd(pin,'gpio-reserved-ranges','x').split()]
    assert not any(n<=g<n+w for n,w in zip(reserved[::2],reserved[1::2]) for g in (92,95))
    old=cmd('dtc','-q','-I','dtb','-O','dts',str(f))
    nxt=max(int(v,16) for v in re.findall(r'\bphandle = <(0x[0-9a-f]+)>;',old))+1
    def handle(n):
        global nxt
        v=f'{nxt:x}'; nxt+=1
        put(n,'phandle','x',v)
        return v
    def add_rail(name,label,value):
        n=pc+'/'+name
        create(n)
        put(n,'regulator-name','s',label)
        for limit in ('min','max'): put(n,f'regulator-{limit}-microvolt','u',value)
        return handle(n)
    io=f"{hx(pc+'/ldo5','phandle'):x}"
    av=add_rail('ldo4','tb371fc_front_ana',2800000)
    dv=add_rail('ldo2','tb371fc_front_dig',1100000)
    state=pin+'/tb371fc-front-id-state'; create(state); sh=handle(state)
    for name,gpio,func,ma,bias in [('reset-pins','gpio92','gpio',2,'bias-pull-down'),('mclk-pins','gpio95','cam_mclk',16,'bias-disable')]:
        n=state+'/'+name;create(n);put(n,'pins','s',gpio);put(n,'function','s',func)
        put(n,'drive-strength','u',ma);cmd('fdtput',str(f),n,bias)
    bus=c1+'/i2c-bus@0'; assert not sub(bus)
    n=bus+'/camera@20';create(n)
    put(n,'compatible','s','lenovo,tb371fc-hi1339-id')
    put(n,'reg','u',32);cmd('fdtput',str(f),n,'lenovo,id-only')
    for key in ('clocks','assigned-clocks'):put(n,key,'x',f"{hx(cc,'phandle'):x}",'4b')
    put(n,'assigned-clock-rates','u',24000000)
    put(n,'reset-gpios','x',f"{hx(pin,'phandle'):x}",'5c','1')
    put(n,'pinctrl-names','s','default'); put(n,'pinctrl-0','x',sh)
    for key,v in [('vddio',io),('vdda',av),('vddd',dv)]:put(n,key+'-supply','x',v)
    put(c1+'/i2c-bus@1','status','s','disabled')
    assert rd(c1,'status')=='disabled'  # never touch CCI1 during boot
    assert sub(n)==[] and rd(cam,'status')=='okay'
    tree=f.read_bytes()
hdr=bytearray(b[:page]); struct.pack_into('<I',hdr,1648,len(tree)); hdr[576:596]=boot_id(tree)
pad=lambda x:x+b'\0'*(align(len(x))-len(x))
out=bytes(hdr)+pad(k)+pad(r)+tree
assert len(out)<len(b)
out+=b'\0'*(len(b)-len(out))
assert out[page:page+len(k)]==k and out[r0:r0+len(r)]==r
(root/'boot-integrated-v11b-front-dormant.img').write_bytes(out)
(pathlib.Path(__file__).parent/'v11b-front-dormant.dtb').write_bytes(tree)
print('FRONT_DORMANT_OFFLINE_ONLY',sha(out), 'FDT',sha(tree),'KERNEL_RAMDISK_PRESERVED')
