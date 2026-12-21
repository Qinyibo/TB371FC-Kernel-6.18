"""Fetch only named files from the locked comparison branch in the user's private archive."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,base64,subprocess as sp,sys
v=Path(__file__).resolve().parent
branch=sys.argv[1]
assert branch in ['c17','test','exp/a17-qpr2-batch3','collab/ack618-usb-bugfix']
g=v/('board-archive.git' if branch in ('c17','test') else 'native.git' if branch=='exp/a17-qpr2-batch3' else 'archive.git')
def git(*a):return sp.check_output(['git.exe','-C',str(g),'--no-lazy-fetch',*a])
commit=git('rev-parse','origin/primary' if g.name=='native.git' else 'origin/'+branch).decode().strip()
dest=v/'compare'/commit[:10]
def single(name):
 assert not name.startswith(('/','\\')) and ':' not in name and '..' not in name.split('/') and '\\' not in name
 name=name if name.startswith('c17/') or name=='AGENTS.md' or branch not in ('c17','test') else 'c17/'+name
 oid=git('rev-parse',commit+':'+name).decode().strip()
 p=dest/name
 if not p.exists():
  blob=json.loads(sp.check_output(['gh.exe','api','repos/Qinyibo/TB371FC-A17-ACK-Archive-20261216/git/blobs/'+oid]))
  data=base64.b64decode(blob['content'])
 else:data=p.read_bytes()
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid
 p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():p.write_bytes(data)
 print(oid,len(data),name,flush=True)
with ThreadPoolExecutor(4) as pool:list(pool.map(single,sys.argv[2:]))
