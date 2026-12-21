from pathlib import Path
import sys
Q=Path(__file__).resolve().parent
sys.path.insert(0,str(Q.parent/'build-01a291a2-r2'))
from fbguard import *
from deploy10 import reconnect
vend='ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5'
config='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
ids0={'tcpm':'8dbd0eaba1d32924e36cbd8a0e41db27b7f54977','qcom_pmic_tcpm':'6279ab9c31678174381a9cdfa6ab7c67c62dace7'}
ids1={'tcpm':'63c9531af271c57863226622bf2bec6b7ca2a27c','qcom_pmic_tcpm':'3e43d4feca485722073d186556396969d7767242'}

host=Q/'torch26'
old=Q/'BC12-0fc4c1ba.img'
new=host/'LED26-3b015743.img'
h0='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6'
h1='3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a'
ids0=ids1.copy()
attempt=host/'.attempt-3b015743'
tagfile=host/'.target-3b015743'
def verify():
 a=old.read_bytes();b=new.read_bytes()
 chk(sha(a)==h0 and sha(b)==h1 and len(a)==len(b)==31666176,'images')
 A,B=parse(a),parse(b)
 for fld in ('kernel','ramdisk','second','recovery_dtbo'):chk(A[fld]==B[fld],'scope '+fld)
 chk(sha(A['dtb'])=='9d059e3dc4bbb8645341c639d5ca33601f747a7da1563cb2c21e84081e90bc16' and sha(B['dtb'])=='4f6958cfef113d16310ff01191e912fa6472f880b164a88f3df8b3079d87bc69','DTB')
 chk(a[:576]==b[:576] and a[596:1648]==b[596:1648] and a[1652:4096]==b[1652:4096],'metadata')
 chk(sha(zlib.decompress(B['kernel'],31))=='999f24c8314b1eae4907b9285cd9e67146950ac2e509ade1a5b1a03799993ebc','kernel')
 chk(sha((host/'26-static.dtb').read_bytes())==sha(B['dtb']),'compiled output')
 z=(host/'check.log').read_text()
 chk('PASS every remaining property' in z and '4 negatives rejected' in z and 'PASS boot empty' in z and h1 in z,'offline verification')
 chk('6902 CRC checks, no mismatches' in (Q/'attach-pack.log').read_text(),'module baseline')
 log('base/rollback',len(a),h0)
 log('candidate',len(b),h1,'only DTB, PMIC5 torch default off and 50mA')
def inspectled(u,post):
 f=root(u,'cd /sys/firmware/devicetree/base/soc@0/spmi@c440000; if [ -e pmic@4/led-controller@d300 ];then echo old_present;else echo old_absent;fi; cat pmic@5/led-controller@d300/led-0/function | tr -d "\\\\000"; echo; cat pmic@5/led-controller@d300/led-0/default-state | tr -d "\\\\000"; echo; od -An -tx1 pmic@5/led-controller@d300/led-0/led-max-microamp; readlink -f /sys/class/leds/white:torch/device; readlink -f /sys/class/leds/white:torch/device/driver')
 log('probe-only',f)
 lines=f.replace('\0','').splitlines()
 chk(lines[0]==('old_absent' if post else 'old_present'),'old target')
 chk('torch' in lines and 'off' in lines and '00 00 c3 50' in f,'torch properties')
 chk('0-05/c440000.spmi:pmic@5:led-controller@d300' in f and 'drivers/tb371fc-torch-led' in f,'torch driver')
 text=root(u,'dmesg | grep -Ei "led-controller@d300|tb371fc.*torch|OF: overlay: WARNING" | tail -18')
 log(text)
 if post:
  chk('pmic@4:led-controller@d300' not in text and 'applied pmic@5' not in text and 'pmic@4/compatible' not in text and 'pmic@4/reg' not in text,'stale overlay')
  chk('type=0x18 subtype=0x04' in text and 'max=50mA' in text,'probe')
  log('PASS static PMIC5 only; no lamp test')
