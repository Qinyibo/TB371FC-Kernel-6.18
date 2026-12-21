"""Deployment checks for TB371FC #23. This file by itself is read-only on the tablet."""
from pad import *
import base64,struct,zlib,secrets,zipfile,os
W=Path(__file__).resolve().parent
ROOT=E/'live-1221-01a2965a-r6'
PROOF=ROOT/'install-01'
FB=Path('E:/android-sdk/platform-tools/fastboot.exe')
pin=json.loads((OLD/'role03b/.role03b-local').read_text(encoding='utf8'))
VPATH='/dev/block/mapper/vendor_a'
BPATH='/dev/block/by-name/boot_a'
SPATH='/dev/block/mapper/system_a'
VKL='/vendor/lib64/hw/vulkan.freedreno.so'
HWL='/vendor/bin/hw/android.hardware.composer.hwc3-service.drm'
CFG='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
ZIPHASH='9732a3c0ad0549e766f07bd85c3dc18c3ae561f4e7eccfb10c5a2b10c9eb9641'
VK0='6d0f659073ab85599a95b020cb4e1a49d889373ce348f2bd40485fe2b57cb850'
VK3='b0cef8e80bba23e2bd97fe2d91c8acda34384876836bfea252c1c7ffbdf6d656'
HW0='93957620c834de35b5f8eba78b1e71acec5c4820e6ff0edbffcb8bbaaca587a7'
HW1='881e1a607f4d5876ac57d7b5b7074690e19aa0c45c0a53e100a20144180fd330'
MEDIA=(parts[2][1],1330266112,'c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf')
V={'PHOTO25':(parts[1][1],110546944,'af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515'),
   'TU03':(ROOT/'vendor-tu03/vendor-TU03-67f179d5.img',110546944,'67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba'),
   'TU03-HWC01':(ROOT/'vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img',110546944,'2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519')}
B={'ROLE03B':(parts[0][1],31666176,'a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7'),
   'AB30':(ROOT/'ab30-pack/boot-ab30-01.img',31666176,'14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252'),
   'GC':(ROOT/'gc-pack/boot-gc-01.img',31666176,'78c4f58bfa067a0c2d2bed675ea7b2b4312fb132e70c5d840d612f068d18f9ac'),
   'DITHER':(ROOT/'dither-pack/boot-dither-01.img',31666176,'473ce2a6ac18408b715db0b91cb4dcc9719c5fbc3ef249518720f3fc7ad0ac91')}
def log(*s):
    line=' '.join(map(str,(utc(),*s)))
    print(line,flush=True)
    with (PROOF/'device.log').open('a',encoding='utf8',newline='\n')as f:f.write(line+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def js(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def owner():
    current=os.environ['TB371FC_OWNER']
    check([(a['id'],a['owner'])for a in js(E/'queue.json') if a['state']=='active']==[('23',current)],'not owner of #23')
def trusted(s):
    return secrets.compare_digest(sha(bytes.fromhex(pin['salt'])+s.encode()),pin['unit'])
def local(item):
    f,n,h=item
    check(not f.is_symlink() and f.stat().st_size==n and n%4096==0 and hashfile(f)==h,'local hash '+f.name)
def verify_gates():
    note=(PROOF/'vintf-init.log').read_text()
    check(all(s in note.splitlines()for s in ['INIT_OK','COMPATIBLE','VINTF_OK']),'VINTF / init')
    gate=(PROOF/'vendor-gates.log').read_text()
    check('3_FILESYSTEMS_VALID' in gate and gate.count('vendor entries 696, unlabeled 0, matching modules 15')==3 and gate.count('pinned 4 KiB exceptions 26')==3 and gate.count('load order: boot 106 vendor rc 15')==3,'vendor gate')
    check(js(ROOT/'tu03-verified.json')['pixelCopies']==26 and js(ROOT/'tu03-verified.json')['physicalWindows']==9,'actual TU03 tests')
    for tag in ['sf','hwc']:
        abi=js(ROOT/(tag+'-abi.json'));check(abi['matchingControl'] and not abi['newImports'] and not abi['missing'],'changed dependencies')
    check(hashfile(W/'tu03.so')==VK3 and hashfile(W/'composer.hdr')==HW1,'build artifacts')
    check(hashfile(ROOT/'gc-pack/modules.json')=='d686f36d257e00ce9e26e316f529d495b11463167b420d816658c1bd94c47f48','CRC records')
    for tag in ['ab30','gc','dither']:
        x=js(ROOT/(tag+'-pack/manifest.json'))
        check(x['base']['sha256']==B['ROLE03B'][2] and x['sha256']==B[tag.upper()][2] and x['roundTrip'] and x['duplicatePack'] and x['config']==CFG and x['crcCount']==6903 and x['bootModules']==106 and x['vendorModules']==15,'ACK manifest '+tag)
        check(x['ramdisk']=='a3f06252f354e53b2bd198c12521c79709c91d9236ac11dc024b96300a03b133'and x['dtb']=='4f6958cfef113d16310ff01191e912fa6472f880b164a88f3df8b3079d87bc69' and x['moduleOrder']=='93ee73bc79501201955f65f225d9d64aa66f06f1b9892a92efd0008e9683e9a5','ACK payload '+tag)
def archive():
    release=ROOT/'release/TB371FC-HDR-TU03.zip'
    check(hashfile(release)==ZIPHASH,'release zip hash')
    with zipfile.ZipFile(release) as z:
        checks=z.read('SHA256SUMS').decode().splitlines()
        check(len(z.namelist())==135 and len(checks)==134,'members')
        for entry in checks:
            h,n=entry.split('  ',1);check(sha(z.read(n))==h,'archive member '+n)
        check(json.loads(z.read('manifest.json'))==js(ROOT/'release-TU03.json')['manifest'],'archive manifest')
    for item in [*V.values(),*B.values(),MEDIA]:local(item)
    verify_gates()
    log('7 images and MEDIA32 local files, archive, metadata, ELF, CRC and vendor evidence OK')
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
    want='6d796a725c9275a926b50edfbbf6e5ea2dc2e498'if boot=='ROLE03B'else js(ROOT/(boot.lower()+'-pack/manifest.json'))['buildID'][boot.lower()]
    check(kid==want,'wrong kernel ID')
    ids=js(ROOT/'gc/live.json')['runningModules']
    for key,value in ids.items():
        check(''.join(root(t,'od -An -tx1 -j16 /sys/module/'+key+'/notes/.note.gnu.build-id').split())==value,'module '+key)
    hashes={VKL:VK0 if vendor=='PHOTO25' else VK3,HWL:HW1 if vendor=='TU03-HWC01' else HW0,'/system/bin/surfaceflinger':'a5a6067f87734b40920c08bfd812ea871b9e82020cb9a0998d24f4a9523e4668','/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc':'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4','/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc':'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79'}
    for line in root(t,'sha256sum '+' '.join(hashes)).splitlines():
        h,name=line.split();check(hashes.pop(name)==h,'component '+name)
    check(not hashes,'missing files')
    verify_parts(t,boot,vendor)
    service=sh(t,'service list')
    names=['android.hardware.'+s+'/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']]+['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing=[n for n in names if n not in service];check(not missing,'HAL missing '+repr(missing))
    d.verify()
    log('PASS',boot,vendor,'A, 17 services, USB & TLS, kernel',kid,'modules',len(ids),'bootTag',d.key)
    return d
if __name__=='__main__':
    if sys.argv[1:]==['archive']:archive()
    elif len(sys.argv)==3:inspect(sys.argv[1],sys.argv[2],True)
    else:raise SystemExit('inspect: specify current boot and vendor')
