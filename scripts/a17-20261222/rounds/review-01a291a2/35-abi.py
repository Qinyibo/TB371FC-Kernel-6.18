from pathlib import Path
import subprocess as sp,re,sys
def elf(*args):
    return sp.check_output(['llvm-readelf',*args],text=True)
def deps(f):
    return set(re.findall(r'NEEDED.*?\[(.*?)\]',elf('-d',f)))
def symbols(f):
    for line in elf('--dyn-syms','--wide',f).splitlines():
        row=line.split()
        if len(row)>=8 and row[0].endswith(':') and row[4] in ['GLOBAL','WEAK']:
            yield row[4],row[6],row[7]
ref='android.hardware.usb.gadget-service.tb371fc'
p='usb35.candidate'
for f in (ref,p):
    libs=deps(f)
    print(f,sorted(libs))
    assert libs==deps(ref)
    assert 'AArch64' in elf('-h',f)
    assert 'BIND_NOW' in elf('-d',f)
    alignment=[int(l.split()[-1],16) for l in elf('-lW',f).splitlines() if l.strip().startswith('LOAD ')]
    assert alignment and min(alignment)>=16384
    exports=set()
    for lib in libs:
        for bind,idx,s in symbols(lib if Path(lib).exists() else 'runtime/'+lib):
            if idx!='UND':
                exports.add(s.replace('@@','@'))
                if '@@' in s:exports.add(s.split('@')[0])
    needed={s for bind,idx,s in symbols(f) if bind=='GLOBAL' and idx=='UND'}
    print('load alignments',alignment,'strong imports',len(needed),'unresolved',sorted(needed-exports))
    assert not needed-exports
    assert 'e477897d6c4005509cadabfab42cc46cc43dab84'.encode() in Path(f).read_bytes()
print("PASS AIDL hash, dependencies, ELF alignment, direct strong symbol versions")
