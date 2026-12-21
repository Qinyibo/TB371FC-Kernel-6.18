from pathlib import Path
d=Path(__file__).resolve().parent;p=d.parents[1]/'build-01a291a2-r2'
old=(p/'vendor-action.py').read_text()
common=old[old.index("target='/dev"):old.index('def run():')]
common=common.replace('31657984,LEVEL','31666176,LEVEL').replace('110534656,VENDOR','base_len,base_hash').replace("partdir='/tmp/ug35-r2'","partdir='/tmp/cam26-'+UGSHA[:8]").replace("=='110538752'","==str(img_len)")
assert '110534656' not in common and common.count('base_len')==1
new=r'''"""One guarded vendor_a update from original UG35. No automatic recovery/retry."""
import sys,json,secrets,time,datetime
from pathlib import Path
from tempfile import TemporaryDirectory
D=Path(__file__).resolve().parent
Q=D.parent
sys.path[:0]=[str(Q),str(Q.parent/'build-01a291a2-r2')]
from fbguard import *
from deploy10 import reconnect
import device26 as boot
LEVEL=boot.h1
BASE=V/'images/vendor-ug35.img'
CAND=D/'vendor-CAM26-95b8b7ed.img'
oldsha='ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5'
newsha='95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76'
oldlen=110538752
newlen=110542848
svc='/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc'
f0='0864845154b796e6375289798dfdddb73c54f70e649facf00e4fb8302d7a3686'
f1='f7bb3ce730693a2d6cfe6077b513b21189a381f8c312c7bf3966dcf82cde80be'
cmd=sys.argv[1:] if __name__=='__main__' else ['inspect']
chk(cmd in (['inspect'],['post'],['install-95b8b7ed-once'],['restore-ed7d8520-from-twrp']),'explicit mode')
restore=cmd==['restore-ed7d8520-from-twrp']
base_len,base_hash,img_len,UGSHA,UG=(newlen,newsha,oldlen,oldsha,BASE) if restore else (oldlen,oldsha,newlen,newsha,CAND)
tagpath=D/'.target-95b8b7ed'
marker=D/('.write-'+UGSHA[:8])
def files():
 boot.verify()
 for p,n,h in ((BASE,oldlen,oldsha),(CAND,newlen,newsha)):
  chk(p.stat().st_size==n and sha(p.read_bytes())==h,'wrong local vendor')
 chk((D/'vendor-tree.log').read_text().startswith('entries 696 bad labels 0 diffs 3') and 'PASS all content' in (D/'vendor-tree.log').read_text(),'tree')
 chk('PASS independent identical' in (D/'abi.log').read_text() and 'unresolved 0' in (D/'abi.log').read_text(),'ABI')
 chk('PASS secilc' in (D/'policy.log').read_text(encoding='utf-16'),'policy')
 chk('PASS 100 x' in (D/'control.log').read_text(),'controller')
 log('UG35 backup',oldlen,oldsha,'CAM26',newlen,newsha)
def android(post):
 u,w=live.dual();sig=identity_check(u,w)
 chk(trusted(sig[1],json.loads((V/'.local-10A.json').read_text())),'identity')
 phase=root(u,'bootctl get-current-slot; bootctl get-active-boot-slot; bootctl is-slot-marked-successful 0; bootctl is-slot-bootable 0; getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;uname -r;getprop init.svc.vendor.camera-provider; getprop init.svc.vendor.usb-gadget').splitlines()
 log('A current/active/successful/bootable, state, services',phase)
 chk(phase==['0','0','1','1','orange','1','6.18.65-tb371fc-android16-firststage','running','running'],'boot readiness')
 chk(root(u,'zcat /proc/config.gz|sha256sum').split()[0]==boot.config,'kernel')
 for part,count,h in [('by-name/boot_a',7731,LEVEL),('mapper/vendor_a',(newlen if post else oldlen)//4096,newsha if post else oldsha),('mapper/system_a',324772,SYSTEM)]:
  actual=disk(u,part,count);log(part,count*4096,actual);chk(actual==h,'readback')
 chk(root(u,'sha256sum '+svc).split()[0]==(f1 if post else f0),'camera service digest')
 chk(root(u,'sha256sum /vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc').split()[0]=='fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79','gadget service')
 for n,h in boot.ids1.items():chk(modid(u,n)==h,'USB module '+n)
 flags=root(u,'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode}; cat /sys/class/typec/port0-partner/supports_usb_power_delivery; cat /sys/class/drm/card*-DP-*/status; cat /sys/class/udc/*/state;cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online;cat /sys/class/power_supply/pm8150b-usb-observed/online; cat /config/usb_gadget/g1/idProduct;cat /sys/class/power_supply/tcpm*/voltage_now').splitlines()
 log('direct USB',flags)
 chk(flags==['[sink]','host [device]','default','no','disconnected','configured','N','0','1','0x4ee7','5000000'],'power/port')
 battery=root(u,'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp,status}').splitlines()
 pct,uv,temp=map(int,battery[:3]);log('battery',battery)
 chk(10<=pct<=100 and 3650000<=uv<=4490000 and 100<=temp<=400 and battery[3] in ('Charging','Full','Discharging'),'safe range')
 chk(live.sh(u,'settings get global adb_wifi_enabled')=='1','wireless')
 chk(root(u,'cat /sys/class/leds/white:torch/brightness')=='0','light not off')
 chk('ICameraProvider/internal/0' in live.sh(u,'service list |grep android.hardware.camera.provider.ICameraProvider'),'service')
 if post:
  log(root(u,'stat -c %u:%g:%a /sys/class/leds/white:torch/brightness; ls -lZ /sys/class/leds/white:torch/brightness'))
  log(root(u,'dumpsys media.camera |grep -E "^Number of camera devices|Has a flash unit" |head -4'))
  log('ownership',root(u,'su 1047,1005,1004,1006,1026 sh -c "if test -w /sys/class/leds/white:torch/brightness; then echo camera_uid_write;else echo denied;fi"'))
 hals(u)
 chk(identity_check(u,w)==sig,'adbd or boot changed')
 log('PASS Android USB/TLS, slot, HAL and all 3 digests')
 return u,sig
def wait_tw(tag):
 started=time.monotonic()
 while time.monotonic()-started<84:
  ds=re.findall(r'^(\S+)\s+recovery\s+.*transport_id:(\d+)',live.run('devices','-l'),re.M)
  if ds:
   chk(len(ds)==1 and trusted(ds[0][0],tag),'target')
   return ds[0][1]
  time.sleep(.5)
 raise RuntimeError('TWRP unavailable. Inspect, do not retry.')
'''
tail=r'''
if __name__=='__main__':
 files()
 if cmd==['inspect'] or cmd==['post']:
  android(cmd==['post']);raise SystemExit
 chk(not devices() and not marker.exists(),'locker')
 if not restore:
  chk(not tagpath.exists(),'previous transition')
  u,sig=android(False)
  salt=secrets.token_bytes(32)
  tag={'salt':salt.hex(),'unit':sha(salt+sig[1].encode()),'session':sha(salt+sig[2].encode()),'epoch':time.time()}
  with tagpath.open('x') as f:json.dump(tag,f)
  chk(call([live.adb,'-t',u,'reboot','recovery'],15)[0]==0,'TWRP entry')
  log('TWRP requested')
 else:
  tag=json.loads(tagpath.read_text())
 t=wait_tw(tag)
 guard(t,tag)
 dst=stage(t)
 guard(t,tag);files()
 chk(sh(t,'sha256sum '+dst).split()[0]==UGSHA,'staged hash final')
 with marker.open('x') as f:f.write(UGSHA)
 log('writing vendor_a once',img_len,UGSHA)
 log(sh(t,'dd if='+dst+' of='+target+' bs=1048576 conv=fsync; blockdev --flushbufs '+target+'; echo SYNC_DONE',timeout=90))
 verify_partition(t,target,img_len,UGSHA)
 verify_partition(t,'/dev/block/by-name/boot_a',31666176,LEVEL)
 log('same recovery readback passed, restarting Android')
 chk(call([live.adb,'-t',t,'reboot'],14)[0]==0,'Android boot')
 u,w=reconnect(tag)
 android(not restore)
 log('complete')
'''
assert common.count("of="+"/dev")==0
(d/'action.py').write_text(new+common+tail)
