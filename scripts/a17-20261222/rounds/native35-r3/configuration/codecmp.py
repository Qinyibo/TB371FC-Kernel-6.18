"""Locate per-function byte drift in the seven in-tree modules with changed .text. No rewriting."""
import sys,json,zlib,csv,tempfile,struct,hashlib
from pathlib import Path
C=Path(__file__).resolve().parent;Q=C.parent
sys.path.insert(0,str(Q.parent/'build-01a291a2-r2'))
from elf64 import sections,bid,sha,symtab,cstr
from boot_read import parse,cpio
mods=json.loads((C/'providers.json').read_text())['modules']
boot=(Q/'BC12-0fc4c1ba.img').read_bytes()
assert sha(boot)=='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6'
ram={n.rsplit('/',1)[-1]:b for n,_,b,*_ in cpio(zlib.decompress(parse(boot)['ramdisk'],31)) if n.endswith('.ko')}
def functions(p):
 raw=p.read_bytes();sec=sections(p)
 soff=struct.unpack_from('<Q',raw,40)[0];size,num,idx=struct.unpack_from('<HHH',raw,58)
 assert size==64
 header=[struct.unpack_from('<IIQQQQIIQQ',raw,soff+64*n) for n in range(num)]
 dd=raw[header[idx][4]:header[idx][4]+header[idx][5]]
 text=[idx for idx,h in enumerate(header) if cstr(dd,h[0])=='.text']
 assert len(text)==1
 f={}
 for s,t,ndx,pos,size in symtab(sec):
  if t&15!=2 or not size or ndx!=text[0]:continue
  key=s;nu=1
  while key in f:nu+=1;key=s+'@'+str(nu)
  f[key]=(size,sha(sec['.text'][pos:pos+size]))
 return f
with tempfile.TemporaryDirectory(dir=Path.cwd()) as td, (C/'function-delta.csv').open('w',newline='',encoding='utf-8-sig') as out:
 w=csv.writer(out);w.writerow(['模块','函数','原机长度','重新构建长度','函数体字节','原机SHA256','重编SHA256'])
 for name,meta in mods.items():
  if not meta['local'] or meta['code_equal']:continue
  file=meta['filename']
  path=Path(td)/file if meta['origin']=='boot' else Path('/root/ug35-r2/staging/lib/modules')/file
  if meta['origin']=='boot':path.write_bytes(ram[file])
  assert sha(path.read_bytes())==meta['sha']
  other=Path('out')/Path(meta['local']).with_suffix('.ko')
  assert bid(sections(other))==meta['compiled_id']
  a,b=functions(path),functions(other)
  common=set(a)&set(b);same={n for n in common if a[n]==b[n]}
  print(name,'identical',len(same),'of',len(common),'old/new only',len(set(a)-common),len(set(b)-common))
  varied=[n for n in sorted(common-same) if a[n][0]!=b[n][0]]
  print('size delta',len(varied),' '.join(varied[:12]))
  for n in sorted(set(a)|set(b)):
   al,ah=a.get(n,('',''));bl,bh=b.get(n,('',''))
   w.writerow([name,n,al,bl,'一致' if n in same else '仅实装' if n not in b else '仅重编' if n not in a else '不同',ah,bh])
