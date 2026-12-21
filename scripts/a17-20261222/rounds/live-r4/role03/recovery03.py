"""One ordinary system boot from the verified idle TWRP recovery. Read-only until reboot."""
from device03 import *
def recovery():
 owner();local();tag=json.loads(TAG.read_text())
 xs=[(s,t) for s,state,t in rows() if state=='recovery']
 check(len(xs)==1 and trusted(xs[0][0],tag) and not devices(),'TWRP identity')
 u=xs[0][1]
 check(sh(u,'getprop ro.twrp.version').startswith('3.7.1') and sh(u,'getprop ro.boot.slot_suffix')=='_a','recovery mode')
 for dev,(size,d) in [('by-name/boot_a',NEW[1:]),('mapper/vendor_a',VENDOR),('mapper/system_a',SYSTEM)]:
  h=sh(u,'head -c '+str(size)+' /dev/block/'+dev+' | sha256sum',45).split()[0]
  log(dev,size,h);check(h==d,'unexpected partition contents')
 p=sh(u,'cat /sys/class/power_supply/battery/{capacity,voltage_now,temp,status}').splitlines()
 nums=list(map(int,[t for t in p if t.strip()][:3]));log('TWRP charge/voltage/temperature',nums)
 check(nums[0]>=10 and 3650000<=nums[1]<=4490000 and 100<=nums[2]<=400,'power')
 check('configured' in sh(u,'cat /sys/class/udc/*/state') and sh(u,'cat /sys/class/power_supply/usb/real_type')=='USB','wired USB')
 check(sh(u,'getprop ro.boot.slot_suffix')=='_a','A slot')
 owner();check([(s,t) for s,state,t in rows() if state=='recovery']==xs,'TWRP changed')
 with (A/'.twrp-system-once').open('x') as f:f.write(str(time.time()))
 log('normal reboot only',datetime.datetime.now().isoformat())
 adb('-t',u,'reboot',tm=15)
 android(True,tag)
if __name__=='__main__':
 try:
  check(sys.argv[1:]==['system-once'],'system-once only')
  recovery()
 except Exception as ex:
  log('STOP',type(ex).__name__,str(ex) if type(ex) is RuntimeError else 'inspect')
  sys.exit(1)
