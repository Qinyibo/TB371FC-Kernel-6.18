"""Read-only checks for the single-module QMP01 candidate. No blind devices or slot changes."""
import sys,os,re,struct,hashlib,subprocess as sp,zlib,json,time,datetime
from pathlib import Path
import live10 as live
from boot_read import parse,cpio,base,sha,chk,BASHS,BASE
from elf64 import versions,sections,bid,modinfo,imports
V=Path(__file__).resolve().parent
FB='E:/android-sdk/platform-tools/fastboot.exe'
R=V.parent
IMG=V/'images/10A-boot.img'
NEWH='07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da'
VENDOR='ab5ab0c527552939f5d7fb468c6e30685f53ce3672b3dd4caaf03832c1526066'
SYSTEM='c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf'
BASEID='2357fde6a96886582fdbba03d2fd996a89141b1c'
NEWID='6279ab9c31678174381a9cdfa6ab7c67c62dace7'
TARGET='lib/modules/qcom_pmic_tcpm.ko'
def log(*a):print(*a,flush=True)
def local():
 before=base()
 after=IMG.read_bytes()
 chk(sha(after)==NEWH and len(after)==31657984,'candidate hash/length')
 a,b=parse(before),parse(after)
 for field in ['kernel','dtb','second','recovery_dtbo']:chk(a[field]==b[field],field)
 chk(before[:16]==after[:16] and before[20:576]==after[20:576] and before[596:4096]==after[596:4096],'metadata')
 sets=[list(cpio(zlib.decompress(x['ramdisk'],31))) for x in (a,b)]
 chk(len(sets[0])==len(sets[1])==196,'entry count')
 dif=[]
 for (name,v,data,*_), (n,w,new,*_) in zip(*sets):
  chk(name==n and v[:6]+v[7:]==w[:6]+w[7:],'cpio metadata')
  if data!=new:
   dif.append(name)
   chk(sha(data)=='601fa45ad2a7e841b8c9c6a20c0a1b68dd8b91fd38220451f36e0540d2792247' and sha(new)=='cff655eba32da900b7d4534e7952378b8c55b00e54f27c4d93dd1c36ef4ed326','module sha')
 chk(dif==[TARGET],'unexpected changes')
 log('Local boot_a control/rollback',len(before),sha(before))
 log('Local 10A',len(after),sha(after),'only',dif)
def root(t,s):
 chk("'" not in s,'quote')
 return live.sh(t,"su 0 sh -c 'set -e; "+s+"'")
def modid(t,name):
 chk(re.fullmatch('[a-zA-Z0-9_]+',name),'name')
 return bytes.fromhex(root(t,'od -An -tx1 /sys/module/'+name+'/notes/.note.gnu.build-id'))[16:].hex()
def disk(t,dev,blk):
 chk(dev in ('by-name/boot_a','mapper/vendor_a','mapper/system_a'),'device')
 cmd='test "$(blockdev --getsize64 /dev/block/'+dev+')" -ge '+str(blk*4096)+'; set -o pipefail; dd if=/dev/block/'+dev+' bs=4096 count='+str(blk)+' 2>/dev/null | sha256sum'
 p=sp.run([live.adb,'-t',t,'shell',"su 0 sh -c 'set -e; "+cmd+"'"],capture_output=True,timeout=42)
 chk(p.returncode==0,'disk read '+dev)
 return p.stdout.decode().strip().split()[0]
def identity_check(t,w):
 sig=live.identity(t)
 chk(sig==live.identity(w),'dual identity changed')
 chk(sig[0].lower()=='tb371fc' and sig[4]=='_a' and sig[2] and sig[1],'model')
 return sig
def health(t,w,post=False,hashall=True,release=None):
 sig=identity_check(t,w)
 state=root(t,'bootctl get-current-slot; bootctl get-active-boot-slot; bootctl is-slot-marked-successful 0; bootctl is-slot-bootable 0; blockdev --getsize64 /dev/block/by-name/boot_a; getprop sys.boot_completed; getprop ro.boot.verifiedbootstate; getprop ro.build.version.release; uname -r').splitlines()
 log('A current/active/successful/bootable, capacity, boot, AVB, release',state)
 chk(state==['0','0','1','1','100663296','1','orange','17','6.18.65-tb371fc-android16-firststage'],'boot state')
 flags=root(t,'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode}; cat /sys/class/typec/port0-partner/supports_usb_power_delivery; cat /sys/class/drm/card*-DP-*/status; cat /sys/class/udc/*/state; cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online; cat /sys/class/power_supply/pm8150b-usb-observed/online').splitlines()
 log('direct',flags)
 chk(flags==['[sink]','host [device]','default','no','disconnected','configured','N','0','1'],'not an ordinary direct USB sink')
 bat=root(t,'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp,status}').splitlines()
 pct,uv,temp=map(int,bat[:3])
 log('battery % uV 0.1C status',bat)
 chk(10<=pct<=100 and 3650000<=uv<=4490000 and 100<=temp<=400,'battery bounds')
 chk(bat[3] in ('Charging','Full','Discharging'),'battery state')
 for name,bid0 in [('qcom_pmic_tcpm',NEWID if post else BASEID),('tcpm','8dbd0eaba1d32924e36cbd8a0e41db27b7f54977'),('ps5169','1f37d416b7ee6221d65cc4899a2454c73ca6b4e3'),('phy_qcom_qmp_combo','8771b94ada2f8f93e577533517d1f1fa1c779941')]:
  if release and name in ('tcpm','qcom_pmic_tcpm'):bid0=release[name]
  actual=modid(t,name)
  log('live',name,actual)
  chk(actual==bid0,'live id '+name)
 chk(root(t,'zcat /proc/config.gz | sha256sum').split()[0]=='c214b7dd12acfec39d8174894101cf713d322674349c0e29f1694202cbb5fd05','config')
 if hashall:
  for dev,blocks,h in [('by-name/boot_a',7729,NEWH if post else BASHS),('mapper/vendor_a',26986,VENDOR),('mapper/system_a',324772,SYSTEM)]:
   if release and dev=='by-name/boot_a':
    h=release['hash'];blocks=release['blocks']
   actual=disk(t,dev,blocks);log('readback',dev,blocks*4096,actual);chk(actual==h,'partition '+dev)
 chk(identity_check(t,w)==sig,'boot/adbd drift')
 log('PASS Android device, power, loaded IDs, config and dual TLS')
 return sig
def hals(t):
 svc=live.sh(t,'service list | grep -E "android.hardware.(health|usb|media.c2|graphics.composer|power|thermal|audio.core|wifi|sensors).*default|SurfaceFlinger:|battery:|display: |usb: |media.player:" | cut -c1-115')
 log(svc)
 chk(all(s in svc for s in ['android.hardware.usb.gadget.IUsbGadget/default','android.hardware.media.c2.IComponentStore/default','SurfaceFlinger:','battery:','usb:']),'core services')
 return svc
if __name__=='__main__':
 local()
 u,w=live.dual()
 health(u,w,len(sys.argv)>1 and sys.argv[1]=='after')
 hals(u)
