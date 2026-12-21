"""Validate the base then extract only verified kernel objects and loader metadata to scratch."""
from boot_read import *
import sys
v=Path(sys.argv[1])
img=Path(sys.argv[2]).read_bytes()
chk(sha(img)==BASHS,'not QMP01')
blobs=parse(img)
for n,data in [('kernel',blobs['kernel']),('board.dtb',blobs['dtb'])]:
 (v/n).write_bytes(data)
mods={}
for n,fields,data,*_ in cpio(zlib.decompress(blobs['ramdisk'],31)):
 if not n.startswith('lib/modules/'):continue
 if stat.S_ISREG(fields[1]) and (n.endswith('.ko') or n.split('/')[-1].startswith('modules.')):
  f=v/n
  f.parent.mkdir(exist_ok=True,parents=True)
  f.write_bytes(data)
  if n.endswith('.ko'):mods[n.split('/')[-1]]=sha(data)
print('boot',len(mods))
for n,h in sorted(mods.items()):
 if any(t in n for t in ['tcpm','qmp','typec','ps5169','mm8013','dp-','ktz','dwc3']):print(n,h)
