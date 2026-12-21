from install7 import *
owner()
end=time.monotonic()+int(sys.argv[1])
while time.monotonic()<end:
    a=[(s,st,t)for s,st,t in rows()if ':'not in s and '_adb-tls'not in s and st in ('device','recovery','sideload')]
    if a:
        check(len(a)==1 and trusted(a[0][0]),'unit changed')
        s,st,t=a[0];log('transport',st,t)
        if st=='recovery':
            print(sh(t,'getprop ro.product.device; getprop ro.twrp.version; getprop ro.boot.slot_suffix; command -v base64; cat /sys/class/power_supply/battery/{temp,capacity,voltage_now,status}; ls -l /dev/block/mapper/vendor_a'),flush=True)
        if st=='device':
            print(sh(t,'getprop ro.bootmode;getprop sys.boot_completed;getprop ro.product.device'))
        break
    f=fastboot()
    if f:
        check(len(f)==1 and trusted(f[0]),'other FB unit')
        log('fastboot',var(f[0],'product'),var(f[0],'is-userspace'))
        break
    time.sleep(.45)
else:log('no transport')
