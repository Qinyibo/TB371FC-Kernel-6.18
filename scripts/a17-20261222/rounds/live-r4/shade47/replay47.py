"""Usage: python -B replay47.py <path to pristine frameworks/base>. No writes to the source tree."""
import hashlib,os,sys,shutil,subprocess as sp,tempfile,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
repo=Path(sys.argv[1]).resolve(strict=True)
if __name__!='__main__':raise RuntimeError('script only')
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def run(args,**kw):sp.run(args,check=True,**kw)
inputs=[Path('packages/SystemUI')/s for s in [
 'compose/features/src/com/android/systemui/scene/ui/composable/SceneContainer.kt',
 'src/com/android/systemui/scene/domain/interactor/DisabledContentInteractor.kt',
 'src/com/android/systemui/scene/ui/view/SceneWindowRootView.kt']]
patches=['diagnostics-only.patch','0001-SystemUI-scope-shade-actions.patch']
h={row.split()[1]:row.split()[0] for row in (here/'inputs.sha256').read_text().splitlines()}
with tempfile.TemporaryDirectory(dir=here) as tmp:
 r=Path(tmp)
 for name in inputs:
  a=repo/name
  if digest(a)!=h[a.name]:raise ValueError('Source mismatch: '+str(a))
  shutil.copyfile(a,r/a.name)
  (r/'pristine'/name).parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(a,r/'pristine'/name)
 d=r/'tools';d.mkdir()
 for tool in ('assemble_cases.py','pointer.py','LayoutHarness.txt','buildhost.py'):
  shutil.copyfile(here/tool,d/tool)
 (d/'lib').mkdir()
 for name in ['compiler-1.5.8.1.jar','runtime-desktop-1.6.0.jar','collection-jvm-1.5.0.jar','atomicfu-jvm-0.23.2.jar','kotlinx-coroutines-core-jvm-1.7.3.jar']:
  src=here/'lib'/name
  if digest(src)!=h[name]:raise ValueError('dependency mismatch '+name)
  shutil.copyfile(src,d/'lib'/name)
 for n in patches:
  a=here/n
  if digest(a)!=h[n]:raise ValueError('patch mismatch '+n)
  for rev in (False,True):
   for check in (True,False):
    run(['git','-c','core.autocrlf=false','apply','--whitespace=error-all']+(['-R'] if rev else [])+(['--check'] if check else [])+[str(a)],cwd=r/'pristine')
   if not rev and n==patches[-1]:
    run([sys.executable,'-B',d/'assemble_cases.py',r/'SceneContainer.kt',r/'pristine'/inputs[0]])
    run([sys.executable,'-B',d/'buildhost.py','Extracted'])
   if rev:
    for name in inputs:
     if digest(r/'pristine'/name)!=h[name.name]:raise ValueError('reverse failed')
 run([sys.executable,'-B',d/'pointer.py'])
 run([sys.executable,'-B',d/'buildhost.py','Pointer'])
 for f in inputs:
  if digest(repo/f)!=h[f.name]:raise ValueError('source changed independently')
print('All host checks passed. This does not build or install SystemUI.')
