"""Read module IDs and whitelisted delivery state, without network or device identifiers."""
import sys,json,hashlib,re,subprocess as sp
from pathlib import Path
Q=Path(__file__).resolve().parent
P=Q.parents[1]/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from live10 import sh,dual,check,identity,adb
from fbguard import trusted
u,w=dual();sig=identity(w)
check(trusted(sig[1],json.loads((P/'.local-10A.json').read_text())),'different tablet')
def su(s):
 check("'" not in s,'quote')
 a=sp.run([adb,'-t',u,'shell',"su 0 sh -c '"+s+"'"],timeout=32,capture_output=True)
 check(a.returncode==0,'exec failure')
 return a.stdout.decode().strip().replace('\r','')
cfg=su('zcat /proc/config.gz | sha256sum').split()[0]
check(cfg==hashlib.sha256((Q/'installed.config').read_bytes()).hexdigest(),'different config')
mods={}
for row in su(r'''for n in $(cut -d" " -f1 /proc/modules);do
 f=/sys/module/$n/notes/.note.gnu.build-id
 test -r "$f" || exit 3
 echo $n $(od -An -tx1 "$f" | tr -d " \n")
done''').splitlines():
 name,note=row.split()
 check(bool(re.fullmatch('[a-zA-Z0-9_]+',name)) and len(note)==72 and name not in mods,'module id')
 mods[name]=note[32:]
vendors={}
for row in su("sha256sum /vendor/lib/modules/*.ko").splitlines():
 sha,file=row.split();name=Path(file).name
 check(re.fullmatch('[a-zA-Z0-9_.-]+[.]ko',name) and len(sha)==64,'vendor hash')
 vendors[name]=sha
check(len(vendors)==15 and len(mods)==121,'unexpected inventory')
check(sig==identity(u)==identity(w),'boot changed')
(Q/'runtime-mods.json').write_text(json.dumps({'config':cfg,'mods':mods,'vendor':vendors},sort_keys=True,indent=1)+'\n')
print('PASS /proc/config.gz',cfg,'active',len(mods),'vendor',len(vendors))
