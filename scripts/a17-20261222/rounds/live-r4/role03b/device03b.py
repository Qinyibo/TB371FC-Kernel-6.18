"""ROLE03B guard on the original PC. No transport wildcards or automatic retries of a write."""
import hashlib,ipaddress,json,re,secrets,subprocess as sp,sys,time,datetime,os
from pathlib import Path
R=Path('<PROJECT_ROOT>')
A=R/'live-01a293b9-r4/role03b'
ADB=Path('C:/Program Files (x86)/pcsuite/adb_41/adb.exe')
FB=Path('E:/android-sdk/platform-tools/fastboot.exe')
BASE=(A.parent/'role03/ROLE03-97b50ce6.img',31670272,'97b50ce67f5ec97e949012605185abab1c963d4ac13ed6c511eefc4aad4f5c40')
NEW=(A/'ROLE03B-a9b5dd84.img',31666176,'a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7')
CONF='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
VENDOR=(110546944,'af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515')
SYSTEM=(1330266112,'c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf')
TC=['004854c2a0a82308ffac9bbb236a74aaca1c14fe','480161bf5934e429c36a32caeffb575abcfb5a4a']
TAG=A/'.role03b-local'
PREVIOUS=A.parent/'role03/.role03-local'
def check(ok,why):
 if not ok:raise RuntimeError(why)
def log(*a):print(*a,flush=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def call(a,timeout=8):
 try:p=sp.run(a,timeout=timeout,capture_output=True)
 except sp.TimeoutExpired:raise RuntimeError('tool timeout; preserve state and inspect') from None
 return p.returncode,p.stdout.decode(errors='replace').strip(),p.stderr.decode(errors='replace').strip()
def adb(*args,tm=8):
 rc,s,_=call([ADB,*args],tm);check(not rc,'adb call failed');return s
def sh(u,s,tm=8):return adb('-t',u,'shell',s,tm=tm)
def root(u,s,tm=8):
 check("'" not in s,'unsupported shell expression')
 return sh(u,"su 0 sh -c 'set -e; set -o pipefail; "+s+"'",tm)
def rows():
 return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)',adb('devices','-l'),re.M)
def unit(t):
 return sh(t,'getprop ro.serialno; cat /proc/sys/kernel/random/boot_id; pidof adbd; getprop ro.product.device; getprop ro.boot.slot_suffix').splitlines()
def identify(u):
 x=unit(u)
 check(len(x)==5 and x[0] and re.fullmatch('[0-9a-f-]{36}',x[1]) and x[2].isdigit() and x[3:]==['tb371fc','_a'],'wrong USB identity')
 return x
def pair(tag=None,reconnect=False,seconds=10):
 limit=time.monotonic()+seconds;tried=set();seen=False
 while time.monotonic()<limit:
  r=rows()
  wired=[(s,t) for s,st,t in r if st=='device' and ':' not in s and '.' not in s]
  check(len(wired)<=1,'more than one USB unit')
  if wired:
   s,u=wired[0]
   if not seen:log('USB transport present',u);seen=True
   if sh(u,'getprop ro.product.device')!='tb371fc':raise RuntimeError('wrong target')
   x=identify(u)
   check(s==x[0] and (trusted(s,tag) if tag else trusted(s,json.loads(PREVIOUS.read_text()))),'identity or starting boot changed')
   if tag:check(sha(bytes.fromhex(tag['salt'])+x[1].encode())!=tag['boot'],'expected new boot')
   wifi=sh(u,'settings get global adb_wifi_enabled; getprop persist.adb.tls_server.enable').splitlines()
   if not wifi or wifi[0]=='0':
    if sh(u,'getprop sys.boot_completed')=='1':raise RuntimeError('respect disabled wireless')
   else:
    p=re.search(r'\btls_port=(\d+)',sh(u,'dumpsys adb | grep tls_port || true'))
    ip=re.search(r'\binet ([\d.]+)/',sh(u,'ip -4 addr show wlan0 2>/dev/null || true'))
    if p and ip and 1024<=int(p[1])<=65535 and p[1]!='5555' and ipaddress.ip_address(ip[1]).is_private:
     ep=ip[1]+':'+p[1]
     ww=[t for dst,st,t in r if st=='device' and dst==ep]
     if len(ww)==1:
      check(identify(ww[0])==x,'TLS identity mismatch')
      log('USB + paired TLS, identical device, boot_id and adbd',x[2])
      return u,ww[0],x
     if reconnect and ep not in tried:
      tried.add(ep);rc,out,_=call([ADB,'connect',ep],10)
      log('dynamic TLS connect result',rc,'connected to' in out)
  time.sleep(.45)
 raise RuntimeError('no verified USB+TLS pair, inspect without changing settings')
