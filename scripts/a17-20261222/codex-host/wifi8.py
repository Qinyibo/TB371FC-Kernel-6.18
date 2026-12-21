from site7 import Pair,js,adb,sh,root,hashfile,utc,check,write,trusted,kernel_id,E,ROOT,PROOF,W,ADB,FB,gpt,power
from install7 import exclusive
from pathlib import Path
import subprocess as sp,sys,hashlib,json,os,re,ipaddress,shlex,time,datetime,socket,random,secrets
O='Codex-01a2965a-w08'
R8=E/'live-1221-01a2965a-w08'
R8.mkdir(exist_ok=True)
def own():
    check([(x['id'],x['owner']) for x in js(E/'queue.json')if x['state']=='active']==[('08D',O)],'task owner')
def log(*a):
    line=utc()+' '+' '.join(map(str,a));print(line,flush=True)
    with (R8/'work.log').open('a',encoding='utf8')as f:f.write(line+'\n')
def pair():
    own();d=Pair();d.verify();check(trusted(d.tag[1]),'unit')
    return d
def peer(t):
    ip=sh(t,"ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1")
    check(ipaddress.ip_address(ip).is_private and ipaddress.ip_address(ip).version==4,'target address')
    port=int(sh(t,'dumpsys adb | sed -n "s/^ *tls_port=//p"'))
    check(1024<port<=65535 and port!=5555,'paired TLS only')
    return ip,port
def snap(t):
    txt=root(t,r"""
set +e
echo uptime=$(cut -d" " -f1 /proc/uptime)
echo screen=$(dumpsys power|sed -n 's/^  mWakefulness=//p'|head -1)
echo mem=$(cat /sys/power/mem_sleep)
echo success=$(cat /sys/power/suspend_stats/success)
echo fail=$(cat /sys/power/suspend_stats/fail)
echo reason=$(cat /sys/kernel/wakeup_reasons/last_resume_reason|head -3)
echo duration=$(cat /sys/kernel/wakeup_reasons/last_suspend_time)
echo rtc=$(cat /sys/class/rtc/rtc0/wakealarm)
echo usb=$(cat /sys/class/udc/*/state)
echo usbpower=$(cat /sys/class/power_supply/pm8150b-usb-observed/online)
echo level=$(cat /sys/class/power_supply/mm8013/capacity)
echo volt=$(cat /sys/class/power_supply/mm8013/voltage_now)
echo temp=$(cat /sys/class/power_supply/mm8013/temp)
echo charge=$(dumpsys battery|sed -n 's/^  Charge counter: //p')
echo wake=$(cat /sys/class/net/wlan0/device/power/wakeup)
echo wow=$(iw phy phy0 wowlan show|grep -ci enabled)
echo patterns=$(iw phy phy0 wowlan show|grep -ci 'pattern:')
echo changes=$(cat /sys/class/net/wlan0/carrier_changes)
echo link=$(cat /sys/class/net/wlan0/operstate)
echo addr=$(ip -o -4 addr show wlan0 scope global|wc -l)
echo route=$(ip -4 route show table wlan0|grep -c '^default')
echo deauth=$(dmesg |grep -c 'wlan0: deauthenticating')
echo assoc=$(dmesg |grep -c 'wlan0: associated')
echo fw=$(dmesg|grep -c 'mhi0: Requested to power ON')
echo err=$(dmesg|grep -ciE 'ath11k.*(failed|timed out|timeout|RDDM|crash|WARN)')
echo pme=$(awk '/PCIe PME/{for(i=2;i<=9;i++)s+=$i}END{print s+0}' /proc/interrupts)
echo tls=$(settings get global adb_wifi_enabled)
echo tlshasport=$(dumpsys adb|grep -cE 'tls_port=[1-9][0-9]+')
echo adbd=$(pidof adbd)
echo supp=$(pidof wpa_supplicant)
echo sys=$(pidof system_server)
echo power_off=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)
echo last_dev=$(cat /sys/power/suspend_stats/last_failed_dev)
echo last_step=$(cat /sys/power/suspend_stats/last_failed_step)
exit 0""",12)
    res=dict(x.split('=',1)for x in txt.splitlines()if '=' in x)
    check(all(re.fullmatch(r'[a-z_]+',k)and len(v)<140 for k,v in res.items()),'snapshot')
    return res
