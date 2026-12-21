"""Deployment checks for TB371FC #23. This file by itself is read-only on the tablet."""
from pad import *
import base64,struct,zlib,secrets,zipfile,os
W=Path(__file__).resolve().parent
ROOT=E/'live-1221-01a2965a-r6'
PROOF=E/'live-1221-01a2965a-w08'
FB=Path('E:/android-sdk/platform-tools/fastboot.exe')
pin=json.loads((OLD/'role03b/.role03b-local').read_text(encoding='utf8'))
VPATH='/dev/block/mapper/vendor_a'
BPATH='/dev/block/by-name/boot_a'
SPATH='/dev/block/mapper/system_a'
VKL='/vendor/lib64/hw/vulkan.freedreno.so'
HWL='/vendor/bin/hw/android.hardware.composer.hwc3-service.drm'
CFG='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
SITE=ROOT/'install-01/close-v11/site.json'
OLDIM=json.loads(SITE.read_text(encoding='utf8'))
def prior(k):
    item=OLDIM['images'][k]
    return (E/item['file'],item['size'],item['sha256'])
def cand(folder,expected):
    path=PROOF/folder
    row=json.loads((path/'manifest.json').read_text())
    check(row['sha256']==expected,'candidate pin')
    return path/row['file'],row['bytes'],expected
