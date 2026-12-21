from pathlib import Path
import hashlib,struct,zlib,stat
V=Path(__file__).resolve().parent
BASE=Path('E:/TB371FC-Recovered-20261217/boot-qmp01-31657984.img')
BASHS='3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6'
def chk(cond,msg):
 if not cond:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def pad(n,a):return (n+a-1)&-a
def parse(img):
 chk(img[:8]==b'ANDROID!' and len(img)>=4096,'header')
 k,ka,r,ra,s,sa,ta,page,ver,osv=struct.unpack_from('<10I',img,8)
 rec,reco,hdr,ds,da=struct.unpack_from('<IQIIQ',img,1632)
 chk((ver,page,hdr,s,rec)==(2,4096,1660,0,0),'boot layout')
 off=page
 blobs={}
 digest=hashlib.sha1()
 for name,size in zip(('kernel','ramdisk','second','recovery_dtbo','dtb'),(k,r,s,rec,ds)):
  b=img[off:off+size]
  chk(len(b)==size,name)
  blobs[name]=b
  digest.update(b);digest.update(struct.pack('<I',size))
  end=off+pad(size,page)
  chk(not any(img[off+size:end]),'nonzero padding')
  off=end
 chk(off==len(img),'extra data')
 chk(img[576:596]==digest.digest(),'v2 id')
 return blobs
def cpio(raw):
 i=0;names=set()
 while i<len(raw):
  chk(raw[i:i+6]==b'070701','invalid magic')
  h=raw[i:i+110];vs=[int(h[p:p+8],16) for p in range(6,110,8)]
  size,n=vs[6],vs[11];name=raw[i+110:i+109+n].decode()
  chk(name not in names and not name.startswith('/') and '..' not in name.split('/'),'entry '+name)
  names.add(name)
  start=pad(i+110+n,4)
  end=pad(start+size,4)
  chk(end<=len(raw) and not any(raw[i+109+n:start]) and not any(raw[start+size:end]),'padding')
  yield name,vs,raw[start:start+size],i,start,end
  i=end
  if name=='TRAILER!!!':
   chk(not any(raw[end:]),'trailer')
   return
 raise RuntimeError('no trailer')
def base():
 img=BASE.read_bytes()
 chk(len(img)==31657984 and sha(img)==BASHS,'base hash')
 return img
if __name__=='__main__':
 img=base()
 blobs=parse(img)
 for n,b in blobs.items():print(n,len(b),sha(b))
 rd=blobs['ramdisk']
 raw=zlib.decompress(rd,31)
 files=list(cpio(raw))
 print('gzip',rd[:10].hex(),'raw',len(raw),'entries',len(files),'tail',len(raw)-files[-1][-1])
 print('modules',len([n for n,*_ in files if n.endswith('.ko')]))
 for n,vs,data,*_ in files:
  if n in ['lib/modules/qcom_pmic_tcpm.ko','lib/modules/tcpm.ko','lib/modules/modules.load','lib/modules/modules.dep','lib/modules/phy-qcom-qmp-combo.ko','lib/modules/ps5169.ko','lib/modules/tb371fc-ktz8866.ko']:
   print(n,len(data),oct(vs[1]),sha(data))
  if n=='lib/modules/modules.load':print([x for x in enumerate(data.decode().splitlines()) if any(y in x[1] for y in ['tcpm','ps5169','qmp'])])
  if n=='lib/modules/modules.dep':print([x for x in data.decode().splitlines() if x.startswith(('qcom_pmic_tcpm.ko:','tcpm.ko:'))])
