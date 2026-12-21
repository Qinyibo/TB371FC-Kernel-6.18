"""TB371FC read-only USB and PM8150B comparison. Do not record identities."""
import datetime,subprocess as sp,re,sys,statistics
from pathlib import Path
adb='E:/android-sdk/platform-tools/adb.exe'
def check(ok,text):
 if not ok:raise RuntimeError(text)
def run(*args):
 p=sp.run([adb,*args],capture_output=True,timeout=12)
 check(p.returncode==0,'adb rc '+str(p.returncode))
 return p.stdout.decode().strip().replace('\r','')
def sh(t,s):return run('-t',t,'shell',s)
def identity(t):
 return sh(t,'getprop ro.product.device; getprop ro.serialno; cat /proc/sys/kernel/random/boot_id; pidof adbd; getprop ro.boot.slot_suffix').splitlines()
def dual():
 lst=re.findall(r'^(\S+)\s+device\s+.*?transport_id:(\d+)',run('devices','-l'),re.M)
 usb=[(s,t) for s,t in lst if ':' not in s and '.' not in s and sh(t,'getprop ro.product.device').lower()=='tb371fc']
 check(len(usb)==1,'expected one TB371FC USB')
 s,t=usb[0]; sig=identity(t)
 check(len(sig)==5 and sig[1]==s and len(sig[2])==36 and sig[-1]=='_a' and sig[3].isdigit(),'identity')
 m=re.search(r'tls_port=(\d+)',sh(t,'dumpsys adb | grep tls_port'))
 addr=re.search(r'inet (\d+\.\d+\.\d+\.\d+)/',sh(t,'ip -4 addr show wlan0'))
 check(addr and m and m[1]!='5555','no TLS port')
 ids=[peer for ip,peer in lst if ip==addr[1]+':'+m[1] and identity(peer)==sig]
 check(len(ids)==1,'TLS not verified')
 return t,ids[0]
def sample(t):
 cmd='''set -e
cd /sys/kernel/debug/regmap/0-02
test "$(cat range)" = "0-ffff"
test "$(cat name)" = "pmic-spmi"
cat /sys/bus/spmi/devices/0-02/of_node/compatible | grep -aq pm8150b
cat /proc/uptime
cat /sys/class/typec/port0/{data_role,power_role,power_operation_mode,orientation}
cat /sys/class/typec/port0-partner/supports_usb_power_delivery
cat /sys/class/udc/*/{state,current_speed}
cat /sys/class/power_supply/{tcpm*/online,tcpm*/voltage_now,tcpm*/current_max,pm8150b-usb-observed/online}
cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now,temp,status}
cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online
for off in 0x1106 0x1108 0x1307 0x1308 0x1342 0x1344 0x1366 0x1370 0x1380 0x1506 0x150b; do
 dd if=registers bs=9 count=1 skip=$((off)) 2>/dev/null
done
cd /sys/bus/iio/devices/iio:device0
test "$(cat in_voltage_usb_in_v_16_label)" = usb_in_v_16
test "$(cat in_voltage_usb_in_i_label)" = usb_in_i
for i in 1 2 3 4 5; do cat in_voltage_usb_in_v_16_input in_voltage_usb_in_i_input; done
cat /proc/uptime'''
 vals=sh(t,"su 0 sh -c '"+cmd+"'").splitlines()
 keys='uptime role power rp orientation pd udc speed tcpm voltage current usb capacity batt_uv batt_ua temp status enable pump'.split()
 check(len(vals)==len(keys)+11+10+1,'unexpected fields '+str(len(vals)))
 meta=dict(zip(keys,vals))
 print(datetime.datetime.now(datetime.timezone.utc).isoformat())
 print(meta)
 regs=vals[len(keys):len(keys)+11]
 check([x.split(':')[0] for x in regs]==['1106','1108','1307','1308','1342','1344','1366','1370','1380','1506','150b'],'offset mismatch')
 print(' '.join(regs))
 rd={k:int(val,16) for k,val in [line.split(':') for line in regs]}
 print('ICL cfg/max/AICL mA',*[rd[r]*50 for r in ('1370','1106','1108')])
 adc=list(map(int,vals[-11:-1]))
 print('VBUS_uV, USB_IN_I_uV',list(zip(adc[::2],adc[1::2])))
 if meta['power']=='[sink]' and '[device]' in meta['role'] and meta['usb']=='1' and meta['pump']=='0' and meta['enable']=='N':
  print('Buck-only ADC estimate uA median',5*statistics.median(adc[1::2]))
 print('end',vals[-1])
if __name__=='__main__':
 u,w=dual()
 print('PASS same device, boot and adbd')
 sample(u)
 check(identity(u)==identity(w),'lost transport')
