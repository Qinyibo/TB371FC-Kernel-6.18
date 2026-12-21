"""Produce a repeatable boot payload with only the kernel and the two role owners replaced."""
from pathlib import Path
import json,subprocess as sp,tempfile,zlib,sys
Q=Path(__file__).resolve().parent
P=Q.parent/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from boot_read import parse,sha,cpio,chk
from boot_pack import unpack,ungz,repack,gzip9
import elf64 as el
b0=Q/'NET35-61f23819.img'
orig=b0.read_bytes()
chk(sha(orig)=='61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce' and len(orig)==31662080,'base')
a=parse(orig)
chk(sha(a['dtb'])=='9d059e3dc4bbb8645341c639d5ca33601f747a7da1563cb2c21e84081e90bc16','PDC')
chk(a['kernel']==Path('pre-attach/net35.gz').read_bytes(),'kernel input')
old=ungz(a['ramdisk'])
chk(repack(old,{})==old and gzip9(old)==a['ramdisk'],'empty CPIO')
chk(len(list(cpio(old)))==196,'count')
cfg=Path('out/.config').read_bytes()
chk(sha(cfg)=='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3','config')
kernel=Path('out/arch/arm64/boot/Image.gz').resolve()
raw=zlib.decompress(kernel.read_bytes(),31)
chk(raw==kernel.with_suffix('').read_bytes(),'Image.gz')
chk(zlib.decompress(raw.split(b'IKCFG_ST',1)[1],31)==cfg,'kernel config')
for s in (b'Linux version 6.18.65-tb371fc-android16-firststage ',b'lenovo,tb371fc-dsi-phy-7nm\0',b'Disabled firmware scanout',b'nf_ct_gre_keymap_add\0'):
 chk(s in raw,'missing kernel feature')
chk(raw[56:60]==b'ARM\x64','arm64')
sm=Path('out/Module.symvers').read_bytes()
sm0=Path('pre-attach/net35.symvers').read_bytes()
chk(sha(sm0)=='95b02c89b4be8203612558360a8340f8c3a82cf8ddf01a50e27dc5570528547e','baseline exports')
api=el.symbols(sm.decode());ref=el.symbols(sm0.decode())
chk(not {s for s in ref if ref[s]!=api.get(s)},'symbol version delta')
chk(set(api)-set(ref)=={'tcpm_register_port_bc12'},'more exports')
print('PASS retained',len(ref),'symbol CRCs; one opt-in TCPM registration function')
K=Path('out/drivers/usb/typec/tcpm')
files={'lib/modules/tcpm.ko':K/'tcpm.ko.staged','lib/modules/qcom_pmic_tcpm.ko':K/'qcom/qcom_pmic_tcpm.ko.staged'}
m={n:p.read_bytes() for n,p in files.items()}
rd=repack(old,m)
new=gzip9(rd)
def listing(raw):
 return [(n,f[:6]+f[7:],payload if n not in files else b'') for n,f,payload,*_ in cpio(raw)]
chk(listing(rd)==listing(old),'scope drift')
oldmod={n:payload for n,_,payload,*_ in cpio(old) if n.endswith('.ko')}
mods={n:payload for n,_,payload,*_ in cpio(rd) if n.endswith('.ko')}
chk(len(mods)==106 and {n for n in mods if oldmod[n]!=mods[n]}==set(files),'boot modules')
vendor=sorted(Path('/root/ug35-r2/staging/lib/modules').glob('*.ko'))
chk(len(vendor)==15,'vendor count')
ids={}; counts=0
with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
 d=Path(tmp)
 for n in mods:
  f=d/Path(n).name
  f.write_bytes(mods[n])
  if n in files:
   oldf=d/('base-'+f.name);oldf.write_bytes(oldmod[n])
   os,ns=el.sections(oldf),el.sections(f)
   def meta(s):return sorted(x for x in el.modinfo(s) if x.startswith(('depends=','name=','vermagic=','alias=')))
   chk(meta(os)==meta(ns),'identity/dependencies '+n)
   ids[f.stem]=el.bid(ns)
   print(f.name,'old',el.bid(os),'new',el.bid(ns),len(mods[n]),sha(mods[n]))
   for sym in el.imports(ns)-el.imports(os):
    chk(sym in api and sym in el.versions(ns),'missing new dependency '+sym)
   print('new imports',sorted(el.imports(ns)-el.imports(os)))
 from delivery_check import exported
 providers={f[1]:int(f[0],16) for line in sm.decode().splitlines() if (f:=line.split('\t'))[2]=='vmlinux'}
 needs=[]
 for f in [*d.glob('*.ko'),*vendor]:
  if f.name.startswith('base-'):continue
  s=el.sections(f)
  vv=el.versions(s)
  chk(len(vv)>0 and el.bid(s),'no symbols '+f.name)
  for name,crc in exported(f,s).items():
   chk(name not in providers,'duplicate provider '+name)
   providers[name]=crc
  needs.extend((f.name,name,v) for name,v in vv.items())
  counts+=len(vv)
 for fn,name,v in needs:chk(v==providers.get(name),fn+' mismatch '+name)
 print('PASS 106 boot + 15 UG35 modules,',counts,'CRC checks, no mismatches')
 args=unpack(b0,d/'orig')
 def make(tag,k,r):
  opts=args.copy()
  opts[opts.index('--kernel')+1]=str(k)
  opts[opts.index('--ramdisk')+1]=str(r)
  path=d/(tag+'.img')
  sp.run([sys.executable,'-B',P/'host/mkbootimg.py',*opts,'-o',path],check=True)
  b=path.read_bytes();p=parse(b)
  chk(len(b)<=100663296 and not len(b)%4096,'alignment')
  chk(b[:8]==orig[:8] and b[12:16]==orig[12:16] and b[20:576]==orig[20:576] and b[596:4096]==orig[596:4096],'header')
  chk(p['kernel']==k.read_bytes() and p['dtb']==a['dtb'] and p['ramdisk']==r.read_bytes(),'payload')
  unpack(path,d/tag)
  for n in ('kernel','ramdisk','dtb'):chk((d/tag/n).read_bytes()==p[n],'re-extract '+n)
  return b
 chk(make('noop',d/'orig/kernel',d/'orig/ramdisk')==orig,'empty')
 r1=d/'rd1';r2=d/'rd2';r1.write_bytes(new);r2.write_bytes(gzip9(repack(old,m)))
 one=make('one',kernel,r1)
 chk(make('two',kernel,r2)==one and ungz(parse(one)['ramdisk'])==rd,'repeat')
 print('PASS empty identical, double reconstruction identical, DTB unchanged')
 name='BC12-'+sha(one)[:8]+'.img'
 dest=Q/name
 if dest.exists():chk(dest.read_bytes()==one,'conflict')
 else:
  with dest.open('xb') as f:f.write(one)
 chk(dest.read_bytes()==one,'persist')
 info=dict(file=name,size=len(one),sha=sha(one),base=sha(orig),dtb=sha(a['dtb']),Image=sha(raw),config=sha(cfg),modules=ids,crc_count=counts,symvers=sha(sm),patch=sha((Q/'attach/bc12-attach.patch').read_bytes()))
 print(name,len(one),sha(one))
 (Q/'attach/manifest.json').write_text(json.dumps(info,indent=2)+'\n')
