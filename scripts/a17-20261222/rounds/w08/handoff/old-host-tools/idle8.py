"""Bounded s2idle experiment through the standard gadget soft-connect ABI. No permanent changes."""
from wifi8 import *
from install7 import rows
def usb_now():
    found=[t for s,st,t in rows() if ':'not in s and st=='device'and trusted(s)]
    return found[0]if len(found)==1 else None
def send(pre,kind,w):
    now=time.monotonic()
    if kind=='adb':return nonce(w,8)
    if kind=='datagram':
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            size=s.sendto(secrets.token_bytes(14),(pre[0],45678))
        return dict(bytes=size,elapsed=time.monotonic()-now)
    if kind=='ping':
        r=sp.run(['ping.exe','-4','-n','1','-w','4900',pre[0]],capture_output=True,timeout=6)
        return dict(ok=(r.returncode==0 and b'TTL=' in r.stdout.upper()),elapsed=time.monotonic()-now)
    raise ValueError('test')
def go(d,sec,kind,delay):
    check(kind in ['none','ping','adb','datagram']and 5<=sec<=1800 and 0<=delay<sec-3,'test')
    own();t=str(d.u)
    a=req(d)
    check(root(t,'getprop sys.usb.config;cat /sys/class/udc/a600000.usb/function;cat /sys/class/rtc/rtc0/device/power/wakeup').splitlines()==['adb','g1','enabled'],'adb-only, RTC rescue')
    pre=peer(t);check(nonce(d.w)['ok'],'baseline TLS')
    experiment=dict(before=a,stamp=utc(),boot=d.key,kind=kind,deadline=sec,delay=delay)
    d.verify()
    shell=r"""set -eu
trap '' HUP PIPE
exec </dev/null >/dev/null 2>&1
u=/sys/class/udc/a600000.usb/soft_connect
test "$(cat /sys/class/udc/a600000.usb/state)" = configured
test "$(cat /sys/class/drm/card*-DP-*/status)" = disconnected
test "$(getprop sys.usb.config)" = adb
test -z "$(cat /sys/class/rtc/rtc0/wakealarm)"
rtcwake -u -d /dev/rtc0 -m no -s LIMIT
alarm=$(cat /sys/class/rtc/rtc0/wakealarm)
test -n "$alarm"
restore(){
 trap - EXIT
 echo connect > "$u"
 if test "$(cat /sys/class/rtc/rtc0/wakealarm)" = "$alarm";then echo 0 > /sys/class/rtc/rtc0/wakealarm;fi
}
trap restore EXIT
echo disconnect > "$u"
echo mem >/sys/power/state
""".replace('LIMIT',str(sec))
    automatic=os.environ.get("SUSPEND_AUTO","1")=="1"
    # A normal autosuspend freezes this short, single-run controller along
    # with userspace. No wireless request is needed to start the run.
    if automatic:shell=shell.replace("echo mem >/sys/power/state","sleep 1")
    if automatic and os.environ.get("QUIET")=="1":
        # Only the host waits for the pre-test ADB response to settle.
        time.sleep(2)
    experiment['auto']=automatic
    cmd='su 0 sh -c '+shlex.quote('nohup setsid sh -c '+shlex.quote(shell)+' </dev/null >/dev/null 2>&1 &')
    log('single controlled s2idle',kind,delay,'RTC safety',sec,'wow',a['wow'],'usb data soft disconnect, USB power remains')
    start=time.monotonic()
    p=sp.Popen([str(ADB),'-t',t,'shell',cmd],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    gone=False
    try:
        while time.monotonic()-start<sec+90:
            elapsed=time.monotonic()-start
            u=usb_now()
            if not u:gone=True
            if gone and u:
                experiment['usbAt']=round(elapsed,3);break
            if not gone and p.poll()!=None and elapsed>2:
                experiment['early']=p.returncode;break
            if gone and kind!='none'and 'event'not in experiment and elapsed>=delay:
                experiment['triggerAt']=round(time.monotonic()-start,3)
                experiment['event']=send(pre,kind,d.w)
                log('single inbound',kind,experiment['event'])
            time.sleep(.19 if elapsed<6 or elapsed>=delay else min(.8,delay-elapsed))
        check(u,'USB not back, do not retry')
        experiment.update(usbDetached=gone,returned=round(time.monotonic()-start,3))
        check(trusted(sh(u,'getprop ro.serialno')),'wrong device')
        after=snap(u)
        experiment.update(after=after,trace=traces(u),sameBoot=sh(u,'cat /proc/sys/kernel/random/boot_id')==d.tag[2])
        log('elapsed',experiment['returned'],'delta',compare(a,after))
        print('\n'.join(experiment['trace'][-11:]),flush=True)
        experiment['sameTransport']=nonce(d.w,4)
        log('original ADB wireless',experiment['sameTransport'])
        deadline=time.monotonic()+35
        while time.monotonic()<deadline:
            if sh(u,'settings get global adb_wifi_enabled')=='0':break
            try:ip,port=peer(u)
            except Exception:time.sleep(.5);continue
            experiment.update(sameIp=ip==pre[0],samePort=port==pre[1])
            try:d2=pair()
            except Exception:time.sleep(.5);continue
            experiment.update(dual=d2.key==d.key,final=snap(d2.u),transportUnchanged=d2.w==d.w)
            log('after',[(k,experiment[k])for k in ('dual','sameIp','samePort','transportUnchanged')]);break
    finally:
        if p.poll()==None:
            try:p.wait(timeout=2)
            except sp.TimeoutExpired:p.terminate()
        experiment['exit']=p.poll()
        record('usbtest-'+kind,experiment)
if __name__=='__main__':
    with exclusive():go(pair(),int(sys.argv[1]),sys.argv[2],float(sys.argv[3]))
