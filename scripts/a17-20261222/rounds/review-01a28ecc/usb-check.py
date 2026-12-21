"""Run from a new empty directory with Python>=3.10, git, cc and c++.
python3 /path/to/review-01a28ecc/usb-check.py /path/to/TB371FC-Repair-1219
No ADB or device writes. HOST ONLY. Does not produce an Android binary.
"""
from pathlib import Path
import hashlib,os,shlex,subprocess as sp,sys
base=Path(sys.argv[1]).resolve()
r=base/'round1'
e=Path(__file__).resolve().parent
scratch=Path.cwd()
if any(scratch.iterdir()) or not __debug__:raise SystemExit('Use empty scratch and enable assertions')
def expect(p,h):
 if hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError(str(p))
def call(*cmd,**kw):
 sp.run(list(map(str,cmd)),check=True,**kw)
def git(*args,**kw):
 call('git','-c','core.autocrlf=false','apply',*args,**kw)
def apply(root,patch):
 for flags in [('--check',),()]:git(*flags,'--whitespace=error',patch,cwd=root)
 git('--check','-R',patch,cwd=root)
def host(name,cpp=False,flags=()):
 cc=shlex.split(os.getenv('CXX','c++') if cpp else os.getenv('CC','cc'))
 opts=['-std=c++20','-Wall','-Wextra','-Werror','-pthread'] if cpp else ['-std=gnu11']
 exe=scratch/(name+('.exe' if os.name=='nt' else ''))
 call(*cc,*opts,'-O0',*flags,name+('.cpp' if cpp else '.c'),'-o',exe)
 call(exe,timeout=60)
expect(r/'power-test.py','5637fb7df05812cd815839d0a898c39ffc7b36989e7d4d9bbe441d222774d9d8')
expect(r/'charge/0010-typec-contract-priority.patch','125a08f0b5ef8e4cb3b79f29ec1bb18bc3d739b7a3bfc8a89c0e72e376599a56')
call(sys.executable,e/'usb-replay.py',r)
kernel=scratch/'usb-tcpm-check'
apply(kernel,e/'0013-pd-rx.patch')
call(sys.executable,e/'test-rx.py',r,kernel)
call(sys.executable,e/'pd-pair.py',r,kernel)
rel=Path('aosp17/device/lenovo/tb371fc')
board=scratch/'usb-device-check'
g=board/'usb/gadget'
g.mkdir(parents=True)
(board/'rootdir').mkdir()
for part in ('UsbGadget.cpp','build.sh','Android.bp','usb-gadget.rc','usb-gadget.xml','sepolicy/hal_usb_gadget_default.te','sepolicy/file_contexts','sepolicy/genfs_contexts','android.hardware.usb.device.xml'):
 f=g/part
 f.parent.mkdir(exist_ok=True)
 f.write_bytes((r/'ug03'/rel/'usb/gadget'/part).read_text().encode())
init=Path('rootdir/init.tb371fc.gadget.rc')
(board/init).write_bytes((base/'TB371FC-Kernel-Evolution'/rel/init).read_text().encode())
expect(board/init,'e3f00fffc274754b820ed4d3f4c34e3743a8f6df615e111be2273d3e0648597f')
expect(g/'UsbGadget.cpp','6da84a1ec474741d2a0072903b862e913bb306880ee7846f1380927da05fa8d2')
apply(board,e/'ug03-rndis.patch')
expect(g/'UsbGadget.cpp','e6366a132210314096e66466a9049b1c7b491d5d65dece63efe54ae977603af0')
orig=base/'handoff-20261219/usb-rndis'
assert (board/init).read_text()==(orig/init.name).read_text()
call(sys.executable,e/'test-gadget.py',orig/'UsbGadget.cpp')
Path('gadget-host.cpp').rename('gadget-before.cpp')
def recovery(name):
 call(sys.executable,e/'test-gadget.py',g/'UsbGadget.cpp')
 call(sys.executable,e/'usb-gadget-failure.py','gadget-host.cpp')
 Path('gadget-recovery.cpp').rename(name+'.cpp')
recovery('stale-before')
apply(board,e/'usb35-rebind.patch')
expect(g/'UsbGadget.cpp','6906a8264980a487e01ed425a1032127207e86fb31670a23cd24ee88f2fb0bed')
recovery('gadget-final')
original=base/'TB371FC-Kernel-Evolution'/rel
target=scratch/'usb-official-check'
target.mkdir()
def snapshot(d):return {p.relative_to(d):p.read_bytes() for p in d.rglob('*') if p.is_file()}
wanted=snapshot(board)
assert len(wanted)==10
for f in wanted:
 src=original/f
 if not src.is_file():
  assert f.as_posix() in ('usb/gadget/sepolicy/genfs_contexts','usb/gadget/sepolicy/hal_usb_gadget_default.te')
  continue
 (target/f).parent.mkdir(exist_ok=True,parents=True)
 (target/f).write_bytes(src.read_bytes().replace(b'\r\n',b'\n'))
baseline=snapshot(target)
patch=e/'usb35-official.patch'
apply(target,patch)
assert snapshot(target)==wanted
git('-R',patch,cwd=target)
assert snapshot(target)==baseline
print('PASS 10 native files identical from both bases, official delta reverses cleanly')
if '--prepare-only' in sys.argv:raise SystemExit(0)
for name in ['check-rp','rx','board','joined']:host(name)
host('gadget-before',True,['-DBASELINE'])
host('stale-before',True,['-DSTALE'])
host('gadget-final',True)
print('Running 10 more iterations',flush=True)
for _ in range(10):call(scratch/('gadget-final.exe' if os.name=='nt' else 'gadget-final'),timeout=15,stdout=sp.DEVNULL)
print('Host checks complete. Inspect joined direct->5V for retained allowance and AICL. Not release acceptance.')

