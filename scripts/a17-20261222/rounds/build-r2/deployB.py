"""Single-use host transition from 10A to a checked 10B. Never retry a write."""
from deploy10 import reconnect
from fbguard import *
import runpy
pair=runpy.run_path(str(V/'pair-guard.py'))['check_pair']
path=V/'images/10B-boot.img'
def validate():
 local()
 manifest=pair(path)
 chk(len(sys.argv)==3 and sys.argv[1] in ('check','commit') and sha(path.read_bytes())==sys.argv[2],'specific artifact required')
 return {'hash':sys.argv[2],'blocks':path.stat().st_size//4096,'qcom_pmic_tcpm':manifest['modules'][TARGET]['buildid'],'tcpm':manifest['modules']['lib/modules/tcpm.ko']['buildid']}
def check_android():
 t,w=live.dual()
 sig=health(t,w,post=True)
 check_old=json.loads((V/'.local-10A.json').read_text())
 chk(trusted(sig[1],check_old),'device mismatch')
 hals(t);live.sample(w)
 chk(identity_check(t,w)==sig and live.sh(t,'settings get global adb_wifi_enabled')=='1','USB/TLS changed')
 return sig,t
def once():
 rel=validate()
 chk(not devices(),'other bootloader connected')
 sig,u=check_android()
 if sys.argv[1]=='check':return
 chk(not (V/'.10B-attempted').exists(),'already written')
 salt=secrets.token_bytes(32)
 tag={'salt':salt.hex(),'unit':sha(salt+sig[1].encode()),'session':sha(salt+sig[2].encode()),'epoch':time.time()}
 with (V/'.local-10B.json').open('x') as f:json.dump(tag,f)
 log('enter bootloader once',datetime.datetime.now().isoformat())
 rc,_=call([live.adb,'-t',u,'reboot','bootloader'],timeout=15)
 chk(rc==0,'bootloader transition status')
 s=wait_fb(tag)
 fbcheck(s,tag)
 chk(devices()==[s] and time.time()-tag['epoch']<90,'stale or multiple transports')
 chk(sha(IMG.read_bytes())==NEWH and sha(path.read_bytes())==rel['hash'],'images changed')
 with (V/'.10B-attempted').open('x') as f:f.write(rel['hash']+'\n')
 rc,t=call([FB,'-s',s,'flash','boot_a',str(path)],timeout=80)
 log('fastboot status',rc)
 for line in t.splitlines():
  if re.search(r'Sending|Writing|OKAY|FAILED|Finished|error:',line):log(line.replace(s,'[target]')[:210])
 errors=[l for l in t.splitlines() if 'FAILED' in l or 'error:' in l]
 chk(all(l.startswith('Fetching super ') and 'unknown command' in l and 'fetch:super:' in l for l in errors),'failure: preserve state')
 chk(rc==0 and len(re.findall(r"Writing 'boot_a'\s+OKAY",t))==1 and t.count("Writing")==1 and "Sending 'boot_a'" in t and "Finished." in t,'write not confirmed')
 chk(getvar(s,'current-slot')=='a' and getvar(s,'slot-unbootable:a')=='no','A changed')
 rc,_=call([FB,'-s',s,'reboot'],timeout=12)
 chk(rc==0,'reboot status')
 log('normal reboot',datetime.datetime.now().isoformat())
 u,w=reconnect(tag)
 health(u,w,post=True,release=rel)
 hals(u);live.sample(w)
 log('PASS 10B readback, A successful and both live module IDs')
if __name__=='__main__':once()
