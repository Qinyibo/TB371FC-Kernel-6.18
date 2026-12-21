"""Module-only gate. Reject any unresolved import, version, provider, namespace, flag or load order drift.
Never derives modpost inputs from binaries. Existing Image and module exports are read for validation only.
"""
from elf64 import *
from collections import Counter
import re,os,subprocess as sp,zlib,json
from pathlib import Path
cwd=Path.cwd()
def digest(p):return sha(Path(p).read_bytes())
def cmp(f,h):check(digest(f)==h,'hash '+str(f))
def verify_inputs():
 cmp('out/.config','c214b7dd12acfec39d8174894101cf713d322674349c0e29f1694202cbb5fd05')
 cmp('original/board.dtb','9e189187afc7e73bc4d55098813db7f092b15ee759b2f1eaf9dc165c5055abe3')
 cmp('original/kernel','edad336f411940bc36f1573cc6941d546f7f2856a275ee4fa03d8e6c47a06e51')
 cmp('original/lib/modules/modules.load','93ee73bc79501201955f65f225d9d64aa66f06f1b9892a92efd0008e9683e9a5')
 cmp('original/lib/modules/modules.dep','e978dbf43503e5132061bd3d3f6204b6b3f2bc39226cf693d688314b5594ccf6')
 cmp('original/lib/modules/led-class-flash.ko','96f7e008cfff62cb460cc64f99b0fbc5e7586c3b15458170a3b0ada1758ad10a')
 cmp('ref0/qcom_pmic_tcpm.ko','0df36908d75176b91800b8d1c994b6ce253e453532e11e8140971593d1962d0b')
 for f in ['ref0/tcpm.ko','original/lib/modules/tcpm.ko']:cmp(f,'02e90a7c8a79a56914da6cec6f353305c171ff81f925894f70c3db70d57ad966')
 check(digest('out/Module.symvers')==digest('ref0/Module.symvers'),'changed modpost output')
 print('Scoped check only. New full Image excluded. Config, DTB, kernel, in-tree reference and load files OK.')
def read_kernel():
 text=Path('out/Module.symvers').read_text()
 tab={r[1]:r for l in text.splitlines() if (r:=l.split('\t'))[2]=='vmlinux'}
 system={line.split()[2]:int(line.split()[0],16) for line in Path('out/System.map').read_text().splitlines() if len(line.split())==3 and line.split()[2] in ('_text','__start___kcrctab')}
 image=Path('out/arch/arm64/boot/Image').read_bytes()
 stock=zlib.decompress(Path('original/kernel').read_bytes(),31)
 off=system['__start___kcrctab']-system['_text']
 anchor=image[off:off+64]
 def scan(data):
  check(data.count(anchor)==1,'ambiguous table')
  end=data.index(anchor)
  names=[]
  p=end
  def string_at(offset):
   ptr=struct.unpack_from('<i',data,offset)[0]+offset
   if ptr<0 or ptr>=len(data):return None
   k=data.find(b'\0',ptr,ptr+512)
   return None if k<0 else data[ptr:k].decode('ascii',errors='replace')
  while p>12:
   p-=12
   name=string_at(p+4)
   if not name or not re.fullmatch('[A-Za-z0-9_.$]+',name) or (names and name>=names[-1][0]):break
   ns=string_at(p+8)
   check(ns is not None,'bad namespace')
   names.append((name,ns))
  n=len(names)
  check(n>15000,'short exports')
  return {name:(struct.unpack_from('<I',data,end+4*i)[0],ns,data[end+4*n+i]) for i,(name,ns) in enumerate(reversed(names))}
 loc=scan(image); live=scan(stock)
 check(set(tab)==set(loc),'modpost/image name mismatch')
 check(all(int(tab[n][0],16)==crc and tab[n][4]==ns for n,(crc,ns,_) in loc.items()),'local export CRC or namespace')
 check(all(live.get(n)==x for n,x in loc.items()),'kernel CRC/namespace/flags mismatch')
 extra=set(live)-set(loc)
 allowed={'tb371fc_kdiag_clear_fb','tb371fc_kdiag_crumb','tb371fc_kdiag_set_fb','tb371fc_kdiag_set_rpmh','tb371fc_kdiag_set_usb_irq','tb371fc_u_serial_kick'}
 check(extra<=allowed,'unexpected additional exports')
 print('stock / local built-ins',len(live),len(loc),'identical common CRC + namespace + flags',len(loc))
 print('excluded from build and not consumed:',sorted(extra))
 return loc,extra
def exported(path,s):
 if not s.get('__ksymtab'):return {}
 env=dict(os.environ,LD_LIBRARY_PATH='/root/tb-host-r2/usr/lib')
 data=sp.check_output(['/root/tb-host-r2/sbin/modprobe','--show-exports',path.resolve()],env=env,text=True)
 entries={n:int(v,16) for v,n in (l.split() for l in data.splitlines())}
 check(len(entries)*4==len(s['__kcrctab']),'module export count '+str(path))
 return entries
