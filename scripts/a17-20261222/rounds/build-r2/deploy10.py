"""Single-use, host-side boot_a action. No retry and no automatic rollback."""
from fbguard import *
def reconnect(tag):
 start=time.monotonic()
 p=sp.Popen([sys.executable,'-B','-u',str(V.parent/'review-01a291a2/rejoin.py')],stdout=sp.PIPE,stderr=sp.STDOUT)
 try:out,_=p.communicate(timeout=91)
 except sp.TimeoutExpired:
  p.kill();p.wait()
  raise RuntimeError('Android/TLS not verified in first window; preserve device') from None
 for line in out.decode(errors='replace').splitlines():
  if line.startswith(('Wired Android','TLS connect','Dual verified','Wireless debugging disabled')):log(line)
 chk(p.returncode==0,'Android dual route not verified')
 u,w=live.dual()
 sig=identity_check(u,w)
 chk(trusted(sig[1],tag) and sha(bytes.fromhex(tag['salt'])+sig[2].encode())!=tag['session'],'new boot identity')
 while time.monotonic()-start<90:
  if live.sh(u,'getprop sys.boot_completed')=='1' and root(u,'bootctl is-slot-marked-successful 0')=='1':
   log('Android boot_completed + successful A, elapsed %.1fs'%(time.monotonic()-start))
   return u,w
  time.sleep(1)
 raise RuntimeError('not completed in 90s; preserve evidence')
def once():
 chk(sys.argv[1:]==['--apply-10A-07dc014e'],'expect single named release')
 tag=json.loads((V/'.local-10A.json').read_text())
 chk(0<time.time()-tag['epoch']<240,'stale preflight')
 local()
 s=wait_fb(tag)
 fbcheck(s,tag)
 chk(devices()==[s],'transport changed before write')
 chk(sha(IMG.read_bytes())==NEWH and sha(BASE.read_bytes())==BASHS,'input changed')
 with (V/'.10A-attempted').open('x') as f:f.write(str(time.time())+'\n'+NEWH)
 log('flash boot_a start',datetime.datetime.now().isoformat())
 rc,t=call([FB,'-s',s,'flash','boot_a',str(IMG)],timeout=80)
 log('flash return',rc)
 for line in t.splitlines():
  if re.search('Sending|Writing|OKAY|FAILED|Finished|error:',line):log(line.replace(s,'[target]')[:210])
 chk(rc==0 and 'OKAY' in t and 'Writing' in t and 'boot_a' in t and 'FAILED' not in t,'flash not confirmed, no retry')
 chk(getvar(s,'current-slot')=='a','slot changed')
 rc,_=call([FB,'-s',s,'reboot'],timeout=12)
 chk(rc==0,'reboot command result')
 log('normal reboot sent once',datetime.datetime.now().isoformat())
 u,w=reconnect(tag)
 health(u,w,post=True)
 hals(u)
 live.sample(w)
 log('PASS single boot_a update, exact readback plus live module and dual route')
if __name__=='__main__':once()
