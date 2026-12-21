"""NET35 -> BC12. A single attended boot_a write; rollback is a separate manual decision."""
from pathlib import Path
import sys
Q=Path(__file__).resolve().parent
sys.path.insert(0,str(Q.parent/'build-01a291a2-r2'))
from fbguard import *
from deploy10 import reconnect
old=Q/'NET35-61f23819.img'
new=Q/'BC12-0fc4c1ba.img'
h0='61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce'
h1='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6'
vend='ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5'
config='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
ids0={'tcpm':'8dbd0eaba1d32924e36cbd8a0e41db27b7f54977','qcom_pmic_tcpm':'6279ab9c31678174381a9cdfa6ab7c67c62dace7'}
ids1={'tcpm':'63c9531af271c57863226622bf2bec6b7ca2a27c','qcom_pmic_tcpm':'3e43d4feca485722073d186556396969d7767242'}
host=Q/'attach'
attempt=host/'.attempt-0fc4c1ba'
tagfile=host/'.target-0fc4c1ba'
def verify():
 a=old.read_bytes();b=new.read_bytes()
 chk(sha(a)==h0 and len(a)==31662080 and sha(b)==h1 and len(b)==31666176,'images')
 A,B=parse(a),parse(b)
 chk(A['dtb']==B['dtb'] and A['kernel']!=B['kernel'] and A['second']==B['second'] and A['recovery_dtbo']==B['recovery_dtbo'],'scope')
 chk(a[:8]==b[:8] and a[12:16]==b[12:16] and a[20:576]==b[20:576] and a[596:4096]==b[596:4096],'header')
 chk(sha(B['dtb'])=='9d059e3dc4bbb8645341c639d5ca33601f747a7da1563cb2c21e84081e90bc16','DTB')
 chk(sha(zlib.decompress(B['kernel'],31))=='999f24c8314b1eae4907b9285cd9e67146950ac2e509ade1a5b1a03799993ebc','kernel')
 x,y=[list(cpio(zlib.decompress(t['ramdisk'],31))) for t in (A,B)]
 chk(len(x)==len(y)==196,'entry count')
 dif={}
 for (n,v,c,*_), (n2,v2,c2,*_) in zip(x,y):
  chk(n==n2 and v[:6]+v[7:]==v2[:6]+v2[7:],'archive drift')
  if c!=c2:dif[n]=sha(c2)
 chk(dif=={'lib/modules/qcom_pmic_tcpm.ko':'144c48f24bcb0cec88952e8deac02dbf99910b6f01578b8db45415e104135e4f','lib/modules/tcpm.ko':'33160a3bb85b259c604ba754c5c1f4b8eea8224376fd99110e699cff5a495d66'},'modules')
 summary=(Q/'attach-pack.log').read_text()
 chk('6902 CRC checks, no mismatches' in summary and 'PASS empty identical' in summary and h1 in summary,'validation')
 chk((Q/'attach-host.log').read_text().count('PASS')==3,'host tests')
 chk(sha((host/'bc12-attach.patch').read_bytes())=='67c0d41b17173cbef3e6c249c64a9ec9c98cad62e6c5681b73d710e6414c3267','source')
 log('base/rollback',len(a),h0)
 log('candidate',len(b),h1,'kernel and',list(dif))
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
 for part,n,h in [('by-name/boot_a',7731 if post else 7730,h1 if post else h0),('mapper/vendor_a',26987,vend),('mapper/system_a',324772,SYSTEM)]:
  a=disk(u,part,n);log('read',part,n*4096,a);chk(a==h,'wrong digest '+part)
 hals(u)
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
 chk(sys.argv[1:] in (['pre'],['post'],['write-0fc4c1ba-once']),'explicit action')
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
