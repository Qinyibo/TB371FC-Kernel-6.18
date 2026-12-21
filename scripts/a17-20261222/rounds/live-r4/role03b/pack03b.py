"""Repack only the TCPM module of the verified ROLE03 image. No device I/O."""
import sys,tempfile,struct,subprocess as sp,json,zlib,re
from pathlib import Path
R,B,G,A=map(Path,sys.argv[1:])
P=R/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from boot_read import chk,parse,cpio,sha
from boot_pack import gzip9,ungz,repack,unpack
import elf64 as el
from delivery_check import exported
base=R/'live-01a293b9-r4/role03/ROLE03-97b50ce6.img'
orig=base.read_bytes()
chk(sha(orig)=='97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40' and len(orig)==31670272,'base')
a=parse(orig)
chk(sha(a['dtb'])=='4f6958cfef113d16310ff01191e912fa6472f880b164a88f3df8b3079d87bc69','dtb')
chk(a['kernel']==(B/'out/arch/arm64/boot/Image.gz').read_bytes(),'kernel')
im=zlib.decompress(a['kernel'],31)
chk(sha(im)=='999f24c8314b1eae4907b9285cd9e67146950ac2e509ade1a5b1a03799993ebc','image')
cfg=zlib.decompress(im.split(b'IKCFG_ST',1)[1],31)
chk(cfg==(B/'out/.config').read_bytes() and sha(cfg)=='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3','config')
sm=(G/'Module.symvers').read_bytes()
chk(sha(sm)=='a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70','symbols')
old=ungz(a['ramdisk'])
chk(repack(old,{})==old and gzip9(old)==a['ramdisk'],'empty cpio')
name='lib/modules/tcpm.ko'
candidate=(G/'new.ko').read_bytes()
chk(sha(candidate)=='7dfb028088f8787a8ceb2390f3da3f20485efb68a2ca43a7ec878c56b39a317b','new module')
payload={name:candidate}
rd=repack(old,payload)
def members(data):
 return [(n,f[:6]+f[7:],x if n!=name else b'') for n,f,x,*_ in cpio(data)]
chk(members(rd)==members(old) and len(members(rd))==196,'member metadata, order, firmware or non-target bytes changed')
before={n:x for n,f,x,*_ in cpio(old)}
after={n:x for n,f,x,*_ in cpio(rd)}
chk([n for n in before if before[n]!=after[n]]==[name],'ramdisk delta')
chk(sha(before[name])=='f06098d9da76463c6fa3dc7a63f5724b150d9bcd6f91bb03caae7798bbc54834','old module')
boot={n:x for n,x in after.items() if n.endswith('.ko')}
chk(len(boot)==106 and after[name]==candidate,'module count')
order=after['lib/modules/modules.load'].decode().splitlines()
idx={Path(line).name:i for i,line in enumerate(order)}
chk(idx['typec.ko']<idx['tcpm.ko']<idx['qcom_pmic_tcpm.ko'],'load order')
print('PASS v2 image, config, DTB, 196 members, load order, firmware. Only',name,'changed.')
vendor=sorted(Path('/root/ug35-r2/staging/lib/modules').glob('*.ko'))
live={fn:h for h,fn in re.findall(r'^([a-f0-9]{64})  ([a-zA-Z0-9_.-]+\.ko)\s*$',(A.parent/'role03/pre-vendor.log').read_text(encoding='utf-8-sig'),re.M)}
chk(len(live)==15 and live=={p.name:sha(p.read_bytes()) for p in vendor},'all vendor modules must match live PHOTO25')
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 src=d/'base-tcpm.ko';src.write_bytes(before[name])
 k=G/'new.ko'
 b1,b2=el.sections(src),el.sections(k)
 chk(el.bid(b1)=='004854c2a0a82308ffac9bbb236a74aaca1c14fe' and el.bid(b2)=='480161bf5934e429c36a32caeffb575abcfb5a4a','build id')
 chk(el.modinfo(b1)==el.modinfo(b2),'metadata')
 chk(el.imports(b1)|{'usb_role_switch_get_role'}==el.imports(b2) and {**el.versions(b1),'usb_role_switch_get_role':0xff42c374}==el.versions(b2) and exported(src,b1)==exported(k,b2),'ABI delta')
 print('PASS AArch64, build IDs, modinfo, dependency list and imported/exported symbol CRCs')
 providers={t[1]:int(t[0],16) for line in sm.decode().splitlines() if (t:=line.split('\t'))[2]=='vmlinux'}
 req=[];mods=[]
 for n,x in boot.items():
  f=d/Path(n).name
  chk(not f.exists(),'duplicate module')
  f.write_bytes(x);mods.append(f)
 for f in mods+vendor:
  secs=el.sections(f);vv=el.versions(secs)
  chk(vv and len(el.bid(secs))==40,f.name+' missing CRC/build ID')
  for sym,val in exported(f,secs).items():
   chk(sym not in providers,'duplicate '+sym)
   providers[sym]=val
  req.extend((f.name,sym,v) for sym,v in vv.items())
 for fn,s,v in req:chk(v==providers.get(s),fn+' '+s)
 print('PASS 106 boot + 15 live PHOTO25, CRC checks',len(req))
 args=unpack(base,d/'source')
 def make(tag,raw):
  opts=args.copy()
  ram=d/(tag+'.gz');ram.write_bytes(gzip9(raw))
  opts[opts.index('--ramdisk')+1]=str(ram)
  path=d/(tag+'.img')
  sp.run([sys.executable,'-B',P/'host/mkbootimg.py',*opts,'-o',path],check=True)
  img=path.read_bytes();p=parse(img)
  chk(len(img)<=100663296 and not len(img)%4096,'layout')
  chk(img[:16]==orig[:16] and img[20:576]==orig[20:576] and img[596:4096]==orig[596:4096],'header')
  chk(p['kernel']==a['kernel'] and p['dtb']==a['dtb'] and ungz(p['ramdisk'])==raw,'parts')
  unpack(path,d/tag)
  for n in ('kernel','ramdisk','dtb'):chk((d/tag/n).read_bytes()==p[n],'unpack '+n)
  return img
 chk(make('noop',old)==orig,'noop')
 out=make('run1',rd)
 chk(make('run2',repack(old,payload))==out,'nondeterministic')
 print('PASS identical no-op, repeated pack and separate unpack identical')
 fname='ROLE03B-'+sha(out)[:8]+'.img'
 dst=A/fname
 if not dst.exists():
  with dst.open('xb') as f:f.write(out)
 chk(dst.read_bytes()==out,'on disk')
 info=dict(file=fname,size=len(out),sha256=sha(out),base=sha(orig),base_size=len(orig),dtb=sha(a['dtb']),kernel=sha(a['kernel']),config=sha(cfg),symvers=sha(sm),crc_count=len(req),delta=name,module=sha(candidate),new_id=el.bid(b2),old_id=el.bid(b1),patches={p.name:sha(p.read_bytes()) for p in sorted(A.glob('000*.patch'))})
 j=A/'manifest.json'
 if j.exists():chk(json.loads(j.read_text())==info,'conflict')
 else:j.write_text(json.dumps(info,indent=2)+'\n')
 print(fname,len(out),sha(out))
