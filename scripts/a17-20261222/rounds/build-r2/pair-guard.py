"""Two-image boot verification for the 10B transition; offline inputs only."""
from gate10 import *
import tempfile
def check_pair(f):
 from elf64 import bid,modinfo,versions,imports,sections
 meta=json.loads((V/'10B-verified.json').read_text())
 src=IMG.read_bytes()
 chk(len(src)==31657984 and sha(src)==NEWH==meta['base'],'10A input')
 target=f.read_bytes()
 chk(len(target)<=100663296,'length')
 a,b=parse(src),parse(target)
 chk(all(a[k]==b[k] for k in ['kernel','dtb','second','recovery_dtbo']),'base components')
 chk(src[:16]==target[:16] and src[20:576]==target[20:576] and src[596:4096]==target[596:4096],'header')
 disk=[list(cpio(zlib.decompress(item['ramdisk'],31))) for item in (a,b)]
 chk(len(disk[0])==len(disk[1])==196,'inventory')
 names=[]
 with tempfile.TemporaryDirectory() as tmp:
  for (x,u,m,*_), (y,w,n,*_) in zip(*disk):
   chk(x==y and u[:6]+u[7:]==w[:6]+w[7:],'CPIO drift')
   if m==n:continue
   names.append(x)
   row=meta['modules'][x]
   chk(sha(m)==row['original'] and sha(n)==row['sha256'],x)
   ctrl=Path(tmp)/'original.ko';new=Path(tmp)/'candidate.ko'
   ctrl.write_bytes(m);new.write_bytes(n)
   prev=sections(ctrl);post=sections(new)
   chk(bid(post)==row['buildid'] and bid(post)!=bid(prev),'build IDs')
   chk(modinfo(prev)==modinfo(post),'module metadata')
   chk(all(versions(post).get(k)==v for k,v in versions(prev).items()),'changed versions')
   chk(not (imports(prev)-imports(post)),'lost imports')
   chk(imports(post)-imports(prev)==({'___ratelimit'} if x==TARGET else set()),'new imports')
   log('module',x,sha(n),bid(post))
 chk(set(names)==set(meta['modules'])=={'lib/modules/tcpm.ko',TARGET},'changes')
 log('PASS 10A to 10B, exactly two modules.',len(target),sha(target))
 return meta
if __name__=='__main__':check_pair(V/'images/10B-boot.img')
