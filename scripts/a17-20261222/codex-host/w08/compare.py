from elftools.elf.elffile import ELFFile
import capstone as ca
from pathlib import Path
from io import BytesIO
import re,sys,difflib
def read(p):
    f=ELFFile(BytesIO(Path(p).read_bytes()))
    s=f.get_section_by_name('.symtab'); sec=f.get_section_by_name('.text');d=sec.data()
    add={};r=f.get_section_by_name('.rela.text')
    for a in r.iter_relocations():
        target=s.get_symbol(a.entry.r_info_sym)
        name=target.name or f.get_section(target.entry.st_shndx).name
        add[a.entry.r_offset]=name
    print(p,len(d),len(add))
    out={}
    for t in s.iter_symbols():
        if t.entry.st_info.type=='STT_FUNC' and t.entry.st_size and f.get_section(t.entry.st_shndx).name=='.text':
            v=t.entry.st_value
            out[t.name]=(d[v:v+t.entry.st_size],{k-v:add[k]for k in range(v,v+t.entry.st_size,4)if k in add})
    return out
def disasm(item):
    c,r=item
    a=ca.Cs(ca.CS_ARCH_ARM64,ca.CS_MODE_LITTLE_ENDIAN)
    return [s.mnemonic+' '+r.get(s.address,s.op_str)+'\n'for s in a.disasm(c,0)]
def cmp(a,b):
    pa=read(a);pb=read(b)
    print('symbols',pa.keys()^pb.keys())
    changes=[(x,len(pa[x][0]),len(pb[x][0]))for x in pa.keys()&pb.keys() if pa[x]!=pb[x]]
    print('changes',len(changes))
    print(sorted((x,y,z)for x,y,z in changes if y!=z)[:45])
    print('all',sorted(x for x,y,z in changes)[:38])
    for needle in sys.argv[2:]:
        for k,_,_ in changes:
            if needle in k:print(''.join(difflib.unified_diff(disasm(pa[k]),disasm(pb[k]),k,k,n=2))[:1700])
if __name__=='__main__':cmp(sys.argv[1],'base/ath11k.ko')
