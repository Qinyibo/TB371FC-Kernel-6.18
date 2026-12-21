from pathlib import Path
import hashlib,fcntl
p=Path('/var/tmp/role47-01a293b9')
with (p/'.build-lock').open('rb') as a,(p/'graph.lock').open('rb') as b:
    for f in (a,b):fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    mk=p/'ubuntu/work/device/lenovo/tb371fc/device.mk'
    data=mk.read_bytes()
    assert data.count(b'ro.hardware.vulkan.freedreno:64 ')==1
    fixed=data.replace(b'ro.hardware.vulkan.freedreno:64 ',b'ro.hardware.vulkan=freedreno ')
    assert hashlib.sha256(fixed).hexdigest()=='5f8b4a2f6cf17ae4b493f1db678e7c91d3c131262ceeef71694007149a908601'
    mk.write_bytes(fixed)
    assert mk.read_bytes()==fixed
    print('RESTORED',hashlib.sha256(mk.read_bytes()).hexdigest())
