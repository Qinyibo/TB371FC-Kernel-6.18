"""Short read-only field snapshot on the same verified secure transport, including no-partner states."""
import datetime,json,re,sys,time,os,subprocess as sp
from pathlib import Path
from live10 import sh,check,dual,identity
from fbguard import trusted
v=Path(__file__).resolve().parent
def setup():
 u,w=dual(); sig=identity(w)
 tag=json.loads((v/'.local-10A.json').read_text())
 check(trusted(sig[1],tag),'identity')
 from hashlib import sha256
 ctx={'t':w,'token':sha256(('|'.join(sig[:3]+sig[-1:])).encode()).hexdigest()}
 (v/'.field.json').write_text(json.dumps(ctx))
 print('verified wireless',w)
def snap():
 from hashlib import sha256
 ctx=json.loads((v/'.field.json').read_text()); w=ctx['t']
 sig=identity(w)
 check(len(sig)==5 and sha256(('|'.join(sig[:3]+sig[-1:])).encode()).hexdigest()==ctx['token'],'target offline or changed')
 cmd='''cat /proc/uptime
for f in /sys/class/typec/port0/{power_role,data_role,power_operation_mode,orientation} /sys/class/typec/port0-partner/supports_usb_power_delivery /sys/class/udc/*/{state,current_speed} /sys/class/power_supply/tcpm*/{online,voltage_now,current_max} /sys/class/power_supply/pm8150b-usb-observed/online /sys/class/power_supply/mm8013/{capacity,temp,voltage_now,current_now,status} /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online; do
if [ -r "$f" ]; then echo -n "${f##*/}="; cat "$f"; else echo "-"; fi
done
cd /sys/kernel/debug/regmap/0-02 || exit 2
test "$(cat range)" = "0-ffff" || exit 3
for off in 0x1106 0x1108 0x1307 0x1308 0x1342 0x1344 0x1366 0x1370 0x1380 0x1506 0x150b; do dd if=registers bs=9 count=1 skip=$((off)) 2>/dev/null; done
cd /sys/bus/iio/devices/iio:device0 || exit 4
for i in 1 2 3; do cat in_voltage_usb_in_v_16_input in_voltage_usb_in_i_input; done
dumpsys battery | grep -E "Charge counter|USB powered"
cat /proc/uptime'''.replace('\\${','${')
 data=sh(w,"su 0 sh -c '"+cmd+"'")
 print(datetime.datetime.now().isoformat(),data,flush=True)
if __name__=='__main__':
 if sys.argv[1:]==['setup']:setup()
 snap()
