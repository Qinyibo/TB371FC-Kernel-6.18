"""Read exactly five configuration files at a pinned public commit. No branch checkout."""
from pathlib import Path
import concurrent.futures,hashlib,subprocess as sp,re,json,base64
q=Path(__file__).resolve().parent
rev="409241f12bcadf0325ab547db7d0eae5c4808567"
r="Qinyibo/TB371FC-Kernel-6.18"
rows=[s.split('\t') for s in (q/'paths.tsv').read_text().splitlines() if s.startswith('hardware/tb371fc/configs/')]
assert len(rows)==5
def load(e):
 path,git,size=e
 assert re.fullmatch('hardware/tb371fc/configs/(vendor/)?[A-Za-z0-9_.-]+',path)
 target=q/Path(path).name
 if target.is_file():data=target.read_bytes()
 else:
  a=sp.run(['gh.exe','api','repos/'+r+'/contents/'+path+'?ref='+rev],capture_output=True,timeout=33)
  if a.returncode:raise RuntimeError('nonzero GitHub status '+path)
  j=json.loads(a.stdout);assert j['sha']==git and j['size']==int(size)
  data=base64.b64decode(j['content'])
 data.decode('utf8')
 assert len(data)==int(size) and hashlib.sha1(('blob %d\0'%len(data)).encode()+data).hexdigest()==git
 if not target.is_file():
  with target.open('xb') as f:f.write(data)
 return [path,git,int(size),hashlib.sha256(data).hexdigest()]
with concurrent.futures.ThreadPoolExecutor(3) as pool:
 info=list(pool.map(load,rows))
for a in info:print(a[0],a[1][:12],a[2],a[3][:12],flush=True)
(q/'verified.json').write_text(json.dumps({'repo':r,'branch':'config-test','commit':rev,'files':info},indent=2)+'\n')
