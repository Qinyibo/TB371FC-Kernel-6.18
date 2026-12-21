"""Bounded passive host-side transport observation. Never sends packets or writes to the device."""
from install8 import owner,rows,fastboot,trusted,PROOF,utc
import sys,time
def status():
    f=fastboot()
    a=[state for s,state,t in rows() if ':'not in s and trusted(s)]
    if any(trusted(s)for s in f): return 'bootloader-online'
    if a:return 'USB '+','.join(a)
    wifi=sum(1 for s,st,t in rows() if ':'in s and st=='device')
    if wifi:return 'wireless-available-verify-first'
    return 'not-enumerated'
if __name__=='__main__':
    owner();start=time.monotonic();end=start+int(sys.argv[1]);prev=None
    while time.monotonic()<end:
        v=status()
        if v!=prev:print(utc(),v,flush=True);prev=v
        if v in ['bootloader-online','USB recovery','USB device','wireless-available-verify-first']:break
        time.sleep(4 if time.monotonic()-start<150 else 12)
    print(utc(),'HOST_CHECK_END',status())
