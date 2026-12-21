"""Host-only TB371FC inspection. No raw log or device identifiers persisted."""
from pathlib import Path
import subprocess as sp, re, hashlib, json, datetime, sys, time, shlex
E=Path("<PROJECT_ROOT>")
R=E/"live-1221-fc-r5"
OLD=E/"live-01a293b9-r4"
ADB=Path("C:/Program Files (x86)/pcsuite/adb_41/adb.exe")
def utc():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def write(path, obj):
    path=Path(path)
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('x',encoding='utf8',newline='\n') as f: json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
def check(ok,reason):
    if not ok: raise RuntimeError(reason)
def hashfile(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def adb(*args, timeout=30):
    p=sp.run([ADB,*map(str,args)],capture_output=True,timeout=timeout)
    if p.returncode: raise RuntimeError('adb nonzero '+str(p.returncode)+': '+p.stderr.decode('utf8','replace')[:120])
    return p.stdout.decode('utf8','replace').replace('\r','').strip()
def devices():
    rows=[]
    for line in adb('devices','-l').splitlines()[1:]:
        f=line.split()
        if len(f)>2 and f[1]=='device' and 'device:tb371fc' in f and 'model:TB371FC' in f:
            t=[int(x.split(':')[-1]) for x in f if x.startswith('transport_id:')]
            if len(t)==1:rows.append((t[0],f[0]))
    return rows
def sh(t,s,timeout=30):
    return adb('-t',t,'shell',s,timeout=timeout)
def root(t,s,timeout=30):
    return sh(t,'su 0 sh -c '+shlex.quote('set -e; set -o pipefail; '+s),timeout)
def identity(t):
    return sh(t,"getprop ro.product.device; getprop ro.serialno; cat /proc/sys/kernel/random/boot_id; pidof adbd; getprop sys.boot_completed; getprop ro.boot.slot_suffix").splitlines()
class Pair:
    def __init__(self):
        rows=devices()
        usb=[(t,s) for t,s in rows if ':' not in s and '_adb-tls' not in s]
        check(len(usb)==1,'USB target missing or ambiguous')
        self.u,serial=usb[0]
        ident=identity(self.u)
        check(len(ident)==6 and ident[0]=='tb371fc' and ident[1]==serial and ident[4:]==['1','_a'],'USB identity/slot')
        self.tag=ident
        check(sh(self.u,'settings get global adb_wifi_enabled')=='1','wireless disabled; do not enable')
        port=int(sh(self.u,'dumpsys adb | sed -n "s/^ *tls_port=//p"'))
        check(1024<port<65536 and port!=5555,'no paired TLS port')
        ip=sh(self.u,"ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1")
        check(re.fullmatch(r'(\d{1,3}\.){3}\d{1,3}',ip),'wifi not available')
        addr=f'{ip}:{port}'
        def matches():
            return [t for t,s in devices() if s==addr or ('_adb-tls-connect.' in s and serial in s)]
        if not matches():
            adb('connect',addr,timeout=12)
        tls=matches()
        check(tls and all(identity(t)==ident for t in tls),'paired transports mismatch')
        self.w=tls[0]
        self.key=hashlib.sha256(ident[2].encode()).hexdigest()[:12]
    def verify(self):
        check(identity(self.u)==self.tag==identity(self.w),'transports changed')
    def gate(self):
        t=self.u
        g=sh(t,"dumpsys window policy | grep -A18 KeyguardServiceDelegate")
        m=sh(t,"dumpsys audio | grep -A8 '^- STREAM_MUSIC:'")
        r=sh(t,'dumpsys display | grep -E "mCurrentOrientation=|DisplayDeviceInfo" | cut -c1-30')
        return dict(time=utc(),bootTag=self.key,dual=True,adbd=int(self.tag[3]),interactive='interactiveState=INTERACTIVE_STATE_AWAKE' in g,screenOn='screenState=SCREEN_STATE_ON' in g,unlocked='showing=false' in g and 'inputRestricted=false' in g,muted=('Muted: true' in m or 'streamVolume:0\n' in m),displayCount=r.count('DisplayDeviceInfo'),orientation=re.findall('mCurrentOrientation=(\\d)',r),playing=int(sh(t,'dumpsys media_session | grep -c "PlaybackState {state=PLAYING" || :') or 0))
parts=[
('by-name/boot_a',OLD/'role03b/ROLE03B-a9b5dd84.img',31666176,'a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7'),
('mapper/vendor_a',E/'native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img',110546944,'af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515'),
('mapper/system_a',Path('E:/TB371FC-Recovered-20261217/system_a.img'),1330266112,'c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf')]
def baseline(dest=None):
    d=Pair();t=d.u
    b={'gate':d.gate(),'partitions':{}}
    b['slot']=root(t,'bootctl get-current-slot; bootctl get-active-boot-slot; bootctl is-slot-marked-successful 0; bootctl is-slot-bootable 0; blockdev --getsize64 /dev/block/by-name/boot_a').splitlines()
    check(b['slot']==['0','0','1','1','100663296'],'slot state or size')
    b['build']=sh(t,'getprop ro.build.id; getprop ro.build.version.release; uname -r; getprop ro.boot.verifiedbootstate').splitlines()
    b['config']=root(t,'zcat /proc/config.gz | sha256sum').split()[0]
    b['tcpm']=re.sub(r'\s','',root(t,'od -An -tx1 -j16 /sys/module/tcpm/notes/.note.gnu.build-id'))
    manifest=json.loads((OLD/'role03b/manifest.json').read_text(encoding='utf-8-sig'))
    check(b['config']==manifest['config'] and b['tcpm']==manifest['new_id'],'config/TCPM Build ID')
    b['battery']=sh(t,'dumpsys battery | grep -E "^  (level|temperature|voltage|USB powered|Dock powered):"').splitlines()
    b['luna']=sh(t,'dumpsys package com.luna.music | grep -E "versionName|versionCode|targetSdk"; cmd package resolve-activity --brief -c android.intent.category.LAUNCHER -a android.intent.action.MAIN com.luna.music | tail -1').splitlines()
    b['display']=sh(t,'wm size; wm density; settings get system user_rotation; settings get system accelerometer_rotation').splitlines()
    services=sh(t,'service list')
    expected=['android.hardware.'+f+'/default' for f in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']]+['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    b['serviceCount']=len(expected);b['missing']=[f for f in expected if f not in services]
    for path,file,n,h in parts:
        check(file.stat().st_size==n and n%4096==0,'size '+path)
        local=hashfile(file)
        check(local==h,'recovery hash '+path)
        live=root(t,f'dd if=/dev/block/{path} bs=4096 count={n//4096} 2>/dev/null | sha256sum',80).split()[0]
        b['partitions'][path]=dict(bytes=n,local=local,live=live)
        check(live==h,'partition hash '+path)
        print(path,n,live,flush=True)
    d.verify()
    b['end']=utc()
    write(dest if dest is not None else R/'baseline.json',b)
    print(json.dumps({k:v for k,v in b.items() if k!='partitions'},ensure_ascii=False))
if __name__=='__main__':
    if sys.argv[1:] == ['baseline']:baseline()
    else:
        d=Pair();print(d.gate());d.verify()