def traces(t):
    x=root(t,r"""dmesg|grep -E 'PM: suspend (entry|exit)|PM: pm_system_irq_wakeup|Resume caused by IRQ|PM: (Some devices|failed)|ath11k[^ ]* .* (failed|wow|WoW|suspend|fw_version)|mhi0: Requested to power ON|wlan0: (deauthenticating|associated)|suspend abort|suspend aborted|dpm_run_callback|failed to suspend|early wake event'|tail -35 || :""")
    return [re.sub(r'((?:[0-9a-fA-F]{2}:){5})[0-9a-fA-F]{2}','[radio]',a)[:150]for a in x.splitlines()]
def record(name,doc):
    file=R8/(name+'-'+str(time.time_ns())+'.json');write(file,doc);log(file.name);return file
def req(d):
    t=d.u
    check(root(t,'cat /sys/class/typec/port0/{power_role,data_role};cat /sys/class/typec/port0-partner/accessory_mode;cat /sys/class/drm/card*-DP-*/status;cat /sys/class/udc/*/state').splitlines()==['[sink]','host [device]','none','disconnected','configured'],'direct only')
    before=snap(t);g=d.gate()
    check(not g['interactive'] and not g['screenOn']and not g['playing'] and g['displayCount']==1 and int(before['level'])>=20 and int(before['temp'])<=400 and before['link']=='up'and before['screen']=='Asleep' and not before['rtc'] and before['power_off']=='N','test gate')
    return before
def nonce(t,sec=5):
    token=secrets.token_hex(5);t0=time.monotonic()
    try:
        s=sh(t,'printf '+token,sec)
        return dict(ok=s==token,elapsed=round(time.monotonic()-t0,3))
    except (sp.TimeoutExpired,RuntimeError)as e:
        return dict(ok=False,error=type(e).__name__,elapsed=round(time.monotonic()-t0,3))
def compare(a,b):
    return {k:[a.get(k),v] for k,v in b.items()if a.get(k)!=v}
def suspend(d,sec,probe,delay):
    own();t=d.u
    before=req(d)
    pre=peer(t)
    check(nonce(d.w)['ok'],'wireless response')
    rec=dict(start=utc(),boot=d.key,pre=before,kind=probe,safetySec=sec,delay=delay)
    check(5<=sec<=3600 and 0<=delay<sec-3,'alarm bounds')
    d.verify()
    command='test -z "$(cat /sys/class/rtc/rtc0/wakealarm)" && rtcwake -u -d /dev/rtc0 -m mem -s '+str(sec)
    log('s2idle test, RTC deadline',sec,'event',probe,delay,'wow',before['wow'],'usb',before['usb'])
    start=time.monotonic()
    proc=sp.Popen([str(ADB),'-t',str(t),'shell','su 0 sh -c '+shlex.quote(command)],stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        if delay and probe!='none':
            try:proc.wait(timeout=delay);rec['endedBeforeProbe']=True
            except sp.TimeoutExpired:
                rec['when']=round(time.monotonic()-start,3)
                if probe=='adb':rec['event']=nonce(d.w,min(sec-delay+4,12))
                elif probe=='udp':
                    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:rec['event']=s.sendto(secrets.token_bytes(24),(pre[0],45678))
                elif probe=='ping':
                    rec['event']=sp.run(['ping.exe','-n','1','-w','4100',pre[0]],capture_output=True,timeout=7).returncode
        out,err=proc.communicate(timeout=sec+16)
        rec.update(rc=proc.returncode,elapsed=round(time.monotonic()-start,3),info=(out+err).decode('utf8','replace').strip()[:230])
        log('suspend returned',rec['rc'],rec['elapsed'],rec['info'][:80])
    except sp.TimeoutExpired:
        rec['timeout']=True
        proc.kill();proc.communicate()
    try:
        after=snap(t);rec['post']=after;rec['trace']=traces(t)
        rec['originalTls']=nonce(d.w,4)
        if after['link']=='up' and after['tlshasport']=='1' and after['addr']=='1':
            ip,port=peer(t);rec.update(ipSame=ip==pre[0],portSame=port==pre[1])
        log('delta',compare(before,after),'prior TLS',rec['originalTls'],'test event',rec.get('event'))
        print('\n'.join(rec['trace'][-10:]))
    finally:record('suspend-'+probe,rec)
if __name__=='__main__':
    with exclusive():
        d=pair()
        if sys.argv[1]=='show':
            a=snap(d.u);print(a);record('start',dict(state=a,stamp=utc(),boot=d.key,trace=traces(d.u)))
        if sys.argv[1]=='sleep':suspend(d,int(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