def check_modules(new,target='qcom_pmic_tcpm.ko',pd=False,tcpm=None):
 verify_inputs()
 loc,extra=read_kernel()
 fw=Path('original/lib/modules')
 orig=fw/target
 cmp(orig,'601fa45ad2a7e841b8c9c6a20c0a1b68dd8b91fd38220451f36e0540d2792247')
 ref=Path('base-r1',target+'.staged')
 check(ref.read_bytes()==Path('base-r2',target+'.staged').read_bytes(),'reference repeat')
 ctrl=sections(orig);rebuilt=sections(ref)
 check(list(ctrl)==list(rebuilt),'reference sections')
 diff=[n for n in ctrl if ctrl[n]!=rebuilt[n]]
 check(diff in [[],['.note.gnu.build-id']],'reference drift '+repr(diff))
 print('OOT reference vs installed',diff,'original',bid(ctrl),'reference',bid(rebuilt))
 cand=sections(new)
 check(modinfo(ctrl)==modinfo(cand),'modinfo')
 check(bid(ctrl)!=bid(cand) and len(bid(cand))==40,'build ID')
 check(not cand.get('__ksymtab') and not ctrl.get('__ksymtab'),'unexpected module exports')
 check(set(versions(cand))==imports(cand)|{'module_layout'},'unversioned import')
 if not pd:check(versions(ctrl)==versions(cand) and imports(ctrl)==imports(cand),'target import and CRC drift')
 print('candidate id',bid(cand),'sha256',digest(new),'import CRCs including module_layout',len(versions(cand)))
 names=(fw/'modules.load').read_text().splitlines()
 paths={f.name:f for f in fw.glob('*.ko')}
 check(len(paths)==len(names)==106 and set(names)==set(paths),'inventory')
 deps={}
 for line in (fw/'modules.dep').read_text().splitlines():
  mod,others=line.split(':')
  deps[Path(mod).name]=[Path(y).name for y in others.split()]
 check(set(deps)==set(names),'modules.dep inventory')
 providers={n:('kernel',x[0]) for n,x in loc.items()}
 allsyms=set();count=0;checked=0
 table=symbols(Path('out/Module.symvers').read_text())
 for k in names:
  check(all(names.index(dep)<names.index(k) for dep in deps[k]),'late dependency '+k)
  f=new if k==target else tcpm if k=='tcpm.ko' and tcpm else paths[k]
  obj=sections(f);vers=versions(obj)
  exported_by=Counter()
  for n,crc in vers.items():
   check(n not in extra,'diagnostic dependency')
   check(n in providers,'unresolved '+k+' '+n)
   provider,value=providers[n]
   check(crc==value,'ABI '+k+' '+n)
   check(provider=='kernel' or provider in deps[k],'unlisted provider '+provider+' for '+k)
   if k==target:check(n in table and value==table[n],'modpost input mismatch '+n)
   exported_by[provider]+=1
  if k==target or (k=='tcpm.ko' and tcpm):
   previous=sections(paths[k])
   check(modinfo(previous)==modinfo(obj),'metadata drift '+k)
   check(exported(paths[k],previous)==exported(f,obj),'export CRC drift '+k)
   check(imports(obj)|{'module_layout'}==set(vers),'missing version '+k)
   for name,version in vers.items():
    check(name in table and table[name]==version,'wrong modpost import '+name)
   print('load',k,names.index(k)+1,'providers',dict(exported_by),'dependencies',deps[k])
  for n,crc in exported(f,obj).items():
   check(n not in providers,'duplicate export '+n)
   providers[n]=(k,crc)
  allsyms.update(vers);count+=len(vers);checked+=1
 print('PASS',checked,'modules',len(allsyms),'unique imports',count,'versioned bindings across the boot set')
 return {'file':str(new.resolve()),'sha256':digest(new),'original':digest(orig),'buildid':bid(cand)}
if __name__=='__main__':
 f=Path('change-r1/qcom_pmic_tcpm.ko.staged')
 cmp(f,'cff655eba32da900b7d4534e7952378b8c55b00e54f27c4d93dd1c36ef4ed326')
 check(f.read_bytes()==Path('change-r2',f.name).read_bytes(),'candidate repeat')
 for d in ['change-r1','change-r2']:
  cmp(d+'/qcom_pmic_typec_port.c','77fca5b3fe6aa3ecbf97b1c41027d6c247e30cbe1c15761daa65f5d2705cf26b')
 row=check_modules(f)
 manifest={'base':'3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6','modules':{'lib/modules/qcom_pmic_tcpm.ko':row}}
 Path('10A-verified.json').write_text(json.dumps(manifest,indent=2))
