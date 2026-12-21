"""Boot V2 in-place member replacement by archive reconstruction. No device calls."""
import os,sys,hashlib,subprocess as sp,shutil,tempfile,struct,stat,json
from pathlib import Path
from boot_read import chk,sha,parse,cpio,pad,BASHS
v=Path(__file__).resolve().parent
boot=Path('/mnt/e/TB371FC-Recovered-20261217/boot-qmp01-31657984.img')
gzip='/root/tb-host-r2/bin/gzip'
names=['lib/modules/qcom_pmic_tcpm.ko','lib/modules/tcpm.ko']
def gzip9(data):
 return sp.check_output([gzip,'-n','-9','-c'],input=data)
def ungz(data):
 return sp.check_output([gzip,'-dc'],input=data)
def unpack(boot,d):
 d.mkdir()
 cmd=[sys.executable,'-B',v/'host/unpack_bootimg.py','--boot_img',boot,'--out',d,'--format=mkbootimg','-0']
 raw=sp.check_output(cmd)
 args=[x.decode() for x in raw.rstrip(b'\0').split(b'\0')]
 for key in ('--kernel','--ramdisk','--dtb'):
  chk(args.count(key)==1 and Path(args[args.index(key)+1]).parent==d,key)
 return args
def repack(raw,replaces):
 out=bytearray();seen=set()
 for name,fields,payload,i,start,end in cpio(raw):
  if name in replaces:
   chk(stat.S_ISREG(fields[1]) and fields[4]==1,'member link')
   payload=replaces[name]
   chk(payload.startswith(b'\x7fELF') and len(payload)<2**20,'ELF')
   fields[6]=len(payload);seen.add(name)
  # Encode from fields, retaining the input newc metadata and path order.
  # QMP01 combines uppercase newc records and lowercase mkbootfs records.
  header=raw[i:i+110]
  fmt='%08x' if header!=header.upper() else '%08X'
  out+=b'070701'+''.join(fmt%x for x in fields).encode()
  out+=name.encode()+b'\0';out+=b'\0'*(-len(out)%4)
  out+=payload;out+=b'\0'*(-len(out)%4)
 chk(seen==set(replaces),'missing module')
 out+=b'\0'*(-len(out)%512)
 return bytes(out)
def main():
 global boot
 expected=BASHS
 if sys.argv[1:2]==['--from-07']:
  del sys.argv[1]
  boot=v/'images/07-level-boot.img'
  expected='5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0'
 elif sys.argv[1:2]==['--from-10A']:
  del sys.argv[1]
  boot=v/'images/10A-boot.img'
  expected='07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da'
 orig=boot.read_bytes()
 chk(sha(orig)==expected and len(orig)==31657984,'unexpected boot base')
 b=parse(orig)
 rd=ungz(b['ramdisk'])
 print('Original SHA256',expected,'ramdisk raw',sha(rd),'size',len(rd),flush=True)
 work=Path('/root/tb-host-r2')
 empty=repack(rd,{})
 if empty!=rd:
  i=next((i for i,(x,y) in enumerate(zip(empty,rd)) if x!=y),min(len(empty),len(rd)))
  print('cpio mismatch at',i,'lengths',len(empty),len(rd));raise ValueError('unmodified newc')
 gz=gzip9(empty)
 print('empty gzip',sha(gz),len(gz))
 chk(gz==b['ramdisk'],'unmodified gz')
 with tempfile.TemporaryDirectory(dir=work) as t:
  d=Path(t);args=unpack(boot,d/'in')
  for key in ('kernel','dtb','ramdisk'):
   chk((d/'in'/key).read_bytes()==b[key],'component '+key)
  def make(ramdisk,tag):
   opt=args.copy()
   f=d/(tag+'.cpio.gz');f.write_bytes(ramdisk)
   opt[opt.index('--ramdisk')+1]=str(f)
   out=d/(tag+'.img')
   sp.run([sys.executable,'-B',v/'host/mkbootimg.py',*opt,'-o',out],check=True)
   chk(out.stat().st_size<=100663296,'partition size')
   bs=out.read_bytes();pieces=parse(bs)
   chk(pieces['ramdisk']==ramdisk,'repack')
   chk(all(b[x]==pieces[x] for x in b if x!='ramdisk'),'non-ramdisk drift')
   chk(bs[:16]==orig[:16] and bs[20:576]==orig[20:576] and bs[596:4096]==orig[596:4096],'header drift')
   unpack(out,d/tag)
   for x in ('kernel','dtb','ramdisk'):chk((d/tag/x).read_bytes()==pieces[x],x)
   print(tag,'size',len(bs),'sha256',sha(bs))
   return bs
  chk(make(gz,'empty')==orig,'empty must equal the selected base')
  print('PASS empty round trip')
  if len(sys.argv)==1:return
  chk(len(sys.argv)==3,'usage: boot_pack.py <verified manifest.json> <new output>')
  man=json.loads(Path(sys.argv[1]).read_text())
  chk(man['base']==sha(orig) and man['modules'] and set(man['modules'])<=set(names),'manifest')
  replaces={}
  for n,row in man['modules'].items():
   data=Path(row['file']).read_bytes()
   chk(sha(data)==row['sha256'],'postimage module')
   replaces[n]=data
  new=repack(rd,replaces)
  before=list(cpio(rd));after=list(cpio(new))
  chk(len(before)==len(after),'entry count')
  for (x,vs,data,*_), (n,vn,nd,*_) in zip(before,after):
   chk(n==x and vs[:6]+vs[7:]==vn[:6]+vn[7:],'metadata')
   if n not in replaces:chk(nd==data,'unexpected change '+n)
   else:
    chk(sha(data)==man['modules'][n]['original'] and data!=nd and nd==replaces[n],n)
    print('DELTA',n,sha(data),sha(nd))
  result=make(gzip9(new),'candidate')
  chk(ungz(parse(result)['ramdisk'])==new,'raw verification')
  with Path(sys.argv[2]).open('xb') as f:f.write(result)
if __name__=='__main__':main()
