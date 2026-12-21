import hashlib,io,sys,json
from pathlib import Path
from elftools.elf.elffile import ELFFile
def elf(f):
    raw=f.read_bytes()
    e=ELFFile(io.BytesIO(raw))
    assert e['e_machine']=='EM_AARCH64' and e.elfclass==64
    assert all(p['p_align']>=16384 and p['p_vaddr']%16384==p['p_offset']%16384 for p in e.iter_segments(type='PT_LOAD'))
    names=e.get_section_by_name('.dynsym')
    imported=sorted([s.name for s in names.iter_symbols() if s['st_shndx']=='SHN_UNDEF' and s.name])
    exported=sorted([s.name for s in names.iter_symbols() if s['st_shndx']!='SHN_UNDEF' and s.name])
    deps=[t.needed for t in e.get_section_by_name('.dynamic').iter_tags('DT_NEEDED')]
    build=list(e.get_section_by_name('.note.gnu.build-id').iter_notes())[0]['n_desc']
    return {'name':f.name,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'buildId':build,'deps':deps,'imports':imported,'exports':exported,'alignment':[s['p_align'] for s in e.iter_segments(type='PT_LOAD')], 'sections':{s.name:(s['sh_size'],hashlib.sha256(s.data()).hexdigest())for s in e.iter_sections() if s.name}}
if __name__=='__main__':
  source,*others=[elf(Path(n)) for n in sys.argv[1:]]
  for m in others:
    print(m['name'],m['size'],m['buildId'],len(m['exports']),len(m['imports']),[k for k in ('imports','exports','deps','alignment')if source[k]!=m[k]])
    for k,(n,h) in source['sections'].items():
        n1,h1=m['sections'][k]
        if h1!=h:print(k,n1-n,end='; ')
    print()