def livecheck(post):
 u,w=live.dual()
 sig=identity_check(u,w)
 chk(trusted(sig[1],json.loads((V/'.local-10A.json').read_text())),'unit')
 state=root(u,'bootctl get-current-slot; bootctl get-active-boot-slot; bootctl is-slot-marked-successful 0; bootctl is-slot-bootable 0; blockdev --getsize64 /dev/block/by-name/boot_a; getprop sys.boot_completed; getprop ro.boot.verifiedbootstate; getprop ro.build.version.release; uname -r').splitlines()
 log('A current/active/successful/bootable, capacity, boot, AVB, release',state)
 chk(state==['0','0','1','1','100663296','1','orange','17','6.18.65-tb371fc-android16-firststage'],'boot state')
 chk(live.sh(u,'settings get global adb_wifi_enabled')=='1','wireless')
 for name,h in {**(ids1 if post else ids0),'ps5169':'1f37d416b7ee6221d65cc4899a2454c73ca6b4e3','phy_qcom_qmp_combo':'8771b94ada2f8f93e577533517d1f1fa1c779941'}.items():
  b=modid(u,name);log(name,b);chk(b==h,'module '+name)
 chk(root(u,'zcat /proc/config.gz | sha256sum').split()[0]==config,'config')
 for part,n,h in [('by-name/boot_a',7731,h1 if post else h0),('mapper/vendor_a',26987,vend),('mapper/system_a',324772,SYSTEM)]:
  a=disk(u,part,n);log('read',part,n*4096,a);chk(a==h,'wrong digest '+part)
 hals(u)
 inspectled(u,post)
 flags=root(u,'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode}; cat /sys/class/typec/port0-partner/supports_usb_power_delivery; cat /sys/class/drm/card*-DP-*/status; cat /sys/class/udc/*/state; cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online; cat /sys/class/power_supply/pm8150b-usb-observed/online; cat /config/usb_gadget/g1/idProduct /config/usb_gadget/g1/UDC; getprop sys.usb.config').splitlines()
 log('usb',flags)
 chk(flags==['[sink]','host [device]','default','no','disconnected','configured','N','0','1','0x4ee7','a600000.usb','adb'],'direct USB mode')
 bat=root(u,'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp,status}').splitlines()
 pct,uv,temp=map(int,bat[:3]);log('battery pct uV 0.1C',bat)
 chk(10<=pct<=100 and 3650000<=uv<=4490000 and 100<=temp<=400,'battery bounds')
 chk(bat[3] in ('Charging','Full','Discharging'),'battery state')
 chk(identity_check(u,w)==sig,'new session')
 log('PASS same boot, adbd, verified TLS, Android hardware, slot and partition digests')
 return u,w,sig
def main():
 chk(sys.argv[1:] in (['pre'],['post'],['write-3b015743-once']),'explicit action')
 verify()
 if sys.argv[1]=='post':livecheck(True);return
 chk(not devices() and not attempt.exists() and not tagfile.exists(),'transport or prior attempt')
 u,w,sig=livecheck(False)
 if sys.argv[1]=='pre':return
 salt=secrets.token_bytes(32)
 tag={'salt':salt.hex(),'unit':sha(salt+sig[1].encode()),'session':sha(salt+sig[2].encode()),'epoch':time.time()}
 with tagfile.open('x') as f:json.dump(tag,f)
 chk(call([live.adb,'-t',u,'reboot','bootloader'],15)[0]==0,'transition')
 log('bootloader requested')
 s=wait_fb(tag);fbcheck(s,tag)
 verify()
 chk(devices()==[s] and time.time()-tag['epoch']<90,'transport changed')
 with attempt.open('x') as f:f.write(h1)
 rc,out=call([FB,'-s',s,'flash','boot_a',str(new)],80)
 log('status',rc,out.replace(s,'[unit]'))
 errors=[l for l in out.splitlines() if 'FAILED' in l or 'error:' in l]
 chk(all(l.startswith('Fetching super ') and 'unknown command' in l and 'fetch:super:' in l for l in errors),'failure; no retry')
 chk(rc==0 and out.count('Writing')==1 and re.search(r"Writing 'boot_a'\s+OKAY",out) and "Sending 'boot_a'" in out,'write')
 chk(getvar(s,'current-slot')=='a' and getvar(s,'slot-unbootable:a')=='no','slot')
 chk(call([FB,'-s',s,'reboot'],12)[0]==0,'reboot')
 log('reboot once',datetime.datetime.now().isoformat())
 u,w=reconnect(tag)
 livecheck(True)
if __name__=='__main__':main()
