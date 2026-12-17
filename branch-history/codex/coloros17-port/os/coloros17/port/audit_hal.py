"""Inspect direct SONAME requirements. Does not simulate Android linker namespaces."""
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

from build import ROOT, H, cat, erofs, check, sha

TOOLS = H/'ndk-r27d/android-ndk-r27d/toolchains/llvm/prebuilt/darwin-x86_64/bin'
SERVICES = [
    'android.hardware.audio.service','android.hardware.bluetooth-service.btlinux',
    'android.hardware.bluetooth@1.0-service-qti','android.hardware.camera.provider@2.4-service_64',
    'android.hardware.composer.hwc3-service.drm','android.hardware.gatekeeper@1.0-service-qti',
    'android.hardware.graphics.allocator-service.minigbm','android.hardware.security.keymint-service',
    'android.hardware.sensors@2.0-service.multihal'
]
C2 = 'tb371fc-c2-v4l2/'

PRIVATE = {
    'android.hardware.composer.hwc3-service.drm':'hwc3-drm.rc',
    'android.hardware.graphics.allocator-service.minigbm':'allocator.minigbm.rc',
    'android.hardware.security.keymint-service':'android.hardware.security.keymint-service.rc',
}

def entries(img,path):
    listing = erofs('dump','--ls','--path=/'+path,img).decode()
    return set(re.findall(r'^\s*\d+\s+[17]\s+(\S+\.so)$',listing,re.M))

def audit(images,work):
    vendor,system = images['vendor'],images['system']
    apex = cat(system,'system/apex/com.android.vndk.v30.apex')
    check(sha(apex).hexdigest()=='f3c03c5cdfb8a1c1d92768dfc87d3526fa229fc4904a984da79ead97b3b7f6bd','VNDK')
    (work/'vndk.apex').write_bytes(apex)
    with zipfile.ZipFile(work/'vndk.apex') as z:
        z.extract('apex_payload.img',work)
    dirs = {}
    for lib in ['lib','lib64']:
        listing = subprocess.check_output([H/'e2fs-build/debugfs/debugfs','-R','ls -p /'+lib,work/'apex_payload.img'],text=True)
        vndk = {l.split('/')[5] for l in listing.splitlines() if l.startswith('/') and '.so/' in l}
        check(len(vndk)>200,'VNDK list')
        dirs[lib] = {'vendor':entries(vendor,lib),'vndk30':vndk,
                     'system':entries(system,'system/'+lib),'system_ext':entries(images['system_ext'],lib)}
    services = ['bin/hw/'+name for name in SERVICES]+[C2+'bin/hw/android.hardware.media.c2-service-v4l2',
                                                     C2+'lib64/libv4l2_codec2_components.so']
    results = {}
    for name in services:
        elf = cat(vendor,name)
        check(elf.startswith(b'\x7fELF'),name)
        lib = {1:'lib',2:'lib64'}[elf[4]]
        search = dict(dirs[lib])
        rc_name = PRIVATE.get(Path(name).name)
        if rc_name:
            rc = cat(vendor,'etc/init/'+rc_name).decode()
            check('/vendor/'+name in rc,rc_name)
            private = re.findall(r'^\s*setenv LD_LIBRARY_PATH /vendor/(lib64/tb371fc-[\w-]+)$',rc,re.M)
            check(len(private)==1,rc_name)
            search[private[0]] = entries(vendor,private[0])
        if name.startswith(C2):
            rc = cat(vendor,'etc/init/init.tb371fc.video.rc').decode()
            check('/vendor/tb371fc-c2-v4l2 /apex/com.android.hardware.media.c2.v4l2 bind' in rc
                  and 'LD_LIBRARY_PATH /apex/com.android.hardware.media.c2.v4l2/lib64:' in rc,'Codec2 bind')
            search['c2-private'] = entries(vendor,C2+lib)
        (work/'target').write_bytes(elf)
        dyn = subprocess.check_output([TOOLS/'llvm-readelf','-d',work/'target'],text=True)
        needed = re.findall(r'Shared library: \[(.*?)\]',dyn)
        check(needed,name)
        hits = {n:[d for d,files in search.items() if n in files] for n in needed}
        results[name] = dict(abi=lib,sha256=sha(elf).hexdigest(),needed=hits,
                             absent=[k for k,v in hits.items() if not v])
    return results

if __name__=='__main__':
    out = ROOT/'out/c17-m3'
    imgs = {k:Path(v) for k,v in json.loads((out/'stage.json').read_text())['images'].items()}
    with tempfile.TemporaryDirectory() as tmp:
        result = audit(imgs,Path(tmp))
    (out/'hal.json').write_text(json.dumps(result,indent=2)+'\n')
    for name,row in result.items():
        print(name,row['abi'],row['absent'])
