from pathlib import Path
import hashlib,re,sys,subprocess as sp,json
C=Path(__file__).resolve().parent;P=C.parents[1]/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from live10 import dual,adb,check,identity,sh
from fbguard import trusted
u,w=dual();sig=identity(u)
check(trusted(sig[1],json.loads((P/'.local-10A.json').read_text())),'target')
ld=C/'system';ld.mkdir(exist_ok=True)
for n in ['libcamera_metadata','libbinder_ndk','libsync','libc++','liblog','libcutils','libui','libutils','libbase']:
 name=n+'.so'; src='/system/lib64/'+name
 path=ld/name
 h=sh(u,'sha256sum '+src).split()[0]
 if not path.exists():
  r=sp.run([adb,'-t',u,'pull',src,str(path)],capture_output=True,timeout=15)
  check(r.returncode==0,name)
 check(hashlib.sha256(path.read_bytes()).hexdigest()==h,'change')
 print(name,h,flush=True)
check(sig==identity(w)==identity(u),'dual')
