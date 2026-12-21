"""Host-only transition guard. Retain a salted local identity check, no device IDs in logs."""
from gate10 import *
import secrets
def call(args,timeout=8):
 try:p=sp.run(args,capture_output=True,timeout=timeout)
 except sp.TimeoutExpired:raise RuntimeError('tool timeout: inspect the current device before proceeding') from None
 return p.returncode,(p.stdout+b'\n'+p.stderr).decode(errors='replace')
def devices():
 code,d=call([FB,'devices'])
 chk(code==0,'enumeration failed')
 return [row.split()[0] for row in d.splitlines() if row.strip() and len(row.split())>=2 and row.split()[1]=='fastboot']
def trusted(s,tag):
 salt=bytes.fromhex(tag['salt'])
 return secrets.compare_digest(sha(salt+s.encode()),tag['unit'])
def wait_fb(tag):
 t0=time.monotonic()
 while time.monotonic()-t0<65:
  ds=devices()
  if ds:
   chk(len(ds)==1 and trusted(ds[0],tag),'unexpected bootloader device')
   return ds[0]
  time.sleep(.55)
 raise RuntimeError('no matching fastboot transport after transition')
def getvar(s,key):
 code,out=call([FB,'-s',s,'getvar',key])
 m=re.search(r'^(?:\(bootloader\)\s*)?'+re.escape(key)+r':\s*([^\s]+)',out,re.M|re.I)
 return m[1] if code==0 and m else None
def variables(s):
 keys=('product','is-userspace','unlocked','current-slot','slot-successful:a','slot-unbootable:a','slot-retry-count:a','partition-size:boot_a','battery-voltage','battery-soc-ok')
 data={k:getvar(s,k) for k in keys}
 chk(getvar(s,'serialno')==s,'identity getvar mismatch')
 log('bootloader and Android same unit',data)
 return data
def fbcheck(s,tag):
 chk(trusted(s,tag),'mismatched target')
 f=variables(s)
 chk(f['product']=='spinel','verify bootloader product')
 chk(f['is-userspace']=='no' and f['unlocked']=='yes','fastboot or unlock')
 chk(f['current-slot']=='a' and f['slot-successful:a']=='yes' and f['slot-unbootable:a']=='no','slot')
 chk(int(f['slot-retry-count:a'],0)>=4,'retry count')
 chk(int(f['partition-size:boot_a'],0)==100663296,'partition size')
 if f['battery-voltage'] is not None:
  chk(3650<=int(f['battery-voltage'],0)<=4490,'boot voltage')
 if f['battery-soc-ok'] is not None:chk(f['battery-soc-ok']=='yes','boot charge')
 return f
def prepare(before=BASEID):
 chk(not devices(),'another fastboot transport')
 u,w=live.dual()
 chk(before==BASEID,'10A guard')
 sig=health(u,w)
 hals(u)
 live.sample(u)
 chk(identity_check(u,w)==sig,'drift before transition')
 chk(live.sh(u,'settings get global adb_wifi_enabled')=='1','wireless off')
 salt=secrets.token_bytes(32)
 tag={'salt':salt.hex(),'unit':sha(salt+sig[1].encode()),'session':sha(salt+sig[2].encode()),'epoch':time.time()}
 return u,tag
def enter(tagfile):
 local()
 u,tag=prepare()
 with tagfile.open('x') as f:json.dump(tag,f)
 log('Reboot to bootloader once for getvar',datetime.datetime.now().isoformat())
 rc,_=call([live.adb,'-t',u,'reboot','bootloader'],timeout=15)
 chk(rc==0,'bootloader transition result not confirmed')
 s=wait_fb(tag)
 variables(s)
 log('STOP before write')
if __name__=='__main__':
 chk(sys.argv[1:]==['prepare10A'],'readiness mode only')
 enter(V/'.local-10A.json')
