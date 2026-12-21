from pathlib import Path
import tempfile,hashlib,shutil,subprocess as sp,zlib,struct,sys,os,json,stat
W=Path(__file__).resolve().parent
E=Path('/mnt/e/TB371FC-Repair-1219')
R=E/'live-1221-01a2965a-r6'
D=E/'live-1221-01a2965a-w08'/sys.argv[1]
P=E/'build-01a291a2-r2'
K=R/'ab30-dither-gc-pack'
N=Path('/root/ack-net.A9YKhA/build/out')
assert sys.flags.optimize==0
sys.path[:0]=[str(P),str(W.parent/'ack')]
from tree import read_tree
from boot_read import parse,cpio,sha
from boot_pack import repack,unpack,gzip9,ungz
import elf64 as elf
from delivery_check import exported,read_kernel
def h(f):return sha(f.read_bytes())
def js(f):return json.loads(f.read_text())
def save(name,b):
    p=D/name
    if not p.exists():
        with p.open('xb')as o:o.write(b)
    assert p.read_bytes()==b
def savejson(name,data):save(name,json.dumps(data,indent=2,sort_keys=True).encode()+b'\n')
base=K/'boot-ab30-dither-gc-01.img'
baseSha='df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594'
manifest=js(K/'manifest.json')
assert h(base)==baseSha==manifest['sha256']
orig=base.read_bytes(); obj=parse(orig)
assert h(N/'.config')==manifest['config']=='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
assert h(N/'Module.symvers')==manifest['symvers']=='a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70'
assert obj['kernel']==(R/'k-stack/ab30_dither_gc/Image.gz').read_bytes()
assert sha(obj['kernel'])==manifest['kernelSHA'] and sha(obj['dtb'])==manifest['dtb']
assert sha(obj['ramdisk'])==manifest['ramdisk']
assert (D/'rc').read_text().strip()=='0'
for gate in ['WR01_EXACT','REVERSED_AND_REPEATED']:assert gate in (D/'graph.log').read_text().splitlines()
old=ungz(obj['ramdisk']); assert repack(old,{})==old and gzip9(old)==obj['ramdisk']
name='lib/modules/ath11k.ko'
items={a:v for a,f,v,*_ in cpio(old)}
assert len(items)==196 and items[name]==(D/'control.ko').read_bytes()==(D/'reverse.ko').read_bytes()
assert sha(items[name])=='8b9764993c71ea06d2af9ef87feb073e994e682fbc7f1b19046e7a625dfe3532'
new=(D/'candidate.ko').read_bytes()
assert new!=(D/'control.ko').read_bytes() and new==(D/'repeat.ko').read_bytes()
raw=repack(old,{name:new})
rows=list(cpio(raw)); assert len(rows)==196
for (p,f,v,*_),(p2,f2,v2,*_) in zip(cpio(old),rows):
    assert p==p2 and f[:6]+f[7:]==f2[:6]+f2[7:] and v2==(new if p==name else v)
encoded=gzip9(raw)
assert ungz(encoded)==raw
dtc=N/'scripts/dtc/dtc'
tree=obj['dtb'];wifi='/soc@0/pcie@1c00000/pcie@0/wifi@0'
def dt(data,s,t):
    return sp.check_output([dtc,'-qq','-I',s,'-O',t,'-'],input=data)
dts=dt(tree,'dtb','dts')
assert dt(dts,'dts','dtb')==tree
fragment=(W/'wifi-wakeup.dtsi').read_bytes()
target=dt(dts+b'\n'+fragment,'dts','dtb')
assert target==dt(dts+b'\n'+fragment,'dts','dtb')
tt=read_tree(tree)
assert 'wakeup-source' not in tt[wifi] and tt[wifi]['compatible']==b'pci17cb,1101\0'
tt[wifi]['wakeup-source']=b''
assert tt==read_tree(target)
def memres(data):
    x=struct.unpack('>10I',data[:40]);return (x[0],x[5:8],data[x[4]:x[2]])
