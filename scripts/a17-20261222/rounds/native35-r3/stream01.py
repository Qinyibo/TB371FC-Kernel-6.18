"""Wired native ADB sync path. No compression, no retries. Wireless is for observation only."""
from pathlib import Path
import sys,subprocess as sp,time,re,hashlib,secrets,random,json,shutil,os,datetime
Q=Path(__file__).resolve().parent
P=Q.parent/'build-01a291a2-r2';sys.path.insert(0,str(P))
from live10 import dual,identity,check,sh,adb
from fbguard import trusted
u,w=dual();sig=identity(w)
check(trusted(sig[1],json.loads((P/'.local-10A.json').read_text())),'pair')
def cmd(t,s,sec=9):
 x=sp.run([adb,'-t',t,'shell',s],capture_output=True,timeout=sec)
 check(x.returncode==0,'shell failed')
 return x.stdout.decode(errors='replace').strip()
def gate():
 check(identity(w)==sig==identity(u),'same pair')
 m=cmd(w,"su 0 sh -c 'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode} /sys/class/drm/card*-DP-*/status /sys/class/udc/*/state /config/usb_gadget/g1/idProduct /sys/class/power_supply/mm8013/{capacity,temp}'").splitlines()
 check(m[:6]==['[sink]','host [device]','default','disconnected','configured','0x4ee7'],'not wired adb direct')
 check(int(m[6])>=15 and 100<=int(m[7])<400,'power')
def screen():
 return cmd(w,'dumpsys power | grep "^  mWakefulness="').split('=')[-1]
def stamp():
 return datetime.datetime.now().isoformat(timespec='seconds')
def status(t):
 stat=r'''su 0 sh -c 'cd /sys/kernel/debug/usb/a600000.usb || exit 2
echo -n "irq="; grep -w dwc3 /proc/interrupts | awk "{s=0;for(i=2;i<=9;i++)s+=\$i;print s}"
echo -n "link=";cat link_state
cat /sys/class/udc/*/{state,current_speed} /sys/bus/platform/devices/a600000.usb/power/runtime_status
for ep in ep1out ep1in; do echo -n "$ep-hwo="; grep -Ec ",1[[:space:]]*(<.*)?$" $ep/trb_ring || true;done
echo -n "sleep=";cat /sys/power/suspend_stats/success
echo -n "fail=";cat /sys/power/suspend_stats/fail
cat /sys/class/power_supply/mm8013/{capacity,temp}
' '''
 return ' '.join(cmd(t,stat).split())
def log(*x):print(stamp(),*x,flush=True)
N=2**30;D=Q/'stream01';D.mkdir(exist_ok=True);M=D/'test.json'
def digest(f):
 h=hashlib.sha256()
 with f.open('rb') as r:
  for b in iter(lambda:r.read(2**20),b''):h.update(b)
 return h.hexdigest()
def make():
 check(not M.exists(),'prior sample')
 check(shutil.disk_usage(Q).free>4*N,'host space')
 space=int(cmd(u,'df -k /sdcard/Download').splitlines()[-1].split()[3])*1024
 check(space>4*N,'tablet space')
 log('free tablet MiB',space//2**20,'host MiB',shutil.disk_usage(Q).free//2**20)
 token='TB01-'+secrets.token_hex(7)
 src=D/(token+'.bin');rng=random.Random(37101001)
 with src.open('xb') as f:
  for _ in range(1024):f.write(rng.randbytes(2**20))
 check(src.stat().st_size==N,'size')
 h=digest(src)
 with M.open('x') as f:json.dump({'id':token,'n':N,'sha':h},f)
 log('created host file',N,h)
gate()
mode=sys.argv[1];check(mode in ['first','next','check','cleanup'],'bad mode')
if mode=='first':make()
m=json.loads(M.read_text());id=m['id'];check(re.fullmatch(r'TB01-[a-f0-9]{14}',id) and m['n']==N,'run id')
src=D/(id+'.bin');root='/sdcard/Download/'+id;remote=root+'/'+src.name
check(src.stat().st_size==N and digest(src)==m['sha'],'host input')
def checkremote():
 check(identity(u)==sig,'unit')
 check(cmd(u,f'test -d {root} && test ! -L {root} && test -f {remote} && test ! -L {remote} && stat -c %s {remote}')==str(N),'not a full regular file')
 h=cmd(u,'sha256sum '+remote,60).split()[0];check(h==m['sha'],'tablet digest')
 log('tablet sha256',h)
if mode=='cleanup':
 checkremote()
 check(cmd(u,f'test -d {root} && test ! -L {root} && test ! -L {remote} && rm -- {remote} && rmdir {root} && test ! -e {root} && echo removed')=='removed','cleanup mismatch')
 check(cmd(w,'test ! -e '+root+' && echo absent')=='absent','absence')
 log('PASS removed one verified sample and empty test folder')
 raise SystemExit
if mode=='check':
 checkremote();log(status(w));raise SystemExit
label=sys.argv[2];wanted=sys.argv[3]
check(re.fullmatch('[a-z0-9-]{1,24}',label) and wanted in ('Awake','Asleep'),'test name')
dst=D/(label+'-'+src.name)
check(not dst.exists(),'do not overwrite local sample')
check(screen()==wanted,'screen condition')
log('before',wanted,status(w))
if mode=='first':
 check(cmd(u,f'test -d /sdcard/Download && test ! -e {root} && mkdir {root} && test ! -e {remote} && echo ready')=='ready','test folder collision')
else:
 checkremote()
 check(cmd(u,f'test ! -L {remote} && rm -- {remote} && test ! -e {remote} && echo empty')=='empty','prior own sample')
def transfer(op,local):
 gate()
 before=screen()
 check(before==wanted,'screen changed')
 push=op=='push'
 pair=[str(local),remote] if push else [remote,str(local)]
 log('start',op,'-Z',N,'screen',before)
 start=time.monotonic()
 p=sp.Popen([adb,'-t',u,op,'-Z',*pair],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
 last=0;mark=start;peak=0
 try:
  while p.poll() is None:
   try:p.wait(timeout=2.25)
   except sp.TimeoutExpired:pass
   if p.poll() is not None:break
   n=int(cmd(w,f'stat -c %s {remote} 2>/dev/null || echo 0',5).splitlines()[-1]) if push else (local.stat().st_size if local.exists() else 0)
   now=time.monotonic()
   if n>last:mark=now
   peak=max(peak,now-mark)
   log(op,'B',n,'MiB/s',round(n/(now-start)/2**20,2),status(w))
   check(now-mark<18 and now-start<210,'stalled, preserve evidence')
   last=n
  d=time.monotonic()-start
  check(p.returncode==0,'native adb failed rc='+str(p.returncode))
  log('complete',op,N,'seconds',round(d,3),'MiB/s',round(N/d/2**20,2),'screen',screen(),'idle_sample_s',round(peak,1))
  log('after',status(w))
 except Exception:
  if p.poll() is None:p.terminate();p.wait(timeout=6)
  try:log('exception',status(w))
  except Exception:pass
  raise
transfer('push',src)
checkremote()
transfer('pull',dst)
check(dst.stat().st_size==N and digest(dst)==m['sha'],'host digest')
log('PASS',label,'continuous 1 GiB both ways',m['sha'],'screen',screen())
