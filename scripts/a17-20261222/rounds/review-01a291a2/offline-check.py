"""Check local inputs and both patch directions in scratch space, without ADB or a build."""
from pathlib import Path
import hashlib,sys,tarfile,subprocess,tempfile
def require(ok,why):
    if not ok:raise ValueError(why)
def sha(d):return hashlib.sha256(d).hexdigest()
def lf(b):return b.replace(b'\r\n',b'\n')
here=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
for line in (here/'SHA256SUMS').read_text().splitlines():
    value,path=line.split('  ',1)
    rel=Path(path)
    require(not rel.is_absolute() and '..' not in rel.parts,'unsafe path')
    require(sha((here/rel).read_bytes())==value,path)
def run(name,inputs,patches,expect):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for f,b in inputs.items():
            (d/f).parent.mkdir(parents=True,exist_ok=True)
            (d/f).write_bytes(lf(b))
        def apply(p,reverse):
            for opt in (['--check'],[]):
                subprocess.run(['git','-c','core.autocrlf=false','apply','--whitespace=error',*opt,*(['-R'] if reverse else []),'-'],cwd=d,input=lf(p.read_bytes()),check=True)
        for p in patches:apply(p,False)
        for f,digest in expect.items():require(sha((d/f).read_bytes())==digest,f)
        for p in patches[::-1]:apply(p,True)
        for f,b in inputs.items():require((d/f).read_bytes()==lf(b),f)
        require({str(p.relative_to(d).as_posix()) for p in d.rglob('*') if p.is_file()}==set(inputs),name)
        print('PASS',name,'apply, postimage, rollback')
tc='drivers/usb/typec/tcpm/'
targets={tc+'tcpm.c':'87980b13d422e2a3c6b2ddd4ff78c469c60b6d50aeef8e714d932d6955c76080',tc+'qcom/qcom_pmic_typec_port.c':'d2f1e4910bab7e197f41e326b3f7a05544b29a674afec8789237aabadfa71878',tc+'qcom/qcom_pmic_typec_pdphy.c':'c1e01a28e1b3d3baf115f754a35cd67864135ff8a909d2017bd99cdfa688f754'}
run('power',{f:(root/'round1/board'/f).read_bytes() for f in targets},sorted((here/'power').glob('*.patch')),targets)
f='pps/tb371fc_smb1396_pps.c'
run('PPS',{f:(root/'round1'/f).read_bytes()},[here/'pps/0016-pps-init-rollback.patch'],{f:'bfc602ad702cf13eb7ee57dbe33081fba9267b2e9fe8f08426f7f6ceb9d8b3d3'})
g=root/'TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc'
files=['usb/gadget/Android.bp','usb/gadget/build.sh','usb/gadget/UsbGadget.cpp','rootdir/init.tb371fc.gadget.rc']
run('gadget',{f:(g/f).read_bytes() for f in files},[here/'gadget/usb35-official.patch'],{'usb/gadget/UsbGadget.cpp':'6906a8264980a487e01ed425a1032127207e86fb31670a23cd24ee88f2fb0bed'})
dp='drivers/gpu/drm/msm/dp/'
targets={dp+'dp_ctrl.c':'510916ebcb707655f9403de2cd919451cce37213903e4f11a4516d00bd32930f',dp+'dp_display.c':'fc19bddbd0b6bceee6a3aaa3fca5e2200f0c53c2d8d1c3ef4c2ff68b460ac59b'}
with tarfile.open(root/'round1/ack-61865.tar.gz','r|gz') as tf:
    originals={}
    for item in tf:
        name=item.name.partition('/')[2]
        if name in targets and item.isfile():
            originals[name]=tf.extractfile(item).read()
            if len(originals)==2:break
run('DP',originals,[here/'dp'/n for n in ('36-v2.patch','36-after-v2.patch','36-pm.patch')],targets)
