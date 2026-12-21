"""One bounded unplug/replug comparison using the UDC class ABI. Host only."""
from pathlib import Path
import hashlib,json,sys,subprocess as sp,re
p=Path(__file__).resolve().parents[1]/'build-01a291a2-r2'
sys.path.insert(0,str(p))
from live10 import check,sh,run,identity,adb
ctx=json.loads((p/'.field.json').read_text())
w=ctx['t']
sig=identity(w)
check(len(sig)==5 and sig[0].lower()=='tb371fc' and sig[-1]=='_a' and hashlib.sha256(('|'.join(sig[:3]+sig[-1:])).encode()).hexdigest()==ctx['token'],'not paired target')
ip=re.search(r'inet (\d+\.\d+\.\d+\.\d+)/',sh(w,'ip -4 addr show wlan0'))
port=re.search(r'tls_port=(\d+)',sh(w,'dumpsys adb | grep tls_port'))
check(port and port[1]!='5555' and ip and any(len(f)>2 and f[0]==ip[1]+':'+port[1] and f[1]=='device' and f[-1]=='transport_id:'+w for f in map(str.split,run('devices','-l').splitlines())),'wireless TLS mismatch')
check(sys.argv[1:] in ([],['--wall-once'],['--observe-once']),'mode')
cmd=r"""
set -eu
u=/sys/class/udc/a600000.usb
g=/config/usb_gadget/g1
d=/sys/kernel/debug/usb/a600000.usb
p=/sys/class/typec/port0
tc=$(echo /sys/class/power_supply/tcpm*)
cd /sys/kernel/debug/regmap/0-02
test "$(cat range)" = "0-ffff"
test "$(cat name)" = "pmic-spmi"
reg() { dd if=registers bs=9 skip=$(($1)) count=1 2>/dev/null; }
own() { test "$(cat $g/UDC)" = a600000.usb && test "$(cat $g/idProduct)" = 0x4ee7 && test "$(cat $u/function)" = g1; }
wall() {
  own && test "$(cat $p/power_role)" = "[sink]" && test "$(cat $p/data_role)" = "host [device]" &&
  test "$(cat $p/power_operation_mode)" = default && test "$(cat $p-partner/supports_usb_power_delivery)" = no &&
  test "$(cat $tc/online)" = 1 && test "$(cat $tc/voltage_now)" = 5000000 &&
  test "$(cat $u/state)" = "not attached" && test "$(cat $d/mode)" = device &&
  test "$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)" = N &&
  test "$(cat /sys/class/power_supply/smb1396-cp/online)" = 0
}
readctl() {
  ctl=$(grep -E "^DCTL |^DSTS " "$d/regdump")
  echo "$ctl"
  set -- $ctl
  runbit=$((($3 >> 31) & 1)); haltbit=$((($6 >> 22) & 1))
  echo RUN=$runbit HALT=$haltbit
}
snap() {
  echo "== $1 $(cat /proc/uptime) =="
  cat $u/state $p/orientation $tc/online $tc/voltage_now $d/link_state
  readctl
  for a in 0x1307 0x1308 0x1506 0x150b 0x150d 0x1370 0x1106 0x1108; do reg "$a"; done
  cat /sys/bus/iio/devices/iio:device0/in_voltage_usb_in_v_16_input /sys/bus/iio/devices/iio:device0/in_voltage_usb_in_i_input /sys/class/power_supply/mm8013/current_now
}
restore() {
  trap - EXIT HUP TERM INT
  echo RESTORE
  own || { echo "owner changed"; exit 31; }
  echo connect > "$u/soft_connect" || exit 32
  sleep 0.45
  snap restored
  test "$runbit:$haltbit" = 1:0 || exit 33
}
wall || exit 10
snap before
test "$runbit:$haltbit" = 1:0
test "$(reg 0x1308)" = "1308: 10"
if test MODE = dry; then echo PREFLIGHT_OK; exit 0; fi
if test MODE = off; then
  trap restore EXIT
  trap "exit 25" HUP TERM INT
  echo disconnect > "$u/soft_connect"
  sleep 0.4
  snap isolated
  test "$runbit:$haltbit" = 0:1 || exit 11
fi
echo WINDOW_READY
for phase in unplug replug; do
  i=0
  while :; do
    if test "$phase" = unplug; then
      if test ! -e "$p-partner" && test "$(cat $tc/online)" = 0; then break; fi
    else
      if test -e "$p-partner" && test "$(cat $tc/online)" = 1; then break; fi
    fi
    i=$((i+1)); test "$i" -lt 300 || exit 21
    sleep 0.25
  done
  snap "$phase"
done
sleep 1.4
snap after1
sleep 2.5
snap after2
wall || exit 22
if test MODE = off; then test "$runbit:$haltbit" = 0:1 || exit 23; fi
echo WINDOW_END
""".replace('MODE',{'--wall-once':'off','--observe-once':'on'}.get(next(iter(sys.argv[1:]),''),'dry'))
check("'" not in cmd,'quoting')
pr=sp.Popen([adb,'-t',w,'shell',"su 0 sh -c '"+cmd+"'"],stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
for ln in pr.stdout: print(ln.rstrip(),flush=True)
raise SystemExit(pr.wait(timeout=10))
