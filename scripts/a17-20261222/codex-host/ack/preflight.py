from pathlib import Path
import json,sys,hashlib,subprocess as sp,shutil,base64
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from pad import *
r=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'kernel'
proof=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')/'gc'
proof.mkdir(exist_ok=True)
def get_live():
    scr=(r/'live23.py').read_text()
    scr=scr[scr.index('d=Pair()'):]
    scr=scr.replace("sp.check_output([ADB,'-t',str(t),'exec-out','su','0','cat','/sys/kernel/notes'],timeout=10)","base64.b64decode(root(t,'base64 /sys/kernel/notes'))")
    scr=scr[:scr.index('dest=')]
    ns=dict(globals(),**{'struct':__import__('struct')})
    exec(compile(scr,'live23.py','exec'),ns)
    return ns['out'],ns['d']
live,d=get_live()
check(d.key==json.loads((proof.parent/'baseline.json').read_text())['gate']['bootTag'],'boot identity')
old=json.loads((R/'hdr23/live-1797814018.json').read_text())
for k in ['version','kernelBuildID','runningModules','vendorModules','kernelConfigSHA','panelCompatible','panelDriver','hwc']:
    check(live[k]==old[k],k+' changed')
print('Live',live['kernelBuildID'],live['panelCompatible'],live['DSI'],flush=True)
dest=proof/'live.json'
if not dest.exists():write(dest,live)
v=here/'vendor-modules'
v.mkdir(exist_ok=True)
for n,h in live['vendorModules'].items():
    check(re.fullmatch(r'[-\w.]+\.ko',n),'module name')
    f=v/n
    if not f.exists():adb('-t',d.u,'pull','/vendor/lib/modules/'+n,f,timeout=90)
    check(hashfile(f)==h,n)
d.verify()
print('Vendor modules',len(list(v.glob('*.ko'))))
ref=json.loads((R/'hdr23/patch-check.json').read_text())
chain=ref['chain'][:3]
git=Path('C:/Program Files/Git/cmd/git.exe')
def apply(tree,patch):
    for args in [['--check'],[],['-R','--check']]:
        sp.run([git,'-c','core.autocrlf=false','apply',*args,patch],cwd=tree,check=True)
    print('Checked',patch.name,flush=True)
with __import__('tempfile').TemporaryDirectory(dir=here) as td:
    tree=Path(td)
    target=Path('drivers/usb/typec/tcpm/tcpm.c')
    (tree/target).parent.mkdir(parents=True)
    shutil.copyfile(r/'check'/target,tree/target)
    for i,row in enumerate(chain):
        patch=OLD/('role03b' if i==2 else 'role03')/row['patch']
        check(hashfile(patch)==row['hash'] and hashfile(tree/target)==row['before'],'role chain '+str(i))
        apply(tree,patch)
        check(hashfile(tree/target)==row['after'],'role candidate')
    check((tree/target).read_bytes()==(r/'tcpm.checked.c').read_bytes(),'tcpm source')
    shutil.copytree(here/'base',tree,dirs_exist_ok=True)
    for i,(name,variant) in enumerate([('0001-dpu-mixer-dspp','owner'),('0002-dpu-sm8250-gamma','gc')]):
        patch=here/(name+'.patch')
        apply(tree,patch)
        for f in (here/variant).rglob('*'):
            if f.is_file():check(f.read_bytes()==(tree/f.relative_to(here/variant)).read_bytes(),str(f.name))
        chain.append({'patch':patch.name,'hash':hashfile(patch),'afterTreeManifest':hashfile(here/(variant+'.sha256')),'check':0,'apply':0,'reverseCheck':0})
    p=proof/'patch-check.json'
    if p.exists():check(json.loads(p.read_text())['chain']==chain,'check chain')
    else:write(p,dict(chain=chain))
print('PREFLIGHT_OK')