def local():
 for p,n,d in [BASE,NEW]:
  check(not p.is_symlink() and p.stat().st_size==n and sha(p.read_bytes())==d,'image integrity')
  log('local',p.name,n,d)
 j=json.loads((A/'manifest.json').read_text())
 check(j['sha256']==NEW[2] and j['base']==BASE[2] and j['crc_count']==6903 and j['old_id']==TC[0] and j['delta']=='lib/modules/tcpm.ko' and j['new_id']==TC[1] and j['config']==CONF,'manifest')
 for fn,d in j['patches'].items():
  check(Path(fn).name==fn and sha((A/fn).read_bytes())==d,'patch integrity')
 check((A/'ns-check.exit').read_text().strip()=='RC=0' and 'PASS 192' in (A/'test.log').read_text() and 'EXACT_BASE_OK' in (A/'ns-build.log').read_text() and 'PASS 1024' in (A/'discovery.log').read_text() and 'BUILD_RC=0' in (A/'ns-check.log').read_text(),'build/tests')
def owner():
 q=json.loads((R/'queue.json').read_text(encoding='utf-8-sig'))
 check([(row['id'],row['owner']) for row in q if row['state']=='active']==[('03','Codex-01a293b9-r4')],'owner')
def battery(u):
 flags=root(u,'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode}; cat /sys/class/typec/port0-partner/supports_usb_power_delivery; cat /sys/class/drm/card*-DP-*/status; cat /sys/class/udc/*/state; cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online /sys/class/power_supply/pm8150b-usb-observed/online').splitlines()
 log('direct USB and pump',flags)
 check(flags==['[sink]','host [device]','default','no','disconnected','configured','N','0','1'],'direct site failed')
 bat=root(u,'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp,status}').splitlines()
 log('percent uV tenths-C status',bat);pct,uv,tmp=map(int,bat[:3])
 check(10<=pct<=100 and 3650000<=uv<=4490000 and 100<=tmp<=400 and bat[3] in ['Charging','Full','Discharging'],'battery')
 check('health: 2' in sh(u,'dumpsys battery'),'battery health')
