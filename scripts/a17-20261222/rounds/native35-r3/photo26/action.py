"""One guarded vendor_a update from verified CAM26. No automatic recovery/retry."""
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
BASE=Q/'cam26/vendor-CAM26-95b8b7ed.img'
CAND=D/'vendor-PHOTO25-af1fdf65.img'
oldsha='95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76'
newsha='af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515'
oldlen=110542848
newlen=110546944
svc='/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc'
f0='f7bb3ce730693a2d6cfe6077b513b21189a381f8c312c7bf3966dcf82cde80be'
f1='ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4'
cmd=sys.argv[1:] if __name__=='__main__' else ['inspect']
chk(cmd in (['inspect'],['post'],['install-af1fdf65-once'],['restore-95b8b7ed-from-twrp']),'explicit mode')
restore=cmd==['restore-95b8b7ed-from-twrp']
base_len,base_hash,img_len,UGSHA,UG=(newlen,newsha,oldlen,oldsha,BASE) if restore else (oldlen,oldsha,newlen,newsha,CAND)
tagpath=D/'.target-af1fdf65'
marker=D/('.write-'+UGSHA[:8])
def files():
 boot.verify()
 chk('PASS 128 decision' in (D/'still-host.log').read_text() and 'PASS 256 captures' in (D/'still-host.log').read_text(),'lighting')
 chk('16 failed move positions' in (D/'focus-host.log').read_text(),'focus')
 for p,n,h in ((BASE,oldlen,oldsha),(CAND,newlen,newsha)):
  chk(p.stat().st_size==n and sha(p.read_bytes())==h,'wrong local vendor')
 chk((D/'vendor-tree.log').read_text().startswith('entries 696 bad labels 0 diffs 1') and 'PASS all content' in (D/'vendor-tree.log').read_text(),'tree')
 chk('PASS independent identical' in (D/'abi.log').read_text() and 'unresolved 0' in (D/'abi.log').read_text(),'ABI')
 chk('PASS secilc' in (Q/'cam26/policy.log').read_text(encoding='utf-16'),'policy')
 chk('PASS 100 x' in (D/'control-host.log').read_text(),'controller')
 log('CAM26 backup',oldlen,oldsha,'PHOTO25',newlen,newsha)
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
 chk(root(u,'sha256sum /vendor/etc/ueventd.rc').split()[0]=='66f16a8107b7a6d7bfad7bf0f761934babd6ef19ff98b0b741aafc4a26e4da2a','node ownership')
 chk(root(u,'sha256sum /vendor/etc/selinux/vendor_sepolicy.cil').split()[0]=='17e49bc48a9c4425fc7d3b3e9cf4908f7a3c36f307b96cd4096e521c1b47d8b2','policy')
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
 while time.monotonic()-started<105:
  ds=re.findall(r'^(\S+)\s+recovery\s+.*transport_id:(\d+)',live.run('devices','-l'),re.M)
  if ds:
   chk(len(ds)==1 and trusted(ds[0][0],tag),'target')
   return ds[0][1]
  time.sleep(.5)
 raise RuntimeError('TWRP unavailable. Inspect, do not retry.')
target='/dev/block/mapper/vendor_a'
def adb(t,*args,timeout=24):
 rc,txt=call([live.adb,'-t',t,*args],timeout)
 chk(rc==0,'adb failed for '+args[0]+', stop')
 return txt.strip()
def sh(t,cmd,timeout=25):
 return adb(t,'shell','set -e; '+cmd,timeout=timeout)
