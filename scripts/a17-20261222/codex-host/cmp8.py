"""One controlled test only. Restore the station rule when done."""
from idle8 import *
mode=sys.argv[1]
check(mode in ['unicast','ipv4','disconnect','l3','data','unicastip','negative','icmp','tcp'],'case')
with exclusive():
    d=pair();own()
    t=d.u;req(d)
    check(root(t,'iw phy phy0 wowlan show')=='WoWLAN is disabled.','existing config')
    extra=''
    if mode!='disconnect':
        extra=' patterns 0+$(cat /sys/class/net/wlan0/address):-:-:-:-:-:-:-:-'
    if mode=='ipv4':
        ip,_=peer(t);extra+=' 38+'+':'.join('%02x'%int(v) for v in ip.split('.'))
    if mode=='l3':
        extra=' patterns 12+08:00 12+86:dd'
    if mode=='unicastip':
        extra=' patterns 0+$(cat /sys/class/net/wlan0/address):-:-:-:-:-:-:08:00 0+$(cat /sys/class/net/wlan0/address):-:-:-:-:-:-:86:dd'
    if mode=='data':
        extra=' patterns 23+06'+':-'*23+':18 23+06'+':-'*23+':02 23+01'
    if mode=='negative':
        extra=' patterns 14+<MAC>:<MAC>'
    if mode=='icmp':
        extra=' patterns 23+01'
    if mode=='tcp':
        extra=' patterns 23+06'
    root(t,'iw phy phy0 wowlan enable disconnect gtk-rekey-failure'+extra)
    try:
        wow=root(t,'iw phy phy0 wowlan show')
        check('enabled'in wow and 'enabled'==root(t,'cat /sys/class/net/wlan0/device/power/wakeup'),'arm')
        log('temporary nl80211',mode,'armed')
        go(d,int(sys.argv[2]),sys.argv[3],float(sys.argv[4]))
    finally:
        u=usb_now()
        if u and trusted(sh(u,'getprop ro.serialno'))and sh(u,'cat /proc/sys/kernel/random/boot_id')==d.tag[2] and root(u,'iw phy phy0 wowlan show')==wow:
            root(u,'iw phy phy0 wowlan disable')
            log('restored',root(u,'iw phy phy0 wowlan show'))
        else:log('check test rule and transport before doing anything else')
