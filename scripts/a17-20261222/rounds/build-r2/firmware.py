"""Read-only compare/recover the nine firmware inputs from the pinned QMP01 kernel."""
from pathlib import Path
import struct,zlib,hashlib
v=Path(__file__).resolve().parent
img=Path('E:/TB371FC-Recovered-20261217/boot-qmp01-31657984.img').read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,msg):
 if not ok:raise RuntimeError(msg)
check(len(img)==31657984 and sha(img)=='3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6','bad boot')
size=struct.unpack_from('<I',img,8)[0]
kernel=zlib.decompress(img[4096:4096+size],31)
print('Image bytes',len(kernel),'sha256',sha(kernel))
items=[]
for l in (v/'firmware.inputs').read_text().splitlines():
 blob,hashval,n=l.split()
 src=(v/'fw'/n).read_bytes()
 off=kernel.find(src)
 print(n,len(src),'blob',sha(src)==hashval,'Image offset',off,'name offset',kernel.find(n.encode()+b'\0'))
 items.append((n,hashval,src,off))
first,digest,src,_=items[0]
o=items[1][-1]
check(o>0,'missing anchor')
pos=kernel.find(first.encode()+b'\0')
print('SQE location',pos,'gmu',o,'offset diff',o-pos)
import re
idx=[m.start()-40 for m in re.finditer(re.escape(struct.pack('<Q',len(items[1][2]))),kernel)
     if kernel[m.start()+24:m.start()+32]==struct.pack('<Q',len(items[2][2]))]
check(len(idx)==1,'ambiguous built-in firmware record')
base=struct.unpack_from('<Q',kernel,idx[0]+32)[0]-o
for i,(name,digest,prev,_) in enumerate(items):
 ptr,addr,size=struct.unpack_from('<QQQ',kernel,idx[0]+24*i)
 check(kernel[ptr-base:ptr-base+len(name)+1]==name.encode()+b'\0',name+' table')
 data=kernel[addr-base:addr-base+size]
 check(sha(data)==digest,name+' digest')
 print('QMP01',name,size,addr-base,sha(data))
 items[i]=(name,digest,data,addr-base)
for name,h,content,start in items:
 check(sha(content)==h and start>=0 and kernel[start:start+len(content)]==content,name)
 f=v/'firmware-verified'/name
 f.parent.mkdir(parents=True,exist_ok=True)
 if not f.exists():f.write_bytes(content)
 check(sha(f.read_bytes())==h,'staged '+name)
print('PASS: all 9 verified against Image and project SHA-256 list')
