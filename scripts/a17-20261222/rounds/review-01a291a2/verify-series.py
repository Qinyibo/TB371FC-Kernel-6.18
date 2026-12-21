"""Verify candidate on three LF-normalized base files. No edits to the source tree."""
from pathlib import Path
import hashlib, tempfile, subprocess
v=Path(__file__).resolve().parent
r=v.parent/'round1'
o=v.parent/'review-01a28ecc'
d=Path('drivers/usb/typec/tcpm')
inputs=[d/'tcpm.c',d/'qcom/qcom_pmic_typec_port.c',d/'qcom/qcom_pmic_typec_pdphy.c']
patches=[next((r/'charge' if i==10 else o).glob(f'{i:04}-*.patch')) for i in range(10,16)]
def lf(p):return p.read_bytes().replace(b'\r\n',b'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
with tempfile.TemporaryDirectory(dir=v) as tmp:
    root=Path(tmp)
    for f in inputs:
        (root/f).parent.mkdir(parents=True,exist_ok=True)
        (root/f).write_bytes(lf(r/'board'/f))
    def apply(p,rev=False):
        for check in (True,False):
            subprocess.run(['git','-c','core.autocrlf=false','apply','--whitespace=error',*(['-R'] if rev else []),*(['--check'] if check else []),'-'],input=lf(p),cwd=root,check=True)
    for p in patches:
        apply(p)
        print(sha(lf(p)),p.name)
    for f in inputs:
        actual=(root/f).read_bytes()
        assert actual==lf(v/'host10B/usb-post15'/f)
        print(sha(actual),f)
    for p in reversed(patches):apply(p,True)
    for f in inputs:assert (root/f).read_bytes()==lf(r/'board'/f)
    print('PASS full forward, target hash and actual reverse on 3 files')