B={'K2':prior('k2'),'W01':cand('w01','e10d20310f07256bd2d9ddf6fe594c9600bdbaebc801e1437349f1ef3361c5db')}
V={'V11':prior('v11'),'V12':cand('v12e','aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d')}
MEDIA=prior('s03')
WIFI='/vendor/etc/wifi/wpa_supplicant_overlay.conf'
WAKE='/sys/class/net/wlan0/device/of_node/wakeup-source'
def log(*s):
    line=' '.join(map(str,(utc(),*s)))
    print(line,flush=True)
    with (PROOF/'device.log').open('a',encoding='utf8',newline='\n')as f:f.write(line+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def js(path):return json.loads(path.read_text(encoding='utf-8-sig'))
from wifi8 import own as owner
def trusted(s):
    return secrets.compare_digest(sha(bytes.fromhex(pin['salt'])+s.encode()),pin['unit'])
def local(item):
    f,n,h=item
    check(not f.is_symlink() and f.stat().st_size==n and n%4096==0 and hashfile(f)==h,'local hash '+f.name)
def verify_gates():
    note=(PROOF/'vintf-init.log').read_text()
    check(all(s in note.splitlines()for s in ['INIT_OK','COMPATIBLE','VINTF_OK']),'VINTF / init')
    b=js(PROOF/'w01/manifest.json')
    check(b['crcCount']==6904 and b['base']==B['K2'][2] and b['sha256']==B['W01'][2] and b['emptyRoundTrip']and b['repeat']and b['config']==CFG and b['kernelID']=='80a692594609c249de315b7534a968bc15a1ee26'and b['bootModules']==106 and b['vendorModules']==15,'ACK')
    check(hashfile(PROOF/'w01/modules.json')==b['modules']and hashfile(PROOF/'w01/candidate.ko')==b['ath11k']['sha256'],'module')
    v=js(PROOF/'v12e/manifest.json')
    check(v['base']==V['V11'][2]and v['sha256']==V['V12'][2] and v['entries']==700 and v['repeat'] and v['roundTrip'],'vendor')
    report=(PROOF/'v12e/build.log').read_text()
    check('PRODUCT_PATCH_DONE'in report and report.count('pinned 4 KiB exceptions 26')==2 and report.count('unlabeled 0, matching modules 15')==2 and report.count('PASS exact VINTF, init, ELF and modules')==2,'vendor checks')
    text=(E/'BASELINE.md').read_text(encoding='utf-8-sig')
    check(all(h in text for f,n,h in [B['K2'],V['V11'],MEDIA]),'baseline')
    check(B['K2'][2]=='df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594' and V['V11'][2]=='7d86cd25c4ce3360706fab47b38637c5f6e5c6b32187c32ad87096a5fa529a0a' and MEDIA[2]=='289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9','base')
def archive():
    verify_gates()
    for item in [*B.values(),*V.values(),MEDIA]:local(item)
    log('baseline, candidates, controls, fallbacks, VINTF/ELF/modules verified')
def gpt(t,android):
    read=root if android else sh
    dev='/dev/block/sde'
    sizes=read(t,'readlink -f '+BPATH+'; blockdev --getss '+dev+'; blockdev --getsize64 '+dev).splitlines()
    check(sizes[:2]==['/dev/block/sde11','4096'] and int(sizes[2])%4096==0,'boot device')
    blocks=int(sizes[2])//4096
    def take(i,k):
        check(0<=i<=blocks-k and 0<k<=32,'GPT bounds')
        b=base64.b64decode(read(t,f'dd if={dev} bs=4096 skip={i} count={k} 2>/dev/null | base64'))
        check(len(b)==k*4096,'GPT length')
        return b
    def table(i):
        buf=take(i,1)
        size,crc=struct.unpack_from('<II',buf,12)
        check(buf[:8]==b'EFI PART' and 92<=size<=4096 and zlib.crc32(buf[:16]+bytes(4)+buf[20:size])==crc,'GPT header')
        here,other=struct.unpack_from('<QQ',buf,24)
        check(here==i and other==blocks-i,'GPT pointers')
        pos,num,width,crc=struct.unpack_from('<QIII',buf,72)
        check(0<num<=1024 and width==128,'GPT geometry')
        b=take(pos,(num*width+4095)//4096)[:num*width]
        check(zlib.crc32(b)==crc,'GPT entry checksum')
        return b
    a=table(1);check(a==table(blocks-1),'GPT pair disagreement')
    labels={a[i+56:i+128].decode('utf-16-le').strip('\0'):i for i in range(0,len(a),128)}
    idx=labels.get('boot_a');check(idx==128*10,'boot_a index')
    lo,hi=struct.unpack_from('<QQ',a,idx+32)
    check((hi+1-lo)*4096==100663296,'GPT boot capacity')
    flags=a[idx+54];retry=(flags>>3)&7
    check(flags&64 and flags&4 and not flags&128 and retry>=4,'A unsuccessful or retry <4')
    log('paired GPT aligned, A active and successful, retries',retry)
    return retry
def power(t):
    flags=root(t,'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode}; cat /sys/class/typec/port0-partner/{supports_usb_power_delivery,accessory_mode};cat /sys/class/drm/card*-DP-*/status;cat /sys/class/udc/*/state;cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online /sys/class/power_supply/pm8150b-usb-observed/online;cat /sys/class/power_supply/tcpm*/voltage_now').splitlines()
    check(flags==['[sink]','host [device]','default','no','none','disconnected','configured','N','0','1','5000000'],'direct USB or pump changed')
    bat=root(t,'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp,status,health}').splitlines()
    pct,mv,tmp=map(int,bat[:3])
    check(10<=pct<=100 and 3650000<=mv<=4490000 and 100<=tmp<=400 and bat[3] in ('Charging','Full','Discharging') and bat[4]=='Good','battery')
    log('direct USB, no dock, 5V, pump off; battery',bat)
    return bat
def kernel_id(t):
    b=base64.b64decode(root(t,'base64 /sys/kernel/notes'))
    i=0
    while i+12<=len(b):
        n,m,k=struct.unpack_from('<III',b,i);i+=12
        name=b[i:i+n].strip(b'\0');i+=(n+3)&~3
        payload=b[i:i+m];i+=(m+3)&~3
        if name==b'GNU'and k==3:return payload.hex()
    raise RuntimeError('missing live kernel ID')
def verify_parts(t,boot,vendor,android=True):
    for name,item in [(BPATH,B[boot]),(VPATH,V[vendor]),(SPATH,MEDIA)]:
        _,n,h=item
        out=(root if android else sh)(t,'set -o pipefail; dd if='+name+' bs=4096 count='+str(n//4096)+' 2>/dev/null | sha256sum',85)
        check(out.split()[0]==h,'wrong readback '+name)
        log('verified',name,n,h)
def inspect(boot,vendor,manifest=False):
    owner()
    if manifest:archive()
    d=Pair();t=d.u
    check(trusted(d.tag[1]),'wrong unit')
    d.verify()
    status=root(t,'bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;bootctl is-slot-bootable 0;getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;getprop ro.build.id;uname -r;blockdev --getsize64 '+BPATH+';blockdev --getsize64 '+VPATH+';blockdev --getsize64 '+SPATH).splitlines()
    check(status==['0','0','1','1','orange','1','CP4A.261205.010','6.18.65-tb371fc-android16-firststage','100663296','580661248','1330266112'],'slot, OS or size')
    gpt(t,True);power(t)
    check(root(t,'zcat /proc/config.gz|sha256sum').split()[0]==CFG,'kernel config')
    kid=kernel_id(t)
    check(kid=='80a692594609c249de315b7534a968bc15a1ee26','kernel ID')
    mods=js(PROOF/'w01/modules.json'if boot=='W01'else ROOT/'gc-pack/modules.json')
    ids=js(ROOT/'gc/live.json')['runningModules']
    for name in ('ath11k','ath11k_pci','mac80211','cfg80211','tcpm'):
        ids[name]=mods[name+'.ko']['buildId']
    for key,value in ids.items():
        check(''.join(root(t,'od -An -tx1 -j16 /sys/module/'+key+'/notes/.note.gnu.build-id').split())==value,'module '+key)
    hashes=dict(OLDIM['components'])
    hashes.update({VKL:'b0cef8e80bba23e2bd97fe2d91c8acda34384876836bfea252c1c7ffbdf6d656',HWL:'35d591917c7fe70bbd51f190096d7863318a2b520d4384bcc6e27ee016f9ce85','/vendor/bin/hw/wpa_supplicant':'87e7597f62a2bbcadbf80f083458e07c37b0387aa4645d10fd8d038193b9066c','/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc':'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4','/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc':'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79'})
    if vendor=='V12':hashes[WIFI]=js(PROOF/'v12e/manifest.json')['overlay']
    else:root(t,'test ! -e '+WIFI)
    root(t,'test '+('-e 'if boot=='W01'else '! -e ')+WAKE)
    for line in root(t,'sha256sum '+' '.join(hashes)).splitlines():
        h,name=line.split();check(hashes.pop(name)==h,'component '+name)
    check(not hashes,'missing files')
    log('active ath11k',ids['ath11k'],'wakeup-source',boot=='W01','WoWLAN',root(t,'iw phy phy0 wowlan show|head -1'))
    verify_parts(t,boot,vendor)
    service=sh(t,'service list')
    names=['android.hardware.'+s+'/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']]+['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing=[n for n in names if n not in service];check(not missing,'HAL missing '+repr(missing))
    d.verify()
    log('PASS',boot,vendor,'A, 17 services, USB & TLS, kernel',kid,'modules',len(ids),'bootTag',d.key)
    return d
if __name__=='__main__':
    owner()
    if sys.argv[1:]==['archive']:archive()
    elif len(sys.argv)==3:inspect(sys.argv[1],sys.argv[2],True)
    else:raise SystemExit('inspect: specify current boot and vendor')
