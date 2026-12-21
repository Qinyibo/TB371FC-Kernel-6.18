from pathlib import Path
import runpy,sys,tarfile,contextlib,io,hashlib
v=Path(__file__).resolve().parent
o=v.parent/'review-01a28ecc'
with tarfile.open(o/'usb22-inputs.tgz') as a:
    cfg=a.extractfile('build/live.gz').read()
assert hashlib.sha256(cfg).hexdigest()=='7c85d5901f4388a8689b924200dd879eb8455889ce828d444045b47f1cdd543a'
(v/'live.gz').write_bytes(cfg)
sys.argv=[str(o/'usb-abi.py'),'E:/TB371FC-Recovered-20261217/boot-qmp01-31657984.img',str(v/'live.gz')]
with contextlib.redirect_stdout(io.StringIO()):
    ctx=runpy.run_path(sys.argv[0])
note=bytes.fromhex(' '.join((v/'04-live.log').read_text().splitlines()[1:4]))
matches=[(k,ctx['sections'](b)['.note.gnu.build-id']) for k,b in ctx['mods'].items() if 'qmp' in k and 'combo' in k and k.endswith('.ko')]
assert len(matches)==1 and matches[0][1]==note
print('PASS QMP01',matches[0][0],note[16:].hex())