def verify_partition(t,name,n,h):
 chk(n%4096==0 and name in (target,'/dev/block/by-name/boot_a','/dev/block/mapper/system_a'),'source')
 value=sh(t,'set -o pipefail; dd if='+name+' bs=4096 count='+str(n//4096)+' 2>/dev/null | sha256sum').split()[0]
 log(name,n,value)
 chk(value==h,'readback mismatch')
def slot(t):
 dev='/dev/block/sde'
 chk(sh(t,'readlink -f /dev/block/by-name/boot_a')==dev+'11','boot path')
 chk(sh(t,'blockdev --getss '+dev)=='4096','block size')
 blocks=int(sh(t,'blockdev --getsize64 '+dev))//4096
 def read(pos,count):
  chk(0<=pos<blocks and 0<count<=32 and pos+count<=blocks,'read range')
  p=sp.run([live.adb,'-t',t,'exec-out','dd','if='+dev,'bs=4096','skip='+str(pos),'count='+str(count),'status=none'],capture_output=True,timeout=10)
  chk(p.returncode==0 and len(p.stdout)==count*4096,'table read')
  return p.stdout
 def state(i):
  h=read(i,1)
  size,crc=struct.unpack_from('<II',h,12)
  chk(h[:8]==b'EFI PART' and 92<=size<=4096 and zlib.crc32(h[:16]+bytes(4)+h[20:size])==crc,'table header')
  first,num,width,crc=struct.unpack_from('<QIII',h,72)
  chk(width==128 and num<=1024,'table length')
  data=read(first,(num*width+4095)//4096)[:num*width]
  chk(zlib.crc32(data)==crc,'table entries')
  flags=[data[x+54] for x in range(0,len(data),128) if data[x+56:x+128].decode('utf-16-le').rstrip('\x00')=='boot_a']
  chk(len(flags)==1,'one A slot')
  return flags[0]
 a=state(1)
 chk(a==state(blocks-1) and a&64 and a&4 and not a&128 and (a>>3)&7>=4,'slot A readiness')
 log('GPT pair, boot_a active successful retry',(a>>3)&7)
def guard(t,tag):
 chk(trusted(live.run('-t',t,'get-serialno'),tag) and live.run('-t',t,'get-state')=='recovery','not trusted TWRP')
 state=sh(t,'getprop ro.product.device; getprop ro.product.board; getprop ro.twrp.version; getprop ro.boot.slot_suffix; getprop ro.boot.verifiedbootstate').splitlines()
 log('Recovery',state)
 chk(state==['TB371FC','spinel','3.7.1_12-0','_a','orange'],'identity')
 a=sh(t,'cat /sys/class/typec/port0/{data_role,power_role};cat /sys/class/typec/port0-partner/accessory_mode').split()
 chk(a==['host','[device]','source','[sink]','none'],'not direct')
 info=sh(t,'cat /sys/class/power_supply/battery/{temp,capacity,voltage_now,status}').split()
 log('battery',info)
 chk(100<=int(info[0])<=400 and int(info[1])>=10 and 3650000<=int(info[2])<=4490000 and info[3] in ('Charging','Full'),'power')
 chk(sh(t,'blockdev --getsize64 /dev/block/by-name/boot_a;blockdev --getsize64 '+target+';blockdev --getro '+target).split()==['100663296','580661248','0'],'geometry')
 dm=sh(t,'readlink -f '+target).split('/')[-1]
 chk(re.fullmatch('dm-[0-9]+',dm) and sh(t,'cat /sys/block/'+dm+'/dm/name')=='vendor_a','wrong mapping')
 rows=sh(t,'cat /proc/self/mountinfo').splitlines()
 devno=sh(t,'cat /sys/block/'+dm+'/dev')
 chk(not any(r.split()[2]==devno or r.split()[4] in ('/vendor','/vendor_root') for r in rows),'mounted vendor')
 chk(any(r.split()[4]=='/tmp' and ' - tmpfs ' in r for r in rows),'tmpfs required')
 chk(not sh(t,'ls -A /sys/block/'+dm+'/holders'),'in use')
 chk(not re.search(r'^(fastbootd|dd|sideload|flash_image|updater|fsck.*|mkfs.*|tar)$',sh(t,'ps -A -o NAME'),re.M),'busy')
 slot(t)
 verify_partition(t,'/dev/block/by-name/boot_a',31666176,LEVEL)
 verify_partition(t,target,base_len,base_hash)
def stage(t):
 partdir='/tmp/photo25-'+UGSHA[:8]
 sh(t,'mkdir -p '+partdir+'; test ! -L '+partdir+'; chmod 700 '+partdir)
 names=[]
 with TemporaryDirectory(dir=V) as tmp:
  with UG.open('rb') as f:
   while b:=f.read(32*1024*1024):
    name='x%02d'%len(names);rf=partdir+'/'+name;lf=Path(tmp)/name
    digest=sha(b)
    current=sh(t,'if test -f '+rf+'; then sha256sum '+rf+'; else echo pending; fi').split()[0]
    if current!=digest:
     lf.write_bytes(b)
     adb(t,'push',str(lf),rf,timeout=45)
    chk(sh(t,'sha256sum '+rf).split()[0]==digest,'chunk failed')
    log('chunk OK',len(names),len(b),digest)
    names.append(rf)
 chk(len(names)==4,'chunk count')
 dst=partdir+'/vendor.img'
 sh(t,'cat '+' '.join(names)+' > '+dst)
 chk(sh(t,'stat -c %s '+dst)==str(img_len) and sh(t,'sha256sum '+dst).split()[0]==UGSHA,'whole file')
 log('PASS candidate in tmpfs',UGSHA)
 return dst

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