def android(new=False,tag=None):
 u,w,x=pair(tag,reconnect=True,seconds=90 if tag else 8)
 end=time.monotonic()+90
 while tag and time.monotonic()<end:
  if sh(u,'getprop sys.boot_completed')=='1' and root(u,'bootctl is-slot-marked-successful 0 || true')=='1':break
  time.sleep(.8)
 state=root(u,'bootctl get-current-slot; bootctl get-active-boot-slot; bootctl is-slot-marked-successful 0; bootctl is-slot-bootable 0; blockdev --getsize64 /dev/block/by-name/boot_a; getprop sys.boot_completed; getprop ro.boot.verifiedbootstate; getprop ro.build.version.release; uname -r').splitlines()
 log('Android slot checks, capacity, boot and kernel',state)
 check(state==['0','0','1','1','100663296','1','orange','17','6.18.65-tb371fc-android16-firststage'],'Android slot or kernel')
 check(sh(u,'settings get global adb_wifi_enabled')=='1','wireless setting')
 battery(u)
 for m,bid in [('tcpm',TC[int(new)]),('qcom_pmic_tcpm','3e43d4feca485722073d186556396969d7767242'),('phy_qcom_qmp_combo','8771b94ada2f8f93e577533517d1f1fa1c779941'),('ps5169','1f37d416b7ee6221d65cc4899a2454c73ca6b4e3'),('typec','9214a6f65be2b9d45d37304f867107941edc46ac')]:
  o=root(u,'od -An -tx1 -j16 /sys/module/'+m+'/notes/.note.gnu.build-id')
  check(''.join(o.split())==bid,m+' ID differs');log('live',m,bid)
 check(root(u,'zcat /proc/config.gz | sha256sum').split()[0]==CONF,'config')
 for path,(size,d) in [('by-name/boot_a',(NEW if new else BASE)[1:]),('mapper/vendor_a',VENDOR),('mapper/system_a',SYSTEM)]:
  check(size%4096==0,'align')
  h=root(u,'dd if=/dev/block/'+path+' bs=4096 count='+str(size//4096)+' 2>/dev/null | sha256sum',45).split()[0]
  log('device',path,size,h);check(h==d,'partition hash '+path)
 services=sh(u,'service list')
 expected=['android.hardware.'+f+'/default' for f in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']]+['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
 missing=[f for f in expected if f not in services];log('services',len(expected),'missing',missing);check(not missing,'services')
 check(identify(u)==x==identify(w),'transport drift')
 check(not sh(u,'pm list packages org.example.startupcheck.r4dec20'),'temporary packages still installed')
 check('LOG_TO_LOGCAT = false' in sh(u,'cmd protolog groups status WM_DEBUG_CONFIGURATION'),'WM trace state')
 check(sh(u,'wm user-rotation').strip()=='free' and sh(u,'settings get system accelerometer_rotation')=='1','display rotation')
 check(sh(u,'settings get system user_rotation')=='0','rotation value')
 log('PASS temporary packages absent, diagnostic log and rotation restored')
 log('PASS Android, dual TLS, A successful, partitions and HALs')
 return u,w,x
def trusted(s,tag):return secrets.compare_digest(sha(bytes.fromhex(tag['salt'])+s.encode()),tag['unit'])
def devices():
 rc,out,_=call([FB,'devices']);check(not rc,'fastboot unavailable')
 return [r.split()[0] for r in out.splitlines() if r.strip() and r.split()[1:2]==['fastboot']]
def var(s,k):
 rc,a,b=call([FB,'-s',s,'getvar',k])
 m=re.search(r'^(?:\(bootloader\)\s*)?'+re.escape(k)+r':\s*(\S+)',a+'\n'+b,re.M|re.I)
 check(not rc and m,'missing bootloader variable '+k);return m[1]
def bootloader(tag):
 xs=devices();check(len(xs)==1 and trusted(xs[0],tag),'bootloader unit')
 s=xs[0];check(var(s,'serialno')==s,'bootloader serial')
 keys='product is-userspace unlocked current-slot slot-successful:a slot-unbootable:a slot-retry-count:a partition-size:boot_a battery-voltage battery-soc-ok'
 v={k:var(s,k) for k in keys.split()};log('bootloader',v)
 check([v[k] for k in keys.split()[:6]]==['spinel','no','yes','a','yes','no'],'slot, product, unlock, userspace')
 check(int(v['slot-retry-count:a'],0)>=4 and int(v['partition-size:boot_a'],0)==100663296,'retry/capacity')
 check(3650<=int(v['battery-voltage'],0)<=4490 and v['battery-soc-ok']=='yes','bootloader power')
 return s
def enter():
 owner();local();check(not devices() and not TAG.exists(),'prior target or fastboot device')
 u,w,x=android();salt=secrets.token_bytes(32)
 tag={'salt':salt.hex(),'unit':sha(salt+x[0].encode()),'boot':sha(salt+x[1].encode()),'start':time.time()}
 owner();battery(u);check(identify(u)==x==identify(w),'last peer')
 with TAG.open('x') as f:json.dump(tag,f)
 log('transition only, no flash')
 adb('-t',u,'reboot','bootloader',tm=15)
 end=time.monotonic()+70
 while time.monotonic()<end:
  if devices():bootloader(tag);log('ready for decision');return
  time.sleep(.5)
 raise RuntimeError('bootloader not seen')
def flash(rollback=False):
 owner();local()
 tag=json.loads(TAG.read_text())
 if not rollback:check(0<=time.time()-tag['start']<150,'fresh preflight required')
 else:check((A/'.write-role03b-once').exists(),'no previous attempt')
 s=bootloader(tag)
 path=BASE if rollback else NEW
 marker=A/('.rollback-role03-once' if rollback else '.write-role03b-once')
 check(devices()==[s] and sha(path[0].read_bytes())==path[2],'last transport or image')
 owner()
 with marker.open('x') as f:f.write(str(time.time()))
 rc,out,err=call([FB,'-s',s,'flash','boot_a',path[0]],80)
 resp=(out+'\n'+err).replace(s,'[target]');log('fastboot exit',rc);log(resp)
 warnings=[r.strip() for r in resp.splitlines() if re.search('fail|error',r,re.I)]
 known=["Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'unknown command')","Failed to fetch first 1048576 bytes of super partition"]
 check(not warnings or (warnings==known and resp.index('Fetching super')<resp.index("Sending 'boot_a'")),'unexpected warning')
 if warnings:log('Only the pre-write read-only probe was unsupported; matches the two previous runs')
 check(resp.count("Sending 'boot_a'")==1 and re.search(r"Sending 'boot_a' \("+str(path[1]//1024)+r" KB\)\s+OKAY",resp) and not re.search('Erasing|Setting current.slot|Switching slot',resp,re.I),'unexpected transfer')
 check(not rc and resp.count('Writing')==1 and re.search(r"Writing 'boot_a'\s+OKAY",resp) and 'Finished. Total time:' in resp,'verify result, do not repeat')
 check(devices()==[s] and var(s,'current-slot')=='a' and var(s,'slot-unbootable:a')=='no','post-write slot')
 log('reboot once')
 rc,_,_=call([FB,'-s',s,'reboot'],14);check(not rc,'reboot outcome unknown')
 android(not rollback,tag)
if __name__=='__main__':
 try:
  log(datetime.datetime.now().isoformat())
  act=sys.argv[1:]
  if act==['check']: owner();local();check(not devices(),'fastboot busy');android()
  elif act==['enter']:enter()
  elif act==['write-role03b']:flash()
  elif act==['manual-return-role03']:flash(True)
  elif act==['recheck-role03b']:android(True,json.loads(TAG.read_text()))
  else: raise RuntimeError('specify one known action')
 except Exception as exc:
  print('STOP',type(exc).__name__,str(exc) if type(exc) is RuntimeError else 'inspect first',flush=True)
  sys.exit(1)
