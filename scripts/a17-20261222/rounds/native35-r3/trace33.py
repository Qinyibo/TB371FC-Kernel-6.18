"""Short, scoped tracing on the target's already paired TLS link during a user replug."""
import subprocess as sp,sys,time,json,secrets,re
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from live10 import dual,check,run,identity,sh,adb
from fbguard import trusted
u,w=dual()
sig=identity(w)
check(trusted(sig[1],json.loads((P/'.local-10A.json').read_text())),'target')
cmd=r"""
set -eu
p=/sys/class/typec/port0
u=/sys/class/udc/a600000.usb
tc=$(echo /sys/class/power_supply/tcpm*)
test "$(cat $p/power_role)" = "[sink]"
test "$(cat $p/data_role)" = "host [device]"
test "$(cat $p/power_operation_mode)" = default
test "$(cat /sys/class/drm/card*-DP-*/status)" = disconnected
test "$(cat $u/state)" = configured
test "$(cat /config/usb_gadget/g1/idProduct)" = 0x4ee7
test "$(basename $(readlink /sys/bus/i2c/devices/9-0028/driver))" = ps5169
cd /sys/kernel/tracing/instances
mkdir TRACE_ID
clean() {
  trap - EXIT INT HUP TERM
  cd /sys/kernel/tracing/instances
  echo 0 > TRACE_ID/tracing_on
  echo 0 > TRACE_ID/events/enable
  rmdir TRACE_ID
  echo INSTANCE_CLEAN
}
trap clean EXIT
trap "exit 23" HUP TERM INT
cd TRACE_ID
echo 0 > tracing_on
echo 64 > buffer_size_kb
echo "event & 1" > events/dwc3/dwc3_event/filter
echo "offset == 0xc700 || offset == 0xc704 || offset == 0xc2c0" > events/dwc3/dwc3_writel/filter
echo "adapter_nr == 9 && addr == 40" > events/i2c/i2c_write/filter
for f in dwc3/dwc3_event dwc3/dwc3_writel i2c/i2c_write; do
  echo 1 > events/$f/enable
done
echo 1 > tracing_on
echo TRACE_READY
cat $p/orientation $u/current_speed
lost=no
i=0
while test "$i" -lt 290; do
  if test ! -e "$p-partner" && test "$(cat $tc/online)" = 0; then lost=yes; fi
  if test "$lost" = yes && test -e "$p-partner" && test "$(cat $u/state)" = configured; then break; fi
  i=$((i+1))
  sleep 0.3
done
echo 0 > tracing_on
echo lost=$lost n=$i
cat $p/orientation $u/current_speed
grep -E ": (dwc3_event|dwc3_writel|i2c_write): " trace | sed -E "s/^.*[[:space:]]([0-9]+\.[0-9]+): /\1 /;s/addr [^ ]+ offset/offset/" | tail -140
""".replace('TRACE_ID','tb33_'+secrets.token_hex(5))
check("'" not in cmd,'quoting')
child=sp.Popen([adb,'-t',w,'shell',"su 0 sh -c '"+cmd+"'"],stdout=sp.PIPE,stderr=sp.STDOUT,text=True)
for line in child.stdout:
 print(line.rstrip(),flush=True)
rc=child.wait(timeout=10)
check(identity(w)==sig,'changed')
raise SystemExit(rc)
