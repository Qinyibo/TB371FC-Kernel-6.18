"""ADB over a previously verified USB+TLS pair. Capture counts only. No SSIDs or IPs are logged."""
from pathlib import Path
import time,subprocess as sp,sys,hashlib,json,datetime,re
Q=Path(__file__).resolve().parent;P=Q.parent/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from live10 import adb,check,run,identity,dual,sh
from fbguard import trusted
def log(*a):print(datetime.datetime.now().isoformat(timespec='seconds'),*a,flush=True)
def pair():
 u,w=dual()
 sig=identity(u)
 check(trusted(sig[1],json.loads((P/'.local-10A.json').read_text())) and sig[4]=='_a','unit')
 return u,w
def wifiid(w):
 f=json.loads((P/'.field.json').read_text());s=identity(w)
 check(len(s)==5 and hashlib.sha256(('|'.join(s[:3]+s[-1:])).encode()).hexdigest()==f['token'],'changed unit or boot')
 return s
def wifi():
 w=json.loads((P/'.field.json').read_text())['t']
 wifiid(w);return w
def root(t,cmd,sec=9):
 check("'" not in cmd,'quotes')
 p=sp.run([adb,'-t',t,'shell',"su 0 sh -c 'set -e\n"+cmd+"'"],timeout=sec,capture_output=True)
 if p.returncode:
  z=p.stdout+p.stderr
  codes=re.findall(rb'\(-\d+\)',z)
  raise RuntimeError('device request rc='+str(p.returncode)+' errno='+str(codes[-1:]))
 return p.stdout.decode(errors='replace').strip()
def snap(t):
 script=r'''
echo -n uptime_s=;cut -d" " -f1 /proc/uptime
echo -n wake=; dumpsys power | grep "^  mWakefulness=" | cut -d= -f2
echo -n suspend=;cat /sys/power/suspend_stats/success
echo -n fail=;cat /sys/power/suspend_stats/fail
echo -n usb=;cat /sys/class/udc/a600000.usb/state
echo -n power=;cat /sys/class/power_supply/pm8150b-usb-observed/online
echo -n link=;cat /sys/class/net/wlan0/operstate
echo -n carrier_changes=;cat /sys/class/net/wlan0/carrier_changes
echo -n ipv4=;ip -4 addr show wlan0 | grep -c " inet " || true
echo -n route=;ip -4 route show table wlan0 | grep -c "^default" || true
echo -n wifiwake=;cat /sys/class/net/wlan0/device/power/wakeup
echo -n wake_events=;cat /sys/class/net/wlan0/device/power/wakeup_count
echo -n wow_enabled=;iw phy phy0 wowlan show | grep -ci "enabled" || true
echo -n debuggable_wifi=;settings get global adb_wifi_enabled
echo -n manual_usb=;settings get global adb_enabled
echo -n deauth_count=;dmesg | grep -c "wlan0: deauthenticating" || true
echo -n assoc_count=;dmesg | grep -c "wlan0: associated" || true
echo -n fw_boots=;dmesg | grep -c "mhi0: Requested to power ON" || true
echo -n wow_fail=;dmesg | grep -iE "ath11k.*(failed|timeout|RDDM|crash)" | wc -l
echo -n temp=;cat /sys/class/power_supply/mm8013/temp
echo -n capacity=;cat /sys/class/power_supply/mm8013/capacity
echo -n counter=;cat /sys/class/power_supply/mm8013/charge_counter 2>/dev/null || echo unavailable
'''
 data=root(t,script)
 check(all(re.fullmatch(r'[a-z0-9_]+=[A-Za-z0-9 ._-]*',r) for r in data.splitlines()),'non-count metadata')
 log(' '.join(data.splitlines()))
 return dict(r.split('=',1) for r in data.splitlines())
statepath=Q/'.wifi08-session'
def wow_status(t):return root(t,'iw phy phy0 wowlan show')
def toggle(t,mode):
 st=snap(t);status=wow_status(t);raw=identity(t)
 check(st['link']=='up' and st['debuggable_wifi']=='1' and st['manual_usb']=='1' and st['usb']=='configured','wired rescue')
 check(root(t,'cat /sys/class/typec/port0/power_role /sys/class/typec/port0/data_role /sys/class/drm/card*-DP-*/status').splitlines()==['[sink]','host [device]','disconnected'],'unknown port')
 if mode=='restore':
  check(statepath.exists(),'no owned state')
  doc=json.loads(statepath.read_text())
  check(doc['own']==hashlib.sha256((raw[2]+status).encode()).hexdigest(),'external change')
  root(t,'iw phy phy0 wowlan disable')
  check(wow_status(t)=='WoWLAN is disabled.','not restored')
  statepath.unlink()
  log('restored previous disabled WoWLAN')
  snap(t);return
 check(not statepath.exists() and status=='WoWLAN is disabled.' and st['wifiwake']=='disabled','nonempty baseline')
 if mode=='station':
  body=r'''station=$(cat /sys/class/net/wlan0/address)
test "$(echo "$station" | wc -c)" -eq 18
iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns "0+$station"'''
 elif mode=='tls':
  port=int(re.search(r'tls_port=(\d+)',sh(t,'dumpsys adb | grep tls_port'))[1])
  check(1024<=port<=65535 and port!=5555,'no TLS port')
  octets=['-']*24;octets[0]='45';octets[9]='06';octets[22]=f'{port>>8:02x}';octets[23]=f'{port&255:02x}'
  body='iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+'+':'.join(octets)
 else:raise ValueError('mode')
 root(t,body)
 cur=wow_status(t)
 check(cur!=status,'WoWLAN unchanged')
 with statepath.open('x') as f:json.dump({'own':hashlib.sha256((raw[2]+cur).encode()).hexdigest(),'kind':mode},f)
 log('temporary mode',mode,'disconnect',('disconnect' in cur.lower()),'pattern',('pattern' in cur.lower()))
 result=snap(t)
 check(result['wifiwake']=='enabled' and result['wow_enabled']=='1','trial not accepted')
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='snapshot':snap(wifi())
 else:
  u,w=pair();wifiid(w)
  if mode=='info':snap(u)
  elif mode in ['restore','station','tls']:toggle(u,mode)
  else:raise ValueError('mode')
