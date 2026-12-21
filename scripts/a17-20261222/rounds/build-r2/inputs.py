"""Recover only the selected source objects, without touching either checkout."""
from pathlib import Path
import hashlib,subprocess as sp,sys,re
v=Path(__file__).resolve().parent
g=v/'refs.git'
def git(*a,data=None):
 return sp.run(['git.exe','-C',str(g),'--no-lazy-fetch',*a],check=True,input=data,stdout=sp.PIPE).stdout
def files(branch,folders,match):
 entries={}
 for l in git('ls-tree','-r',branch,*folders).decode().splitlines():
  info,name=l.split('\t')
  if match(name):
   assert info.startswith('100644 blob ') or info.startswith('100755 blob ')
   entries[name]=info.split()[2]
 return entries
def get(entries,base):
 missing=[]
 for n,h in entries.items():
  assert '..' not in n.split('/') and re.fullmatch('[a-zA-Z0-9_./+-]+',n),n
  f=base/n
  if not f.exists():missing.append(h)
 if missing:
  print('requested',len(missing),'local or remote')
 for name,h in entries.items():
  f=base/name
  import base64,json
  local=sp.run(['git.exe','-C',str(v.parent/'TB371FC-Kernel-Evolution'),'--no-lazy-fetch','cat-file','blob',h],stdout=sp.PIPE,stderr=sp.PIPE)
  if local.returncode==0:b=local.stdout
  elif f.exists():b=f.read_bytes()
  else:
   record=json.loads(sp.check_output(['gh.exe','api','repos/Qinyibo/TB371FC-Kernel-Evolution/git/blobs/'+h]))
   b=base64.b64decode(record['content'])
  assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h
  f.parent.mkdir(parents=True,exist_ok=True)
  if not f.exists():f.write_bytes(b)
  assert f.read_bytes()==b
  print(h,name)
if __name__=='__main__':
 a17=files('a17',['patches/ack-61865','patches/peripherals','patches/kernel','patches/touch','patches/display','patches/platform','patches/tb371fc','aosp17/kernel/unified','aosp17/kernel/power','aosp17/patches'],lambda n:bool(re.match(r'patches/(ack-61865/|peripherals/000[1356]|kernel/|touch/|display/000[23578]|platform/0005|tb371fc/0014)|aosp17/kernel/(unified/000[135689]-|power/(m1/(M1-base.diff|sources.sha256)|000[1-9]-))|aosp17/patches/0002-ktz',n)))
 venus=files('venus',['patches/ack-61865'],lambda n:bool(re.search(r'/(0017|0018|0020|0021)-',n)))
 get(a17,v/'board')
 get(venus,v/'venus')
