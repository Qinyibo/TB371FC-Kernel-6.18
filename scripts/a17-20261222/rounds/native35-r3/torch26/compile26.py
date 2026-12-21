"""Reproduce only the currently running PM8150L torch node at the correct USID. No hardware access."""
from pathlib import Path
import hashlib,zlib,re,subprocess as sp,struct,difflib,tempfile,sys,json
D=Path(__file__).resolve().parent; Q=D.parent;P=Q.parent/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from boot_read import chk,parse,sha,cpio
from boot_pack import unpack
from elf64 import sections,cstr
boot=Q/'BC12-0fc4c1ba.img'; b=boot.read_bytes();hdr=parse(b)
chk(sha(b)=='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6' and len(b)==31666176,'base')
tree=hdr['dtb']
chk(sha(tree)=='9d059e3dc4bbb8645341c639d5ca33601f747a7da1563cb2c21e84081e90bc16','DTB')
ram={n:content for n,_,content,*_ in cpio(zlib.decompress(hdr['ramdisk'],31))}
mod=ram['lib/modules/tb371fc_torch.ko']
chk(sha(mod)=='b96e695c1d79704f35400e04330c2abf1eeac29654d75135d13c7e3b407754c2','installed module')
tools=Path('out/scripts/dtc').resolve()
spmi='/soc@0/spmi@c440000';bad=spmi+'/pmic@4/led-controller@d300';good=spmi+'/pmic@5/led-controller@d300'
def fdt(data):
 magic,size,off,so,mo,ver,last,cpuid,sz,ns=struct.unpack('>10I',data[:40])
 chk(magic==0xd00dfeed and size==len(data) and ver==17,'header')
 names=data[so:so+sz]; n=off; stack=[]; t={}
 def num():
  nonlocal n
  x=struct.unpack_from('>I',data,n)[0];n+=4;return x
 while n<off+ns:
  code=num()
  if code==1:
   node=cstr(data,n);stack.append(node);n=(n+len(node)+4)&~3
   p='/'.join(stack) or '/';chk(p not in t,'duplicate node');t[p]={}
  elif code==2:stack.pop()
  elif code==3:
   nb,addr=num(),num();k=cstr(names,addr);p='/'.join(stack) or '/'
   chk(k not in t[p],'duplicate prop')
   t[p][k]=data[n:n+nb];n=(n+nb+3)&~3
  elif code==4:continue
  elif code==9:break
  else:raise ValueError('token')
 chk(not stack,'stack')
 return t,(data[mo:off],cpuid,ver,last)
def verify(x,old,applied):
 chk(bad not in x,'stale d300')
 chk(x[spmi+'/pmic@4']==old[spmi+'/pmic@4'],'keep pmic4')
 ref={p:props for p,props in applied.items() if p!=bad and not p.startswith(bad+'/')}
 chk(set(x)==set(ref),'other node')
 for path in x:chk(x[path]==ref[path],'property drift '+path)
 chk([p for p in x if p.endswith('/led-controller@d300')]==[good],'one torch')
 chk(x[good]['status']==b'okay\0' and x[good]['reg']==struct.pack('>I',0xd300),'address')
 led=x[good+'/led-0'];chk(led['function']==b'torch\0' and led['default-state']==b'off\0' and led['led-max-microamp']==struct.pack('>I',50000),'torch safety')
 chk('flash-max-microamp' not in led and led['led-sources']==struct.pack('>I',1),'no capabilities added')
