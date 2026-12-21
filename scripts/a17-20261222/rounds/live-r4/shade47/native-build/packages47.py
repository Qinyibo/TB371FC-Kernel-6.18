from pathlib import Path
import re,hashlib,urllib.request,concurrent.futures as cf
d=Path(__file__).resolve().parent
items=re.findall(r"'http://archive.ubuntu.com/ubuntu/(pool/[^']+)' (\S+) (\d+) SHA256:([a-f0-9]{64})",(d/'apt.plan').read_text())
print('STARTED',len(items),flush=True)
dest=d/'ubuntu';dest.mkdir(exist_ok=True)
def pull(item):
 url,f,n,h=item
 assert '/' not in f and '\\' not in f and '..' not in f and f.endswith('.deb')
 target=dest/f
 if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==h:return True
 for host in ['archive.ubuntu.com','mirrors.edge.kernel.org','us.archive.ubuntu.com','mirrors.tuna.tsinghua.edu.cn']:
  try:
   r=urllib.request.urlopen('https://'+host+'/ubuntu/'+url,timeout=40)
   data=r.read(int(n)+200)
   if len(data)==int(n) and hashlib.sha256(data).hexdigest()==h:
    target.write_bytes(data);return True
  except Exception as e:err=type(e).__name__+' '+str(e)[:60]
 print('failed',f,locals().get('err','length/hash'),flush=True);return False
with cf.ThreadPoolExecutor(max_workers=5) as pool:results=list(pool.map(pull,items))
print('verified',sum(results),'/',len(items),flush=True)
assert items and all(results)
