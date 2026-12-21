"""Compare built-in kernel exports and every ramdisk module's imports against a *real* modpost output.
Only reports mismatches. Never writes a generated symbol table or modifies any module."""
from elf64 import *
import zlib,re
from collections import Counter
d=Path.cwd()
expected=Path('out/Module.symvers').read_text()
entries={line.split('\t')[1]:line.split('\t') for line in expected.splitlines()}
built={k:int(row[0],16) for k,row in entries.items() if row[2]=='vmlinux'}
master=symbols(expected)
m={}
for l in Path('out/System.map').read_text().splitlines():
 cols=l.split()
 if len(cols)==3 and cols[2] in ['_text','__start___ksymtab','__stop___ksymtab','__start___kcrctab','__stop___kcrctab']:m[cols[2]]=int(cols[0],16)
off=m['__start___kcrctab']-m['_text']
img=Path('out/arch/arm64/boot/Image').read_bytes()
boot=zlib.decompress(Path('original/kernel').read_bytes(),31)
check(sha(boot)=='53a5be1889b3135942691f2a0b613b2fa425e53b14644673042c3c9582f3c394','bad source')
def name_at(blob,p):
 off=p+4+struct.unpack_from('<i',blob,p+4)[0]
 if off<0 or off>=len(blob):return ''
 return blob[off:blob.find(b'\0',off,off+256)].decode('ascii','ignore') if b'\0' in blob[off:off+256] else ''
def compare_builtin(blob,start,reference):
 # ACK 6.18, PREL32 and SORT(___ksymtab+*), CRC section immediately follows.
 cursor=start
 names=[]
 for _ in range(40000):
  cursor-=12
  n=name_at(blob,cursor)
  if not re.fullmatch('[a-zA-Z0-9_.$]+',n) or (names and n>=names[-1]):break
  names.append(n)
 check(len(names)>15000,'incomplete symbol names')
 names.reverse()
 count=0
 mismatches=[]
 for i,n in enumerate(names):
  val=struct.unpack_from('<I',blob,start+4*i)[0]
  if n in reference:
   if reference[n]!=val:mismatches.append(n)
   else:count+=1
 print('built-in checked',len(names),'same',count,'other-only',sorted(set(names)-reference.keys())[:25],'local-only',sorted(reference.keys()-set(names))[:25])
 print('CRC mismatch',len(mismatches),mismatches[:30])
 return set(names),set(mismatches)
print('symvers',sha(expected.encode()),'exports',len(master),'built-in',len(built))
check(m['__stop___ksymtab']==m['__start___kcrctab'],'layout')
same,wrong=compare_builtin(img,off,built)
check(same==set(built) and not wrong,'local reference inconsistent')
anchor=img[off:off+64]
check(boot.count(anchor)==1,'table identity ambiguous')
names,bad=compare_builtin(boot,boot.index(anchor),built)
allrefs=set();errors={};missing=Counter()
for f in sorted(Path('original/lib/modules').glob('*.ko')):
 s=sections(f);v=versions(s);allrefs.update(v)
 diff=[n for n,crc in v.items() if n in master and master[n]!=crc]
 missing.update([n for n in v if n not in master])
 if diff: errors[f.name]=diff
 if f.name in ('tcpm.ko','qcom_pmic_tcpm.ko','ps5169.ko','phy-qcom-qmp-combo.ko'):
  print(f.name,'id',bid(s),'imports',len(v),'missing',sorted(set(v)-set(master)),'incompatible',diff)
print('boot modules',len(list(Path('original/lib/modules').glob('*.ko'))),'unique imports',len(allrefs),'other providers',len(missing),list(missing)[:16])
print('wrong modules',len(errors),'examples',[(k,len(w),w[:3]) for k,w in list(errors.items())[:8]])
print('kernel mismatches used by boot',sorted(bad&allrefs)[:40])
if names!=set(built) or bad or errors:raise SystemExit(2)
