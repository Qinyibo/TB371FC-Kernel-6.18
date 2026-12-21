from pathlib import Path
import re,subprocess as sp,hashlib
c=Path(__file__).resolve().parent
def reade(f,*args):
 return sp.check_output(['readelf','-W',*args,str(f)],text=True)
def needed(p):
 return re.findall(r'Shared library: \[(.+?)\]',reade(p,'-d'))
def symbols(p,undefined):
 return {l[7] for line in reade(p,'--dyn-syms').splitlines() if len(l:=line.replace('<OS specific>: 10','IFUNC').split())>=8 and l[4] in ('GLOBAL','WEAK') and ((l[6]=='UND')==undefined)}
p=Path('try02/service.stripped')
assert p.read_bytes()==(c/'provider.bin').read_bytes()==Path('try01/service.stripped').read_bytes()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='f7bb3ce730693a2d6cfe6077b513b21189a381f8c312c7bf3966dcf82cde80be'
deps=needed('installed')
assert len(deps)==20 and sorted(deps)==sorted(needed(p))
imports=symbols(p,True)
providers=set()
for n in deps:
 f=Path('libs')/n if (Path('libs')/n).is_file() else Path('../usb35/runtime')/n
 for s in symbols(f,False):
  if '@@' in s:providers.update([s.replace('@@','@'),s.split('@')[0]])
  else:providers.add(s)
missing=sorted(imports-providers)
print('direct dependencies',len(deps),'required symbols',len(imports),'unresolved',len(missing),missing[:3])
assert not missing
a=reade(p,'-l')
assert '/system/bin/linker64' in a and 'GNU_RELRO' in a
alignment=[int(l.split()[-1],16) for l in a.splitlines() if l.strip().startswith('LOAD ')]
assert len(alignment)>1 and all(x>=16384 for x in alignment),alignment
assert 'AArch64' in reade(p,'-h') and 'DYN ' in reade(p,'-h') and not re.search('RPATH|RUNPATH|TEXTREL',reade(p,'-d'))
assert not re.search(r'__ndk1',reade(p,'--dyn-syms'))
print('PASS independent identical rebuilds, AArch64 PIE, RELRO, segment align',alignment)
print('source baseline recompile identical',Path('ref/service.stripped').read_bytes()==Path('installed').read_bytes())
print('new symbols relative to source baseline',sorted(imports-symbols('ref/service.stripped',True)))
assert all((Path('original')/n).read_bytes()==(Path('patched')/n).read_bytes() for n in ('CamssSensor.cpp','CamssSensor.h','main.cpp','Android.bp'))
