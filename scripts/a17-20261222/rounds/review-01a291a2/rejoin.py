"""Single bounded transition. No stored identities, pairing, settings or input events."""
import subprocess as sp, time, re, ipaddress, sys
a='E:/android-sdk/platform-tools/adb.exe'
def adb(*args,timeout=6):
    return sp.run([a,*args],capture_output=True,timeout=timeout).stdout.decode(errors='replace').strip()
def sh(t,s):return adb('-t',t,'shell',s)
def transports():
    for row in adb('devices','-l').splitlines()[1:]:
        m=re.search(r'^(\S+)\s+(\S+).*transport_id:(\d+)',row)
        if m:yield m.groups()
def identify(t):
    return sh(t,'getprop ro.serialno; cat /proc/sys/kernel/random/boot_id; pidof adbd').splitlines()
def main():
    if len(sys.argv)!=1:raise SystemExit('No arguments accepted')
    end=time.monotonic()+90
    seen=False
    attempted=set()
    while time.monotonic()<end:
        devices=list(transports())
        for serial,state,t in devices:
            if state!='device' or ':' in serial or '.' in serial: continue
            if sh(t,'getprop ro.product.device').lower()!='tb371fc':continue
            if not seen:print("Wired Android",t,flush=True);seen=True
            sig=identify(t)
            if len(sig)!=3 or sig[0]!=serial or not sig[2].isdigit():continue
            if sh(t,'settings get global adb_wifi_enabled')=='0':
                raise SystemExit('Wireless debugging disabled; settings unchanged')
            found=re.search(r'tls_port=(\d+)',sh(t,'dumpsys adb | grep tls_port'))
            if not found:continue
            port=found[1]
            if not port.isdigit() or not 1024<=int(port)<=65535 or port=='5555':continue
            addr=re.search(r'inet (\d+\.\d+\.\d+\.\d+)/',sh(t,'ip -4 addr show wlan0'))
            if not addr or not ipaddress.ip_address(addr[1]).is_private: continue
            ep=addr[1]+':'+port
            for dest,st,w in devices:
                if st=='device' and dest==ep and identify(w)==sig:
                    print("Dual verified: serial, boot ID, adbd match. transports",t,w,flush=True)
                    return
            if ep in attempted:continue
            attempted.add(ep)
            msg=adb("connect",ep,timeout=12)
            print('TLS connect', 'connected' if 'connected to' in msg else 'unavailable',flush=True)
        time.sleep(0.9 if seen else 0.4)
    if seen:print('Wired Android observed, TLS attempted:',bool(attempted))
    raise SystemExit('No verified dual transport in bounded window')
if __name__=='__main__':main()
