from elf import elf
from pad import *
from pathlib import Path
import sys
w=Path(__file__).parent
d=Pair()
d.verify()
t=d.u
files={'sf':('/system/bin/surfaceflinger','surfaceflinger'),'hwc':('/vendor/bin/hw/android.hardware.composer.hwc3-service.drm','android.hardware.composer.hwc3-service.drm')}
dest=w/'system-ref'
def group(pid):
    s=root(t,f"grep -oE '/(system|apex|vendor|system_ext)/[^ ]*/lib64/[^ ]+\\.so$|/(system|system_ext|vendor)/lib64/[^ ]+\\.so$' /proc/{pid}/maps |sort -u")
    return [line for line in s.splitlines()if re.fullmatch(r'/[a-zA-Z0-9/+.@_-]+\.so',line)]
for tag,(exe,bin) in files.items():
    pid=sh(t,'pidof '+exe+' || pidof '+bin+' || :');check(pid.isdigit(),tag+' process')
    check(sh(t,'sha256sum '+exe).split()[0]==hashfile(dest/bin),'ELF changed')
    needed=elf(dest/bin)['deps']
    libs=group(pid)
    paths={k:[s for s in libs if Path(s).name==k]for k in needed}
    default='/system/lib64/' if tag=='sf' else '/vendor/lib64/'
    for k,ps in paths.items():
        if len(ps)>1 and default+k in ps:paths[k]=[default+k]
    print(tag,len(needed),'missing',[(k,len(p))for k,p in paths.items()if len(p)!=1],flush=True)
    folder=dest/(tag+'-libs');folder.mkdir(exist_ok=True)
    for k,ps in paths.items():
        check(len(ps)==1,'ambiguous '+k)
        p=folder/k
        if not p.exists():adb('-t',t,'pull',ps[0],p,timeout=60)
        check(hashfile(p)==sh(t,'sha256sum '+ps[0]).split()[0],'dependency mismatch')
    check(sh(t,'pidof '+exe+' || pidof '+bin)==pid,'restarted')
    print('verified',tag,len(list(folder.glob('*.so'))),flush=True)
d.verify()
