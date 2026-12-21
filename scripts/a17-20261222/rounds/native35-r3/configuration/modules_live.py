"""Read verified installed artifact, compare each in-use module and resolve its real version providers."""
from pathlib import Path
import sys,json,tempfile,csv,zlib,re,collections
C=Path(__file__).resolve().parent
Q=C.parent;P=Q.parent/'build-01a291a2-r2'
sys.path.insert(0,str(P))
import elf64 as e
from boot_read import parse,cpio,sha,chk
from delivery_check import exported
board=json.loads((C/'runtime-mods.json').read_text())
source=Path('out/Module.symvers')
assert sha(source.read_bytes())=='a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70'
assert sha(Path('out/.config').read_bytes())==board['config']
b=(Q/'BC12-0fc4c1ba.img').read_bytes()
assert sha(b)=='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6'
ram={n:data for n,_,data,*rest in cpio(zlib.decompress(parse(b)['ramdisk'],31))}
def kernel(f):
 return {r[1]:int(r[0],16) for s in f.read_text().splitlines() if (r:=s.split('\t'))[2]=='vmlinux'}
k=kernel(source)
assert k
mn=lambda x:Path(x).stem.replace('-','_')
built={mn(l):l for l in Path('out/modules.order').read_text().splitlines()}
builtin={mn(l):l for l in Path('out/modules.builtin').read_text().splitlines()}
mmap={};exports={};mres={}
for n,info in list(ram.items()):
 if n.endswith('modules.load') or n.endswith('modules.dep'):
  (C/('boot-'+Path(n).name)).write_bytes(info)
with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
 d=Path(tmp)
 for path,b in ram.items():
  if path.endswith('.ko'):
   (d/Path(path).name).write_bytes(b)
 assert len(list(d.glob('*.ko')))==106
 for base,location in [(d,'boot'),(Path('/root/ug35-r2/staging/lib/modules'),'vendor')]:
  for file in sorted(base.glob('*.ko')):
   sec=e.sections(file);meta={s.split('=',1)[0]:s.split('=',1)[1] for s in e.modinfo(sec) if '=' in s};name=meta['name']
   assert name not in mmap and name==mn(file) and e.bid(sec)==board['mods'][name],name
   h=sha(file.read_bytes())
   if location=='vendor':assert board['vendor'][file.name]==h
   abi=e.versions(sec);ex=exported(file,sec);unversioned=e.imports(sec)-set(abi)
   assert all(x not in exports and x not in k for x in ex)
   exports.update(ex)
   mmap[name]={'origin':location,'filename':file.name,'name':name,'sha':h,'buildID':e.bid(sec),'versions':abi,'unversioned':sorted(unversioned),'exports':ex,'depends':meta.get('depends',''),'vermagic':meta['vermagic'],'local':built.get(name,''),'code_equal':False}
   if name in built:
    p=Path('out')/Path(built[name]).with_suffix('.ko')
    if p.exists():
     ref=e.sections(p)
     mmap[name]['code_equal']=ref['.text']==sec['.text']
     mmap[name]['compiled_id']=e.bid(ref)
 assert set(mmap)==set(board['mods'])
tab={**k,**exports}
for name,obj in mmap.items():
 obj['board_errors']=' '.join(s for s,c in obj['versions'].items() if tab.get(s)!=c)
 obj['unversioned']=' '.join(obj['unversioned'])
 assert not obj['board_errors'] and not obj['unversioned'],(name,obj['board_errors'],obj['unversioned'])
 assert all(n.replace('-','_') in mmap for n in obj['depends'].split(',') if n),name
needs=sum(len(x['versions']) for x in mmap.values())
assert needs==6902
(C/'providers.json').write_text(json.dumps({'modules':mmap,'old_ex':exports,'builtin':builtin,'built':built}))
columns='name origin filename buildID sha unversioned board_errors depends local code_equal'.split()
with (C/'installed-modules.tsv').open('w') as fp:
 out=csv.DictWriter(fp,fieldnames=columns,delimiter='\t',lineterminator='\n',extrasaction='ignore')
 out.writeheader()
 for n in sorted(mmap):out.writerow(mmap[n])
print('PASS /proc/config.gz; boot=106 vendor=15 loaded',len(mmap),'matched IDs, actual imports='+str(needs),'duplicates=0 missing=0 unversioned=0 mismatched=0')
print('matched build ID vs source build',sum(v.get('compiled_id')==v['buildID'] for v in mmap.values()),'identical .text',sum(v['code_equal'] for v in mmap.values()))
print('outside tree',*[n for n,v in mmap.items() if not v['local']])
print('in tree but different .text',*[n for n,v in mmap.items() if v['local'] and not v['code_equal']])
