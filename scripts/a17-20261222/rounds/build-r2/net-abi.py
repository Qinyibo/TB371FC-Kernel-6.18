from pathlib import Path
from elf64 import *
import re,collections,os
base=Path('/root/ack-10a.KE7rGK/build')
n=Path('/root/ack-net.A9YKhA/build')
orig=symbols((base/'ref0/Module.symvers').read_text())
da=symbols((n/'out/Module.symvers').read_text())
diff={x for x in orig if da.get(x)!=orig[x]}
print('symvers',len(da),'changed',len(diff),'new',len(set(da)-set(orig)),flush=True)
for tree in (base/'original/lib/modules',Path('/root/ug35-r2/staging/lib/modules')):
 print('tree',tree)
 bad={}
 for fn in sorted(tree.glob('*.ko')):
  v=versions(sections(fn))
  ix=[x for x in v if x in diff]
  if ix:bad[fn.name]=(len(ix),ix[:3])
 print('affected',len(bad),list(bad))
 print('examples',list(bad.items())[:4])
