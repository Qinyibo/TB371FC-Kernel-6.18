"""Run a single owned, hash-verified offline probe as shell (DRM caps require read-only device access)."""
import sys,secrets,hashlib,json,subprocess as sp,re
from pathlib import Path
q=Path(__file__).resolve().parent; p=q.parent/'build-01a291a2-r2'
sys.path.insert(0,str(p))
from live10 import dual,sh,identity,check,adb
from fbguard import trusted
name=sys.argv[1];expected=sys.argv[2]
check(name in ['17-gpu','23-drm','17-profile','33-read'],'allowed probe')
f=q/(name+'.bin');check(hashlib.sha256(f.read_bytes()).hexdigest()==expected,'host code')
t,w=dual();sig=identity(t)
check(trusted(sig[1],json.loads((p/'.local-10A.json').read_text())) and sig[-1]=='_a','pair')
d='/data/local/tmp/TB-verify-'+secrets.token_hex(9);a=d+'/test'
check(sh(t,'umask 077; mkdir '+d+' && echo created')=='created','fresh directory')
def command(*args,timeout=20):
 return sp.run([adb,'-t',t,*args],capture_output=True,timeout=timeout)
try:
 check(command('push',str(f),a).returncode==0,'upload')
 check(sh(t,'sha256sum '+a).split()[0]==expected,'target hash')
 check(sh(t,'chmod 700 '+a+' && echo ready')=='ready','mode')
 who='su 0 ' if name=='23-drm' else ''
 r=command('shell',who+'timeout 14 '+a)
 print('status',r.returncode)
 print(r.stdout.decode(errors='replace').strip())
 if r.stderr: print(r.stderr.decode(errors='replace')[:260])
 check(r.returncode==0,'probe failure')
finally:
 check(identity(t)==sig==identity(w),'session changed')
 check(sh(t,'test ! -L '+a+' && sha256sum '+a).split()[0]==expected,'cleanup hash')
 check(sh(t,'rm -- '+a+' && rmdir '+d+' && test ! -e '+d+' && echo done')=='done','cleanup')
 print('PASS test executable and empty folder removed')
