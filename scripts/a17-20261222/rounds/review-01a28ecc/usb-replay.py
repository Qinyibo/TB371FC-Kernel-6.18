"""Run in an empty build directory: python3 /path/to/review-01a28ecc/usb-replay.py /path/to/round1
Uses only local snapshots. Never edits the base, never installs a driver."""
from pathlib import Path
import hashlib,subprocess as sp,sys
r=Path(sys.argv[1]).resolve()
e=Path(__file__).resolve().parent
dst=Path('usb-tcpm-check')
dst.mkdir()
q=Path('drivers/usb/typec/tcpm/qcom')
(dst/q).mkdir(parents=True)
for f in (r/'board'/q).iterdir():
 if f.name=='Makefile' or f.suffix in ('.h','.c'):
  (dst/q/f.name).write_bytes(f.read_text().encode())
def apply(p):
 data=p.read_text().encode()
 for opt in [['--check'],[]]:
  sp.run(['git','-c','core.autocrlf=false','apply',*opt,'--whitespace=error','-'],cwd=dst,input=data,check=True)
 print(p.name,hashlib.sha256(data).hexdigest())
apply(r/'charge/0010-typec-contract-priority.patch')
for f in ('qcom_pmic_typec_port.c','qcom_pmic_typec_pdphy.c'):
 assert (dst/q/f).read_text()==(r/'charge'/f).read_text()
apply(e/'0011-detach.patch')
apply(e/'0012-default-rp.patch')
port=dst/q/'qcom_pmic_typec_port.c'
assert hashlib.sha256(port.read_bytes()).hexdigest()=='c1229d4eecb9dd480daf7ce7a15bda64147f37cd3d19495e43f01d34b33ef829'
sp.run([sys.executable,str(e/'test-rp.py'),str(r),str(port)],check=True)
print('PASS line-normalized application and port hash. Compile check-rp.c to exercise its host cases.')
