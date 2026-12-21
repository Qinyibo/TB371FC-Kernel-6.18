from pathlib import Path
import json,hashlib,sys,xml.etree.ElementTree as ET,os,shutil,subprocess as sp,time,concurrent.futures as cf,re
d=Path(__file__).resolve().parent
manifest=ET.parse(d/'manifest-a17.xml')
git=r'C:/Program Files/Git/cmd/git.exe'
env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='NUL',GIT_LFS_SKIP_SMUDGE='1')
projects={p.attrib['path']:p for p in manifest.findall('project')}
def st(key):
 if key=='frameworks/base':return d/'base.git'
 return d/'packs'/(key.replace('/','+ ' ).replace(' ','')+'.git')
def cmd(argv,cwd,wait=900):
 p=sp.run([git,*argv],cwd=cwd,env=env,capture_output=True,timeout=wait)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace').strip()[-420:])
 return p.stdout
def get(key):
 root=st(key);project=projects[key].attrib
 rev=project.get('revision','android17-qpr2-release')
 name=project['name']
 assert re.fullmatch(r'[a-zA-Z0-9._/-]+',name) and '..' not in name
 assert not project.get('remote') or project['remote']=='aosp'
 start=time.time()
 if not root.exists():
  if shutil.disk_usage(d).free < 95*2**30:raise OSError('E: space limit')
  tmp=root.with_name(root.name+'.partial')
  if tmp.exists():raise OSError('prior partial download '+key)
  args=['-c','http.lowSpeedLimit=20480','-c','http.lowSpeedTime=90','-c','http.version=HTTP/1.1','clone','-q','--bare','--depth=1','--no-tags','--single-branch','--branch',rev,'https://android.googlesource.com/'+name,str(tmp)]
  cmd(args,d,2700)
  tmp.rename(root)
 h=cmd(['rev-parse','--verify','HEAD^{commit}'],root).strip().decode()
 assert re.fullmatch('[a-f0-9]{40}',h)
 if key=='frameworks/base':assert h=='008444ab4b0b846a884dcbe6de97d8d5cd4e7451'
 meta=dict(key=key,commit=h,rev=rev,repository=name,bytes=sum(f.stat().st_size for f in (root/'objects/pack').glob('*.pack')))
 (d/'meta'/(root.stem+'.json')).write_text(json.dumps(meta,indent=1))
 return [h,round(meta['bytes']/2**20,3),round(time.time()-start,2)]
def run(keys,tag,num):
 for k in ['packs','meta','logs']:(d/k).mkdir(exist_ok=True)
 with (d/'logs'/(tag+'.txt')).open('x',encoding='utf8') as f,cf.ThreadPoolExecutor(max_workers=num) as pool:
  print('STARTED',len(keys),flush=True)
  tasks={pool.submit(get,key):key for key in keys}
  for ft in cf.as_completed(tasks):
   try:res=ft.result();msg='ok '+tasks[ft]+' '+' '.join(map(str,res))
   except Exception as e:msg='error '+tasks[ft]+' '+repr(e)
   print(msg,file=f,flush=True);print(msg[:116],flush=True)
if __name__=='__main__':
 tag=sys.argv[1]
 keys=(d/(tag+'.list')).read_text(encoding='ascii').split()
 assert len(keys)==len(set(keys)) and all(k in projects for k in keys)
 run(keys,tag,int(sys.argv[2]))
