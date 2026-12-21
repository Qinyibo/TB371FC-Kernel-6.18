"""Offline v2 construction. Reads ROLE03B and checked components. No device or partition operations."""
from pathlib import Path
import argparse,sys,subprocess as sp,struct,os,tempfile,json,zlib,gzip,hashlib,re,shutil
from tree import read_tree
cli=argparse.ArgumentParser()
cli.add_argument('--project',type=Path,required=True)
cli.add_argument('--proof',type=Path,required=True)
cli.add_argument('--vendor-modules',type=Path,required=True)
cli.add_argument('--output',type=Path,required=True)
args=cli.parse_args()
P=args.project/'build-01a291a2-r2'
old=args.project/'live-01a293b9-r4/role03b'
base=old/'ROLE03B-a9b5dd84.img'
B=args.proof/'build'
D=args.output
D.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(P))
from boot_read import chk,sha,parse,cpio,pad
from boot_pack import unpack
import elf64 as el
from delivery_check import exported
manifest=json.loads((old/'manifest.json').read_text(encoding='utf-8-sig'))
active=json.loads((args.proof/'live.json').read_text(encoding='utf8'))
def h(p):return sha(p.read_bytes())
def require(p,expected):chk(h(p)==expected,'mismatch: '+p.name)
def checkin(x):print('PASS '+x,flush=True)
def same(a,b,key):chk(a==b,key)
require(base,'a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7')
orig=base.read_bytes()
same(len(orig),31666176,'size')
oldparts=parse(orig)
require(B/'control/Image.gz',manifest['kernel'])
same((B/'control/Image.gz').read_bytes(),oldparts['kernel'],'control kernel')
same(sha(oldparts['dtb']),manifest['dtb'],'dtb')
same(sha(oldparts['ramdisk']),'a3f06252f354e53b2bd198c12521c79709c91d9236ac11dc024b96300a03b133','ramdisk')
panel='/soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0'
same(read_tree(oldparts['dtb'])[panel]['compatible'].decode().rstrip('\0').split('\0'),active['panelCompatible'],'DT panel')
cfg=(B/'.config').read_bytes()
same(sha(cfg),active['kernelConfigSHA'],'live config')
same(sha(cfg),manifest['config'],'config')
sym=(B/'Module.symvers').read_bytes()
same(sha(sym),manifest['symvers'],'symbol table')
same((B/'rc').read_text().strip(),'0','build return code')
log=(B/'graph.log').read_text()
for gate in ['CONTROL_EXACT','AB30_BUILT','REVERSE_EXACT','REPEAT_EXACT','KERNEL_GRAPH_DONE']:
    chk(gate in log.splitlines(),gate)
def bid(t):
    return (B/t/'build-id').read_text().strip().split()[-1]
same(active['kernelBuildID'],bid('control'),'kernel control id')
same(bid('reverse'),bid('control'),'rollback build')

same(bid('repeat'),bid('ab30'),'duplicate build')
chk(bid('ab30')!=bid('control'),'new build ID required')
def expand(name):
    p=B/name/'Image.gz'
    b=gzip.decompress(p.read_bytes())
    chk(b[56:60]==b'ARM\x64','arm64 image')
    same(zlib.decompress(b.split(b'IKCFG_ST',1)[1],31),cfg,'config '+name)
    chk(bytes.fromhex(bid(name)) in b,'missing kernel build id '+name)
    chk(b'Linux version 6.18.65-tb371fc-android16-firststage ' in b,'release')
    return b
assert (B/'ab30/catalog.txt').read_text().count('41423330')==2 and '41423330' not in (B/'control/catalog.txt').read_text()
a=expand('control');b=expand('ab30')
same(sha(a),'999f24c8314b1eae4907b9285cd9e67146950ac2e509ade1a5b1a03799993ebc','uncompressed control')
require(B/'ab30/Image.gz','b288453863e3800dae323809c2971d9a3e55c78fdf7bfed949005287cc4769cf')
checkin('ACK control, repeat, reverse, matched embedded config, Build IDs, DTB, compressed and raw Image')
raw=gzip.decompress(oldparts['ramdisk'])
files={n:x for n,f,x,*_ in cpio(raw)}
same(len(files),196,'ramdisk members')
modules={Path(k).name:v for k,v in files.items() if k.endswith('.ko')}
order=files['lib/modules/modules.load'].decode().splitlines()
same(len(modules),106,'boot modules')
same(len(order),106,'load count')
same(set(order),set(modules),'modules.load names')
index={f:i for i,f in enumerate(order)}
chk(index['typec.ko']<index['tcpm.ko']<index['qcom_pmic_tcpm.ko'],'TCPM load order')
same(sha(modules['tcpm.ko']),manifest['module'],'fixed tcpm')
for t in ['control','ab30']:same((B/t/'tcpm.ko').read_bytes(),modules['tcpm.ko'],'tcpm '+t)
vmods=sorted(args.vendor_modules.glob('*.ko'))
same(len(vmods),15,'vendor modules')
same({f.name:h(f) for f in vmods},active['vendorModules'],'live vendor SHA')
manifest_out={'base':{'file':base.name,'sha256':sha(orig),'bytes':len(orig)},'buildID':{'control':bid('control'),'ab30':bid('ab30')},
    'delta':'Kernel Image.gz only, v2 kernel size and boot ID recomputed. No ramdisk, DTB or module change.',
    'controlKernel':manifest['kernel'],'patchedKernel':h(B/'ab30/Image.gz'),'controlRaw':sha(a),'patchedRaw':sha(b),
    'ramdisk':sha(oldparts['ramdisk']),'dtb':sha(oldparts['dtb']),'config':sha(cfg),'symvers':sha(sym),
    'ramdiskMembers':len(files),'bootModules':len(modules),'vendorModules':len(vmods),
    'moduleOrder':sha(files['lib/modules/modules.load']),'moduleDependencies':sha(files['lib/modules/modules.dep']),
    'firmware':{n:sha(x) for n,x in files.items() if n.startswith('lib/firmware/') and x},
    'patches':json.loads((args.proof/'patch-check.json').read_text())['chain'],
    'bootHeaderVersion':2,'pageSize':4096,'slotCapacity':100663296,'liveFlash':'NOT_AUTHORIZED_NOT_PERFORMED',
    'mkbootimg':h(P/'host/mkbootimg.py'),'unpack_bootimg':h(P/'host/unpack_bootimg.py')}
