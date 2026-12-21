"""One guarded boot_a update from the verified 07 image. No automatic retry or rollback."""
from pathlib import Path
import sys
Q=Path(__file__).resolve().parent
sys.path.insert(0,str(Q.parent/'build-01a291a2-r2'))
from fbguard import *
from deploy10 import reconnect
old=V/'images/07-level-boot.img'
new=Q/'NET35-61f23819.img'
h0='5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0'
h1='61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce'
vend='ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5'
config='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
def verify():
 a=old.read_bytes();b=new.read_bytes()
 chk(sha(a)==h0 and len(a)==31657984 and sha(b)==h1 and len(b)==31662080,'images')
 A,B=parse(a),parse(b)
 chk(A['ramdisk']==B['ramdisk'] and A['dtb']==B['dtb'] and A['kernel']!=B['kernel'],'scope')
 chk(a[12:576]==b[12:576] and a[596:4096]==b[596:4096],'header')
 chk(sha(B['dtb'])=='9d059e3dc4bbb8645341c639d5ca33601f747a7da1563cb2c21e84081e90bc16','DTB')
 chk(sha(zlib.decompress(B['kernel'],31))=='f8f84a298afcf9e54d9d915ca6ab3ac604890e357084cc045838221fc7e89b66','kernel')
 chk('6895 unresolved or mismatched 0' in (Q/'abi.log').read_text(),'modules')
 chk('PASS empty identical' in (Q/'pack.log').read_text(),'roundtrip')
def readback(u,w,post):
 sig=identity_check(u,w)
 for part,n,h in [('by-name/boot_a',7730 if post else 7729,h1 if post else h0),('mapper/vendor_a',26987,vend),('mapper/system_a',324772,SYSTEM)]:
  a=disk(u,part,n);log('read',part,n*4096,a);chk(a==h,'wrong digest '+part)
 chk(root(u,'cat /sys/module/tb371fc_smb1396_pps/parameters/enable')=='N','pump')
 chk(identity_check(u,w)==sig,'new session')
def postchecks(u,w):
 readback(u,w,True)
 chk(root(u,'zcat /proc/config.gz | sha256sum').split()[0]==config,'config')
 for n,h in [('qcom_pmic_tcpm',NEWID),('tcpm','8dbd0eaba1d32924e36cbd8a0e41db27b7f54977'),('phy_qcom_qmp_combo','8771b94ada2f8f93e577533517d1f1fa1c779941'),('ps5169','1f37d416b7ee6221d65cc4899a2454c73ca6b4e3')]:
  b=modid(u,n);log(n,b);chk(b==h,'module '+n)
 log(root(u,'bootctl get-current-slot; bootctl get-active-boot-slot; bootctl is-slot-marked-successful 0; cat /sys/class/udc/*/state; getprop init.svc.vendor.usb-gadget; cat /sys/class/power_supply/mm8013/status'))
 hals(u)
 log('PASS Android and all partition digests')
def main():
 chk(sys.argv[1:]==['write-61f23819-once'],'explicit action')
 verify()
 chk(not devices() and not (Q/'.attempted').exists(),'transport')
 u,w=live.dual();sig=health(u,w,True,False)
 readback(u,w,False)
 chk(trusted(sig[1],json.loads((V/'.local-10A.json').read_text())),'device')
 chk(live.sh(u,'settings get global adb_wifi_enabled')=='1','wireless')
 salt=secrets.token_bytes(32)
 tag={'salt':salt.hex(),'unit':sha(salt+sig[1].encode()),'session':sha(salt+sig[2].encode()),'epoch':time.time()}
 with (Q/'.target').open('x') as f:json.dump(tag,f)
 chk(call([live.adb,'-t',u,'reboot','bootloader'],15)[0]==0,'transition')
 log('bootloader requested')
 s=wait_fb(tag);fbcheck(s,tag)
 verify()
 chk(devices()==[s] and time.time()-tag['epoch']<90,'transport changed')
 with (Q/'.attempted').open('x') as f:f.write(h1)
 rc,out=call([FB,'-s',s,'flash','boot_a',str(new)],80)
 log('status',rc,out.replace(s,'[unit]'))
 errors=[l for l in out.splitlines() if 'FAILED' in l or 'error:' in l]
 chk(all(l.startswith('Fetching super ') and 'unknown command' in l and 'fetch:super:' in l for l in errors),'failure; no retry')
 chk(rc==0 and out.count('Writing')==1 and re.search(r"Writing 'boot_a'\s+OKAY",out) and "Sending 'boot_a'" in out,'write')
 chk(getvar(s,'current-slot')=='a' and getvar(s,'slot-unbootable:a')=='no','slot')
 chk(call([FB,'-s',s,'reboot'],12)[0]==0,'reboot')
 log('reboot once',datetime.datetime.now().isoformat())
 u,w=reconnect(tag)
 postchecks(u,w)
if __name__=='__main__':main()
