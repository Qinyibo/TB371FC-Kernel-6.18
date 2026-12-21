from pathlib import Path
import sys,json,xml.etree.ElementTree as ET,shutil,subprocess as sp,os,hashlib,re,time,tempfile
base=Path('/work')
storage=Path('<WSL_USER_HOME>/a17')
storage.mkdir(exist_ok=True)
staged=storage/'stamps'
staged.mkdir(exist_ok=True)
r=Path('/input')
manifest=ET.parse(r/'manifest-a17.xml')
p={e.get('path'):e for e in manifest.findall('project')}
stamp=lambda k:staged/(k.replace('/','+')+'.json')
def safe(k):
 if not re.fullmatch('[a-zA-Z0-9._+/-]+',k) or '..' in k.split('/') or k.startswith('/'):raise RuntimeError('unsafe manifest path')
def one(f):
 m=json.loads(f.read_text())
 k=m['key'];safe(k)
 assert k in p and p[k].get('name')==m['repository']
 if stamp(k).exists():
  assert json.loads(stamp(k).read_text())['commit']==m['commit']
  return
 parent=Path(k).parent
 while parent!=Path('.'):
  if str(parent) in p and not stamp(str(parent)).exists():
   print('await-parent',k,parent,flush=True);return
  parent=parent.parent
 start=time.monotonic()
 pack=r/('base.git' if k=='frameworks/base' else 'packs/'+k.replace('/','+')+'.git')
 assert pack.is_dir()
 dest=base/k
 assert dest.resolve().is_relative_to(base)
 if dest.exists() or dest.is_symlink():
  raise RuntimeError('nonempty checkout target: '+k)
 work=Path(tempfile.mkdtemp(prefix='stage-',dir=storage))
 tree=work/'tree';tree.mkdir()
 env=dict(os.environ,GIT_INDEX_FILE=str(work/'index'),GIT_LFS_SKIP_SMUDGE='1',GIT_TERMINAL_PROMPT='0')
 def git(*arg):
  return sp.check_output(['git','-c','core.autocrlf=false','-c','core.symlinks=true','--git-dir='+str(pack),'--work-tree='+str(tree),*arg],cwd=tree,env=env)
 assert git('rev-parse','HEAD^{commit}').decode().strip()==m['commit']
 git('read-tree','--reset','HEAD')
 sz=git('ls-files','-z').count(b'\x00')
 git('checkout-index','-a')
 assert (work/'index').is_file()
 if k=='frameworks/base':
  scene=tree/'packages/SystemUI/compose/features/src/com/android/systemui/scene/ui/composable/SceneContainer.kt'
  assert hashlib.sha256(scene.read_bytes()).hexdigest()=='9cf5c0e34fc58254a28756f1dc662edcd89369bfdf78dc5597c33c879fb00e27'
 dest.parent.mkdir(parents=True,exist_ok=True)
 assert not dest.exists()
 tree.rename(dest)
 for node in p[k]:
  src=node.get('src');dst=node.get('dest')
  safe(src);safe(dst)
  a=dest/src;z=base/dst
  assert a.exists() and a.resolve().is_relative_to(base) and z.parent.resolve().is_relative_to(base)
  z.parent.mkdir(exist_ok=True,parents=True)
  assert not z.is_symlink() and not z.exists()
  if node.tag=='linkfile':z.symlink_to(os.path.relpath(a,z.parent))
  elif node.tag=='copyfile':shutil.copyfile(a,z)
  else:raise ValueError(node.tag)
 (work/'index').unlink();work.rmdir()
 stamp(k).write_text(json.dumps(m,indent=2))
 print('checked',k,sz,round(time.monotonic()-start,1),flush=True)
selected=sys.argv[1:]
queue=sorted((r/'meta').glob('*.json'),key=lambda f:(str(f.stem).count('+'),f.stem))
for f in queue:
 if selected and json.loads(f.read_text())['key'] not in selected:continue
 one(f)
print('TOTAL',len(list(staged.glob('*.json'))),'staged',flush=True)
