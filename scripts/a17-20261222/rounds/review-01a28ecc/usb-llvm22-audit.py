"""python usb-llvm22-audit.py QMP01.img verified-config.gz objects-usb22.RQStl4.tar
No writes. ABI import reference only, never creates a module or a symbol table."""
import sys,runpy,tarfile,hashlib,struct,io
from pathlib import Path
ctx=runpy.run_path(str(Path(__file__).with_name("usb-abi.py")))
sec=ctx['sections']
def check(ok,what):
 if not ok: raise ValueError(what)
def sha(b):return hashlib.sha256(b).hexdigest()
def read_version(s):
 b=s.get('__versions',b'')
 check(len(b)%64==0,'CRC table')
 return {ctx['cstr'](b,i+8):struct.unpack_from('<Q',b,i)[0] for i in range(0,len(b),64)}
def syms(s):
 b=s['.symtab']; names=s['.strtab']
 for j in range(0,len(b),24):
  ni,info,other,ndx,pos,length=struct.unpack_from('<IBBHQQ',b,j)
  if ni:yield ctx['cstr'](names,ni),info,ndx,pos,length
def imports(s):return set(n for n,i,k,p,l in syms(s) if not k and i>>4 in [1,2])
def code(s):
 chunks=list(s)
 return {n:s[chunks[k]][p:p+l] for n,i,k,p,l in syms(s) if (i&15)==2 and 0<k<len(chunks) and l and chunks[k].startswith(('.text','.init.text','.exit.text'))}
raw=Path(sys.argv[3]).read_bytes()
check(sha(raw)=='ee0e03af70e2133df3bdb55f3023b2827fe02cab12c8518f97ecc89e062c3064','object tar sha')
with tarfile.open(fileobj=io.BytesIO(raw)) as t:
 files={x.name:t.extractfile(x).read() for x in t if x.isfile()}
check(sha(files['out/.config'])=='5fe7c949d92a7648e94c681674ef63597ff66db3ce2664fefc27515eb5c1a981','object config sha')
print('CONFIG_EXACT',files['out/.config']==ctx['live'])
mods=ctx['mods']
original=sec(mods['lib/modules/qcom_pmic_tcpm.ko'])
hist={}
for path,b in mods.items():
 if path.endswith('.ko') and b.startswith(b'\x7fELF'):
  for name,val in read_version(sec(b)).items():hist.setdefault(name,{}).setdefault(val,[]).append(path)
print('PS5169 boot paths',[p for p in mods if 'ps5169' in p.lower()])
print('requested symbol reference counts',[(len(p),p[:2]) for p in hist.get('___ratelimit',{}).values()])
print('in-module import differences vs versioned names',sorted(imports(original)^set(read_version(original))))
expected={'board':'891c9bea1e11b0a79a19cfeb99c984adf4dad50d7cad0970d7db70dc226badf5','p0010':'40b87e38fbc9c9268a87b4d3b3344648ba1ee7acb3303056811fccbde588bd56','joined':'c76ea3d0d9ff89bd5600261517da174af23db0d8f3e6545fd9a0375c09fe5f7e'}
for filename in ("lib/modules/modules.load", "lib/modules/modules.dep"):
 if filename in mods:
  print(filename, [x for x in mods[filename].decode().splitlines() if x.split(":")[0].endswith(("ps5169.ko","qcom_pmic_tcpm.ko","tcpm.ko"))])
for filename in ("lib/modules/ps5169.ko","lib/modules/qcom_pmic_tcpm.ko","lib/modules/tcpm.ko"):
 x=sec(mods[filename])
 print(filename,sha(mods[filename]),"id",x[".note.gnu.build-id"][16:36].hex())
def relocations(s):
 symbols=s[".symtab"]; names=s[".strtab"];keys=list(s)
 rows=[]
 for name,d in s.items():
  if not name.startswith(".rela.text"):continue
  for i in range(0,len(d),24):
   addr,info,addend=struct.unpack_from("<QQq",d,i)
   ni,kind,other,ndx,pos,length=struct.unpack_from("<IBBHQQ",symbols,(info>>32)*24)
   sym=ctx["cstr"](names,ni)
   if ndx>0 and ndx<len(keys) and ((kind&15)==3 or not sym):
    sym=keys[ndx]
    addend+=pos
   rows.append((name,addr,info&0xffffffff,sym,addend))
 return sorted(rows)
live_rels=relocations(original)
for stage,h in expected.items():
 b=files[stage+'.o']
 check(sha(b)==h,stage+' object mismatch')
 s=sec(b);actual=imports(s)
 check(actual==set(files[stage+'.imports'].decode().split()),stage+' imports mismatch')
 print(stage,'verified',h,'imports',len(actual),'new vs original',sorted(actual-imports(original)),'removed',sorted(imports(original)-actual))
 print('no single reference for',sorted(n for n in actual if len(hist.get(n,{}))!=1))
 if stage=='board':
  old=code(original);board=code(s)
  rels=relocations(s)
  print("baseline .text relocation diff",len(live_rels),len(rels),len(set(live_rels)^set(rels)))
  from collections import Counter
  def target(sc,n,off):
   if n in (".rodata.str1.1",".rodata") and off>=0 and off<len(sc[n]):
    return sc[n][off:].split(b"\0")[0]
  differing=[(a,b) for a,b in zip(live_rels,rels) if a!=b]
  print("relocation class changes",dict(Counter((l[3],r[3]) for l,r in differing)))
  unmatched=[]
  for l,r in differing:
   x=target(original,*l[3:]);y=target(s,*r[3:])
   if l[:3]!=r[:3] or not x or x!=y:unmatched.append((l,r))
  print("not explained by identical string target",len(unmatched),unmatched[:3])
  common=old.keys()&board.keys()
  print('reference function bodies matching before relocations',sum(board[n]==old[n] for n in common),'of',len(common),'common (boot',len(old),'tree',len(board),')')
  print('reference .text sizes',len(original['.text']),len(s['.text']),'equal',original['.text']==s['.text'])
 else:
  cand=code(s);changed=sorted(n for n in board.keys()&cand.keys() if board[n]!=cand[n])
  print('different code before relocations',changed)
  print('added',sorted(cand.keys()-board.keys()),'removed',sorted(board.keys()-cand.keys()))
check('__versions' not in s,'unexpected module sections')
print('No linked module CRCs in .o. No installation performed.')