providers={t[1]:int(t[0],16) for line in sym.decode().splitlines() if (t:=line.split('\t'))[2]=='vmlinux'}
needs=[];info={};ids={};dep_rows=[]
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as td:
    temp=Path(td)
    for n,x in modules.items():(temp/n).write_bytes(x)
    for f in [temp/n for n in order]+vmods:
        secs=el.sections(f);versions=el.versions(secs)
        mod=el.modinfo(secs)
        mid=el.bid(secs)
        chk(len(mid)==40 and versions,'module '+f.name)
        vermagic=next(j.split('=',1)[1] for j in mod if j.startswith('vermagic='))
        chk(vermagic.startswith('6.18.65-tb371fc-android16-firststage '),f.name+' vermagic')
        exports=exported(f,secs)
        for name,val in exports.items():
            chk(name not in providers,'duplicate provider '+name)
            providers[name]=val
        needs.extend((f.name,name,val) for name,val in versions.items())
        key=next((i.split('=',1)[1] for i in mod if i.startswith('name=')),f.stem.replace('-','_'))
        chk(key not in ids,'duplicate name '+key)
        ids[key]=f.name
        deps=next((j.split('=',1)[1].split(',') for j in mod if j.startswith('depends=')),[])
        info[f.name]={'name':key,'sha256':h(f),'buildId':mid,'checks':len(versions),'exportCount':len(exports),'vermagic':vermagic,'depends':[x for x in deps if x],'loadIndex':index.get(f.name)}
        if key in active['runningModules']:same(mid,active['runningModules'][key],'running '+key)
    for key in active['runningModules']:chk(key in ids,'selected live module '+key)
    for n,k,v in needs:same(providers.get(k),v,n+' '+k)
    same(len(needs),6903,'CRC count')
    for n in order:
        for dep in info[n]['depends']:
            depname=ids.get(dep.replace('-','_'))
            if depname is None or depname not in index or index[depname]>=index[n]:
                dep_rows.append((n,dep,depname))
    same(len(dep_rows),0,'unexpected boot dependency ordering '+repr(dep_rows[:6]))
    manifest_out.update(crcCount=len(needs),liveModuleIDs=active['runningModules'],
        tcpm=info['tcpm.ko'],panel=info['panel-novatek-nt36523.ko'],moduleManifestSHA=sha(json.dumps(info,indent=2,sort_keys=True).encode()+b'\n'))
    checkin('106 boot + 15 exact live vendor, 6903 symbol CRCs, IDs, vermagic, dependency order, firmware')
    opts=unpack(base,temp/'input')
    for k in ('kernel','ramdisk','dtb'):same((temp/'input'/k).read_bytes(),oldparts[k],'original unpack '+k)
    def build(tag,kpath):
        options=list(opts)
        options[options.index('--kernel')+1]=str(kpath)
        p=temp/(tag+'.img')
        sp.run([sys.executable,'-B',P/'host/mkbootimg.py',*options,'--output',p],check=True)
        payload=p.read_bytes()
        chk(len(payload)<=100663296 and len(payload)%4096==0,'slot cap/alignment')
        parts=parse(payload)
        same(parts['kernel'],kpath.read_bytes(),'kernel payload')
        for key in ('ramdisk','dtb','second','recovery_dtbo'):same(parts[key],oldparts[key],'untouched '+key)
        same(payload[:8]+payload[12:576]+payload[596:4096],orig[:8]+orig[12:576]+orig[596:4096],'header metadata')
        unpack(p,temp/tag)
        for k in ('kernel','ramdisk','dtb'):same((temp/tag/k).read_bytes(),parts[k],'independent unpack '+k)
        return payload
    same(build('roundtrip',B/'control/Image.gz'),orig,'empty roundtrip')
    checkin('empty v2 round-trip byte-identical to ROLE03B')
    img=build('first',B/'ab30/Image.gz')
    same(build('repeat',B/'ab30/Image.gz'),img,'deterministic pack')
    chk(img!=orig,'identical result')
    offsets=[i for i in range(4096) if orig[i]!=img[i]]
    manifest_out.update(file='boot-ab30-01.img',sha256=sha(img),bytes=len(img),
        changedHeaderByteOffsets=offsets,roundTrip=True,duplicatePack=True,
        oldKernelLength=len(oldparts['kernel']),newKernelLength=(B/'ab30/Image.gz').stat().st_size)
    for name,payload in [('modules.json',json.dumps(info,indent=2,sort_keys=True).encode()+b'\n'),
                         ('manifest.json',json.dumps(manifest_out,indent=2).encode()+b'\n'),
                         ('boot-ab30-01.img',img)]:
        f=D/name
        if f.exists():same(f.read_bytes(),payload,'refuse overwrite '+name)
        else:
            with f.open('xb') as out:out.write(payload)
        same(h(f),sha(payload),'save '+name)
    print('PACK_VERIFIED',len(img),sha(img),offsets)
