from pathlib import Path
import io,lzma,sys,collections
from elftools.elf.elffile import ELFFile
def syms(p):
    e=ELFFile(io.BytesIO(Path(p).read_bytes()))
    dbg=ELFFile(io.BytesIO(lzma.decompress(e.get_section_by_name('.gnu_debugdata').data())))
    return collections.Counter((s.name,s['st_size']) for s in dbg.get_section_by_name('.symtab').iter_symbols()if s['st_info']['type']=='STT_FUNC')
s1,s2=map(syms,sys.argv[1:3])
print('symbols',len(s1),len(s2),'different',len(s1-s2),len(s2-s1))
for a,b in ((s1,s2),(s2,s1)):
    for (sym,n),cnt in list((a-b).items())[:22]:print(sym[:128],n,cnt)
