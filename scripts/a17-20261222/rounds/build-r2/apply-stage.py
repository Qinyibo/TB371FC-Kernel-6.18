"""Compose a focused diagnostic ACK build. No image or flash output."""
from pathlib import Path
import subprocess as sp,hashlib,sys
b=Path.cwd().resolve()
v=Path(__file__).resolve().parent
p=b/'patches-src/patches'
a=b/'patches-src/aosp17'
u=a/'kernel/unified'
power=a/'kernel/power'
src=b/'src'
def sha(data):return hashlib.sha256(data).hexdigest()
def ap(folder,pat):
 files=list(folder.glob(pat))
 if len(files)!=1:raise RuntimeError(pat)
 f=files[0];data=f.read_bytes().replace(b'\r\n',b'\n')
 print('applying',sha(data),f.relative_to(b),flush=True)
 args=['patch','--batch','--forward','--fuzz=0','--no-backup-if-mismatch','-p1']
 for extra in (['--dry-run'],[]):
  r=sp.run(args+extra,input=data,cwd=src,stdout=sp.PIPE,stderr=sp.STDOUT)
  if r.returncode:print(r.stdout.decode());raise SystemExit(r.returncode)
def check(x,why):
 if not x:raise RuntimeError(why)
if sys.argv[1]=='board':
 for pat in ['ack-61865/0001-*','ack-61865/0002-*','display/0005-*','display/0007-backlight*','display/0008-*','peripherals/0005-*','peripherals/0006-*','ack-61865/0016-*','kernel/0014-*','platform/0005-*','ack-61865/0008-*','ack-61865/0009-*','ack-61865/0012-*','ack-61865/0011-*']:
  ap(p,pat)
 # The ACK port appended the option after the original backlight menu.
 f=src/'drivers/video/backlight/Kconfig'
 s=f.read_text()
 i=s.index('config BACKLIGHT_TB371FC_KTZ8866\n')
 j=s.index('endif # BACKLIGHT_CLASS_DEVICE',i)
 text=(v.parent/'review-01a291a2/ack-fix-ktz.sh').read_text().split('block = """',1)[1].split('"""',1)[0].replace('\\t','\t')
 check(text.startswith('config BACKLIGHT_TB371FC_KTZ8866\n') and text.count('\n')==7,'ktz block')
 f.write_text((s[:i]+s[j:]).rstrip()+'\n\n'+text)
 f=src/'drivers/video/backlight/tb371fc-ktz8866.c'
 t=f.read_text(); x='ret = gpiod_set_value_cansleep(bl->enable->desc[index], 1);'
 check(t.count(x)==1,'ktz gpio')
 f.write_text(t.replace(x,x.replace('gpiod_set_value_cansleep','gpiod_direction_output')))
 for k in [1,3,5,6,8,9]:ap(u,f'{k:04}-*')
 ap(power,'0001-*')
 ap(power,'m1/M1-base.diff')
 q=src/'drivers/usb/typec/tcpm/qcom'
 sp.run(['sha256sum','-c',str(power/'m1/sources.sha256')],cwd=q,check=True)
 for k in range(2,10):ap(power,f'{k:04}-*')
 for f in q.iterdir():
  if f.name=='Makefile' or f.suffix in ('.h','.c'):
   ref=v.parent/'round1/board/drivers/usb/typec/tcpm/qcom'/f.name
   check(f.read_bytes()==ref.read_bytes().replace(b'\r\n',b'\n'),f.name)
 print('PASS PMIC input set')
 for k in [17,18,20,21]:ap(b/'venus',f'{k:04}-*')
 print('PASS board series for diagnostic build')
