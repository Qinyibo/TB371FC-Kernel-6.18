from pathlib import Path
import hashlib,zipfile,sys,subprocess,shutil,tempfile
v=Path(__file__).resolve().parent
root=v.parent
o=root/'review-01a28ecc'
out=Path(sys.argv[1])
out.mkdir(exist_ok=True)
files={}
def add(dst,f):
    b=f.read_bytes()
    b.decode('utf-8')
    assert dst not in files
    files[dst]=b
for i in range(10,16):
    p=next((root/'round1/charge' if i==10 else o).glob(f'{i:04}-*.patch'))
    add('power/'+p.name,p)
add('gadget/usb35-official.patch',o/'usb35-official.patch')
add('pps/0016-pps-init-rollback.patch',v/'0016-pps-init-rollback.patch')
for name in ['36-v2.patch','36-after-v2.patch','36-pm.patch']:add('dp/'+name,v/name)
for name in ['01-byte-test.py','rejoin.py','36-pm-test.py','36-test.py','test-teardown.py','35-abi.py','35-sdk37.sh','build.sh','36-build.sh']:
    add('tests/'+name,v/name)
add('tests/host10C/fault-test.py',v/'host10C/fault-test.py')
for name in ['test-gadget.py','usb-gadget-failure.py','test-rp.py','pd15-replay.py','pd-pair.py','pd-transition-test.py']:
    add('tests/existing/'+name,o/name)
for name in ['10A.md','10B.md','10C.md','35.md']:add('notes/'+name,v/name)
add('README.md',v/'USB-验收记录.md')
add('offline-check.py',v/'offline-check.py')
files['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+p+'\n' for p,b in sorted(files.items())).encode()
for k,b in files.items():
    if k.endswith('.py'):compile(b,k,'exec')
    assert b'PRIVATE KEY-----' not in b and b'HA1W' not in b and b'192.168.' not in b,k
bundle=out/'TB371FC-USB-review.zip'
with zipfile.ZipFile(bundle,'w') as z:
    for name,b in sorted(files.items()):
        i=zipfile.ZipInfo(name,date_time=(2026,12,20,0,0,0))
        i.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(i,b)
with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(bundle) as z:
    assert z.testzip() is None
    z.extractall(td)
    subprocess.run([sys.executable,'-B','offline-check.py',str(root)],cwd=td,check=True)
shutil.copyfile(v/'USB-验收记录.md',out/'TB371FC-USB.md')
print('PASS',len(files),'entries',hashlib.sha256(bundle.read_bytes()).hexdigest())