assert memres(target)==memres(tree)
save('wifi-wakeup.dtsi',fragment);save('board-wake.dtb',target)
save('0002-wakeup-source-binding.patch',(W/'0002-wakeup-source-binding.patch').read_bytes())
print('WR01 reference and K2 exact, DTB only wakeup-source, 196 members only ath11k changed',flush=True)
with tempfile.TemporaryDirectory(dir='/var/tmp')as td:
    t=Path(td);savecwd=Path.cwd()
    (t/'out').symlink_to(N,target_is_directory=True);(t/'original').mkdir()
    (t/'original/kernel').write_bytes(obj['kernel'])
    try:
        os.chdir(t); live,extra=read_kernel()
    finally:os.chdir(savecwd)
    providers={n:x[0]for n,x in live.items()}
    ref=js(R/'gc-pack/modules.json')
    modules={Path(k).name:v for k,f,v,*_ in rows if k.endswith('.ko')}
    order=items['lib/modules/modules.load'].decode().splitlines()
    assert len(modules)==len(order)==106 and set(order)==set(modules) and sha(items['lib/modules/modules.load'])==manifest['moduleOrder']
    vm=sorted((W.parent/'ack/vendor-modules').glob('*.ko'))
    assert len(vm)==15
    for file in vm:modules[file.name]=file.read_bytes()
    assert len(modules)==121 and set(modules)==set(ref)
    candidate=elf.sections(D/'candidate.ko');control=elf.sections(D/'control.ko')
    assert elf.modinfo(candidate)==elf.modinfo(control)
    assert exported(D/'candidate.ko',candidate)==exported(D/'control.ko',control)
    added=elf.imports(candidate)-elf.imports(control)
    assert added=={'device_property_read_bool'} and not elf.imports(control)-elf.imports(candidate)
    assert live['device_property_read_bool'][1]=='' and live['device_property_read_bool'][0]==0xa76437ce
    needs=[]; seen=set();inventory={}
    for fname in order+[f.name for f in vm]:
        b=modules[fname];f=t/fname;f.write_bytes(b)
        original=ref[fname]
        if fname!='ath11k.ko':assert original['sha256']==sha(b)
        sec=elf.sections(f); ids=elf.bid(sec)
        if fname!='ath11k.ko':assert ids==original['buildId']
        meta=elf.modinfo(sec);ver=elf.versions(sec); exports=exported(f,sec)
        assert ('vermagic='+original['vermagic']) in meta and len(ids)==40 and ver
        assert len(exports)==original['exportCount']
        assert set(ver)==elf.imports(sec)|{'module_layout'},fname
        for sym,c in exports.items():
            assert sym not in providers
            providers[sym]=c
        needs.extend((fname,n,c)for n,c in ver.items())
        deps=[z.replace('-','_') for m in meta if m.startswith('depends=') for z in m[8:].split(',') if z]
        if fname in order:assert set(deps)<=seen
        seen.add(original['name'])
        inventory[fname]=dict(original,checks=len(ver),sha256=sha(b),buildId=ids)
    for f,sym,c in needs:assert providers.get(sym)==c,(f,sym)
    assert len(needs)==6904
    print('PASS',len(needs),'CRC, 106+15, one new verified kernel import, exports/DTB/firmware/order verified',flush=True)
    savejson('modules.json',inventory)
    options=unpack(base,t/'original-img')
    def pack(bootname,ramdisk,dtb):
        opts=options.copy()
        for key,b in [('ramdisk',ramdisk),('dtb',dtb)]:
            path=t/(bootname+'.'+key);path.write_bytes(b)
            opts[opts.index('--'+key)+1]=str(path)
        file=t/(bootname+'.img')
        sp.run([sys.executable,'-B',P/'host/mkbootimg.py',*opts,'-o',file],check=True)
        bs=file.read_bytes()
        assert len(bs)<=100663296 and len(bs)%4096==0
        assert parse(bs)==dict(obj,ramdisk=ramdisk,dtb=dtb)
        assert bs[:16]+bs[20:576]+bs[596:1648]+bs[1652:4096]==orig[:16]+orig[20:576]+orig[596:1648]+orig[1652:4096]
        unpack(file,t/bootname)
        for key,value in [('kernel',obj['kernel']),('ramdisk',ramdisk),('dtb',dtb)]:assert (t/bootname/key).read_bytes()==value,key
        return bs
    assert pack('empty',obj['ramdisk'],tree)==orig
    bs=pack('first',encoded,target)
    assert bs==pack('repeat',gzip9(raw),target)
    out='boot-K2-'+D.name.upper()+'-'+sha(bs)[:8]+'.img'
    save(out,bs)
    savejson('manifest.json',dict(version=2,file=out,bytes=len(bs),sha256=sha(bs),base=baseSha,config=manifest['config'],kernel=manifest['kernelSHA'],kernelID=manifest['buildID'],dtb=sha(target),ramdisk=sha(encoded),ath11k=inventory['ath11k.ko'],modules=h(D/'modules.json'),crcCount=len(needs),vendorModules=15,bootModules=106,emptyRoundTrip=True,repeat=True,patch=h(D/'0001-ath11k-wake.patch')))
    print('PACK_DONE',out,len(bs),sha(bs),inventory['ath11k.ko']['buildId'])
