"""One attended WoWLAN comparison on the previously paired device. No unlock, scans or daemons."""
from wifi08 import *
def guard(t):
 return root(t,'''test ! -e /sys/class/typec/port0-partner
test "$(cat /sys/class/typec/port0/power_role)" = "[sink]"
test "$(cat /sys/class/typec/port0/data_role)" = "host [device]"
test "$(cat /sys/class/typec/port0/orientation)" = unknown
test "$(cat /sys/class/power_supply/pm8150b-usb-observed/online)" = 0
test "$(cat /sys/class/drm/card*-DP-*/status)" = disconnected
test "$(cat /sys/class/udc/a600000.usb/state)" = "not attached"
test "$(settings get global adb_wifi_enabled)" = 1
test "$(cat /sys/class/power_supply/mm8013/capacity)" -gt 17
echo unplugged''')=='unplugged'
def owned(t):
 cur=wow_status(t);sig=wifiid(t)
 meta=json.loads(statepath.read_text())
 check(meta['own']==hashlib.sha256((sig[2]+cur).encode()).hexdigest(),'other policy appeared')
 return sig,meta['kind']
def setmode(t,mode):
 sig,prev=owned(t);check(prev!=mode,'same rule')
 if mode=='station':
  cmd='''a=$(cat /sys/class/net/wlan0/address)
test "$(echo "$a" | wc -c)" -eq 18
iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns "0+$a"'''
 elif mode=='ip':
  cmd='''a=$(cat /sys/class/net/wlan0/address)
test "$(echo "$a" | wc -c)" -eq 18
v4=$(ip -o -4 addr show wlan0 | tr -s " " | cut -d" " -f4 | cut -d/ -f1)
test "$(echo "$v4" | tr "." " " | wc -w)" -eq 4
target=$(printf "%02x:%02x:%02x:%02x" $(echo "$v4" | tr "." " "))
iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns "0+$a" "38+$target"'''
 elif mode=='idle':
  cmd='iw phy phy0 wowlan enable disconnect gtk-rekey-failure'
 elif mode=='restore':
  cmd='iw phy phy0 wowlan disable'
 else:raise ValueError('not a trial mode')
 root(t,cmd);cur=wow_status(t)
 if mode=='restore':
  check(cur=='WoWLAN is disabled.','not restored')
  statepath.unlink()
 else:
  check('enabled' in cur and (mode=='idle' or 'pattern' in cur.lower()),'no pattern or no mode')
  new=statepath.with_suffix('.new')
  new.write_text(json.dumps({'own':hashlib.sha256((sig[2]+cur).encode()).hexdigest(),'kind':mode}))
  new.replace(statepath)
 log('mode',mode,'previous',prev)
def screen(t,op):
 check(op in ['sleep','wake'],'power key')
 check(guard(t),'wired session not allowed')
 old=sh(t,'settings get system lockscreen_sounds_enabled')
 check(old in ('1','0'),'unexpected sound state')
 # Suppress only the automatic lock click during the transition and immediately restore.
 script='''set -eu
test ! -e /sys/class/typec/port0-partner
test "$(cat /sys/class/power_supply/pm8150b-usb-observed/online)" = 0
test "$(cat /sys/class/drm/card*-DP-*/status)" = disconnected
v=$(settings get system lockscreen_sounds_enabled)
restore_sound() {
 trap - EXIT TERM HUP INT
 if test "$v" = 1; then settings put system lockscreen_sounds_enabled 1; fi
}
if test "$v" = 1; then
 trap restore_sound EXIT TERM HUP INT
 settings put system lockscreen_sounds_enabled 0
fi
input keyevent KEYCODE_XXX
i=0
while test "$i" -lt 24; do
 if dumpsys power | grep -q "^  mWakefulness=EXPECTED"; then break;fi
 i=$((i+1));sleep 0.04
done
test "$i" -lt 24
'''.replace('KEYCODE_XXX','KEYCODE_SLEEP' if op=='sleep' else 'KEYCODE_WAKEUP').replace('EXPECTED','Asleep' if op=='sleep' else 'Awake')
 sh(t,script)
 check(sh(t,'settings get system lockscreen_sounds_enabled')==old,'sound state')
 log('authorized',op,'click preference unchanged')
if __name__=='__main__':
 t=wifi();check(guard(t),'not unplugged')
 cur=snap(t)
 op=sys.argv[1]
 if op in ['station','ip','idle','restore']:
  check(cur['wake']=='Awake','rule changes while awake')
  setmode(t,op);snap(t)
 elif op=='sleep':
  check(cur['wake']=='Awake','not awake')
  screen(t,op)
 elif op=='wake':
  check(cur['wake']=='Asleep','not asleep')
  screen(t,op)
 else:raise ValueError('unknown mode')
