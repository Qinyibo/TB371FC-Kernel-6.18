"""Read-only check of the pinned QMP01 boot, live config and running USB modules.
Run with python usb-abi.py [boot image] [live config.gz], stdout only."""
from pathlib import Path
from hashlib import sha256
import struct,sys,gzip,re
def require(value,explain):
 if not value:raise ValueError(explain)
def u(fmt,x,i):return struct.unpack_from('<'+fmt,x,i)
def digest(s):return sha256(s).hexdigest()
def pad(i,n):return (i+n-1)&-n
def cstr(s,pos=0):return s[pos:s.index(0,pos)].decode()
img=Path(sys.argv[1]).read_bytes()
require(len(img)==31657984 and digest(img)=='3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6','Unexpected base')
k,_,r,_,_,_,_,page,vers=u('9I',img,8)
require(img[:8]==b'ANDROID!' and vers==2 and page==4096,'header')
i=page+pad(k,page)
rd=gzip.decompress(img[i:i+r])
print('QMP01 boot',len(img),digest(img))
cfg=Path(sys.argv[2]).read_bytes()
require(digest(cfg)=='7c85d5901f4388a8689b924200dd879eb8455889ce828d444045b47f1cdd543a','live config input')
live=gzip.decompress(cfg)
print('Live config sha256',digest(live))
kernel=gzip.decompress(img[page:page+k])
a=kernel.index(b'IKCFG_ST')+8;b=kernel.index(b'IKCFG_ED',a)
require(gzip.decompress(kernel[a:b])==live,'IKCONFIG differs from live')
print('PASS QMP01 IKCONFIG byte match with live')
def records():
 p=0
 while p<len(rd):
  if not rd[p:].strip(b'\0'):break
  require(rd[p:p+6]==b'070701','cpio header '+str(p))
  size=int(rd[p+54:p+62],16); l=int(rd[p+94:p+102],16)
  name=rd[p+110:p+110+l-1].decode();p=pad(p+110+l,4);d=rd[p:p+size];p=pad(p+size,4)
  if name=='TRAILER!!!':break
  yield name,d
def sections(elf):
 require(elf[:5]==b'\x7fELF\x02' and u('H',elf,18)[0]==183,'ELF64 AArch64 required')
 off=u('Q',elf,40)[0]; ent,num,names=u('HHH',elf,58)
 sh=[u('IIQQQQIIQQ',elf,off+i*ent) for i in range(num)]
 def body(s):return elf[s[4]:s[4]+s[5]]
 strings=body(sh[names])
 return {cstr(strings,s[0]):body(s) for s in sh}
mods=dict(records())
for name,expected in [('qcom_pmic_tcpm','2357fde6a96886582fdbba03d2fd996a89141b1c'),('tcpm','8dbd0eaba1d32924e36cbd8a0e41db27b7f54977')]:
 candidates=[n for n in mods if n.replace('-','_').endswith('/'+name+'.ko')]
 require(len(candidates)==1,'module path '+name+' '+repr([n for n in mods if 'tcpm' in n]))
 path=candidates[0];obj=mods[path];d=sections(obj);note=d['.note.gnu.build-id']
 build=note[16:16+u('I',note,4)[0]].hex()
 print(path,len(obj),digest(obj),'id',build)
 require(build==expected,'live Build ID mismatch')
 print('PASS live ID',name)
 print(*[f.decode() for f in d['.modinfo'].split(b'\0') if f.startswith((b'vermagic=',b'depends='))])
 if '__versions' in d:
  v=d['__versions'];require(len(v)%64==0,'version entry size')
  crcs={cstr(v,i+8):u('Q',v,i)[0] for i in range(0,len(v),64)}
  print('CRC entries',len(crcs),'sha256',digest(v))
  if name=='qcom_pmic_tcpm':
   print(*[n for n in sorted(crcs) if re.match('^(regmap_|tcpm_|cancel_delayed|mod_delayed|_dev_err|of_machine|_printk|__ratelimit)',n)])
 else:print('version sections',[s for s in d if 'version' in s])
print('Baseline checks only. No replacement module or flash.')