with tempfile.TemporaryDirectory(dir=Path.cwd()) as td:
 tmp=Path(td)
 f=tmp/'base.dtb';f.write_bytes(tree)
 k=tmp/'torch.ko';k.write_bytes(mod)
 ro=sections(k)['.rodata'];chk(cstr(ro,0x8d4)==good,'module predicate')
 dtbo=ro[0x190:0x190+731];overlay=tmp/'device.dtbo';overlay.write_bytes(dtbo)
 chk(dtbo==(D/'embedded.dtbo').read_bytes(),'embedded overlay')
 applied=tmp/'live.dtb'
 sp.run([tools/'fdtoverlay','-i',f,'-o',applied,overlay],check=True)
 init=(D/'init-only.txt').read_text()
 for pattern in ['.rodata+0x8d4','of_find_node_opts_by_path','0x114 <init_module+0x114>','of_overlay_fdt_apply','__platform_driver_register']:chk(pattern in init,'module sequence')
 print('installed init checks',good,'before applying its optional overlay; release unchanged')
 def decode(file):
  return sp.check_output([tools/'dtc','-qq','-I','dtb','-O','dts',file]).decode()
 def compile_dts(s):
  return sp.check_output([tools/'dtc','-qq','-I','dts','-O','dtb','-'],input=s.encode())
 src=decode(f)
 chk(compile_dts(src)==tree,'empty DTB round trip')
 def block(src,tag):
  start=src.index(tag+' {');i=src.index('{',start);depth=1
  while depth:
   i+=1
   if src[i]=='{':depth+=1
   elif src[i]=='}':depth-=1
  chk(src[i:i+2]=='};','tail')
  return src[start:i+2]
 target=block(decode(overlay),'pmic@5')
 delta='&{'+spmi+'/pmic@4} {\n\t/delete-node/ led-controller@d300;\n};\n\n&{'+spmi+'} {\n\t'+target.replace('\n\t\t\t','\n')+'\n};\n'
 (D/'26-static-torch.dtsi').write_text(delta)
 candidate=compile_dts(src+'\n'+delta)
 chk(candidate==compile_dts(src+'\n'+delta),'repeat DTB')
 old,r0=fdt(tree);eff,_=fdt(applied.read_bytes());new,r1=fdt(candidate)
 chk(r0==r1 and bad in old and good not in old,'base-only')
 verify(new,old,eff)
 for i in range(4):
  trial={p:d.copy() for p,d in new.items()}
  if i==0:trial[bad]=old[bad]
  if i==1:trial.pop(good)
  if i==2:trial[good+'/led-0']['led-max-microamp']=struct.pack('>I',300000)
  if i==3:trial[spmi+'/pmic@4']['status']=b'disabled\0'
  try:verify(trial,old,eff)
  except (ValueError,RuntimeError,AssertionError,KeyError):continue
  raise ValueError('negative test accepted')
 print('PASS every remaining property compared against real overlay. baseline',len(old),'live',len(eff),'candidate',len(new),'only @4/d300 subtree removed. 4 negatives rejected')
 dt=tmp/'torch.dtb';dt.write_bytes(candidate)
 (D/'26-static.dtb').write_bytes(candidate)
 (D/'26-dts.diff').write_text(''.join(difflib.unified_diff(src.splitlines(True),decode(dt).splitlines(True),'a/board.dts','b/board.dts')))
 args=unpack(boot,tmp/'original')
 def build(x,label):
  opts=args[:];opts[opts.index('--dtb')+1]=str(x)
  out=tmp/(label+'.img')
  sp.run([sys.executable,'-B',P/'host/mkbootimg.py',*opts,'-o',out],check=True)
  b1=out.read_bytes();a=parse(b1)
  chk(a['dtb']==Path(x).read_bytes(),'dtb')
  for fld in ['kernel','ramdisk','second','recovery_dtbo']:chk(a[fld]==hdr[fld],fld)
  chk(len(b1)<=100663296 and len(b1)%4096==0 and b1[:576]==b[:576] and b1[596:1648]==b[596:1648] and b1[1652:4096]==b[1652:4096],'metadata')
  unpack(out,tmp/label)
  for fld in ['kernel','ramdisk','dtb']:chk((tmp/label/fld).read_bytes()==a[fld],'unpack '+fld)
  return b1
 chk(build(f,'unchanged')==b,'boot empty')
 cand=build(dt,'one');chk(cand==build(dt,'repeat'),'rebuild')
 file='LED26-'+sha(cand)[:8]+'.img';path=D/file
 if path.exists():chk(path.read_bytes()==cand,'collision')
 else:
  with path.open('xb') as fp:fp.write(cand)
 print('PASS boot empty & duplicate assembly',file,len(cand),sha(cand),'DTB',sha(candidate))
 (D/'manifest.json').write_text(json.dumps(dict(file=file,sha256=sha(cand),bytes=len(cand),dtb=sha(candidate),base=sha(b),module=sha(mod),overlay=sha(dtbo),nodes=len(new)),indent=2)+'\n')
