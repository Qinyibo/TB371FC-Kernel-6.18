from install7 import *
from collections import Counter
r=rows()
print('transport classes',Counter([st for s,st,t in r]))
for s,st,t in r:
    if ':'not in s and trusted(s):
        print('pinned',st,t)
        if st=='device':
            print(sh(t,'getprop ro.product.device;getprop ro.boot.slot_suffix;getprop sys.boot_completed;getprop init.svc.bootanim;getprop init.svc.surfaceflinger;getprop init.svc.zygote;pidof adbd;getprop ro.boot.bootreason;getprop ro.bootmode'))
        if st=='recovery':print(sh(t,'getprop ro.twrp.version;getprop ro.boot.slot_suffix'))
f=fastboot()
if f:print('verified fastboot',len(f),[trusted(s)for s in f])
