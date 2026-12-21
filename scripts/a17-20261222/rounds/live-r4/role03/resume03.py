"""Single post-write boot only, after the known unsupported fastboot fetch. Contains no flash or slot mutation."""
from device03 import A,R,NEW,TAG,FB,local,owner,devices,var,trusted,check,android,call,log,sha
import datetime,re,time,sys,json
def review():
 owner();local()
 tag=json.loads(TAG.read_text())
 delta=time.time()-float((A/'.write-role03-once').read_text())
 log('observed seconds since write marker',round(delta,2))
 out=(A/'write.log').read_text()
 ref=(R/'native35-01a291a2-r3/torch26/write.log').read_text(encoding='utf-16')
 def warnings(s):return [r.strip() for r in s.splitlines() if re.search('fail|error',r,re.I) and not r.startswith('STOP RuntimeError')]
 warn=warnings(out)
 check(len(warn)==2 and warn==warnings(ref[ref.index('Fetching super'):ref.index('Sending \'boot_a\'')]) and 'fetch:super:' in warn[0] and 'unknown command' in warn[0] and 'first 1048576 bytes of super' in warn[1],'different fastboot warning')
 log('Read-only fetch unsupported identical to LED26:',*warn)
 lines=[r.strip() for r in out.splitlines() if r.strip()]
 check(sum('Writing' in r for r in lines)==1 and sum('Sending' in r for r in lines)==1,'not a unique write')
 check(re.fullmatch(r"Sending 'boot_a' \("+str(NEW[1]//1024)+r" KB\)\s+OKAY \[\s*[0-9.]+s\]",lines[-4]) and re.fullmatch(r"Writing 'boot_a'\s+OKAY \[\s*[0-9.]+s\]",lines[-3]) and lines[-2].startswith('Finished. Total time:') and lines[-1].startswith('STOP RuntimeError verify result'),'unexpected target/outcome')
 check(not re.search('erasing|setting current slot|writing .super',out,re.I),'unexpected operation')
 xs=devices();check(len(xs)==1 and trusted(xs[0],tag),'unit')
 s=xs[0];check(var(s,'serialno')==s,'device mismatch')
 keys='product is-userspace unlocked current-slot slot-successful:a slot-unbootable:a slot-retry-count:a partition-size:boot_a battery-voltage battery-soc-ok'.split()
 v={k:var(s,k) for k in keys};log('post-write pre-first-boot',v)
 check([v[k] for k in keys[:4]]==['spinel','no','yes','a'] and v['slot-unbootable:a']=='no','unexpected slot')
 check(int(v['slot-retry-count:a'],0)>=4 and int(v['partition-size:boot_a'],0)==100663296,'retry or capacity')
 check(3650<=int(v['battery-voltage'],0)<=4490 and v['battery-soc-ok']=='yes','battery')
 return s,tag,delta
if __name__=='__main__':
 try:
  s,tag,elapsed=review()
  if sys.argv[1:]==['inspect']:sys.exit(0)
  check(sys.argv[1:]==['boot-only'] and elapsed>=93 and elapsed<900,'post-write observation window')
  check(devices()==[s],'transport')
  owner()
  with (A/'.reboot-once').open('x') as f:f.write(str(time.time()))
  log('Reboot only',datetime.datetime.now().isoformat())
  rc,_,_=call([FB,'-s',s,'reboot'],15);check(rc==0,'verify reboot')
  android(True,tag)
 except Exception as ex:
  log('STOP',type(ex).__name__,str(ex) if type(ex) is RuntimeError else 'inspect')
  sys.exit(1)
