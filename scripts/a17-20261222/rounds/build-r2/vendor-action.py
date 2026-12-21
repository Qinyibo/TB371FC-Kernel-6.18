"""UG35 only. Guard both tables read-only. Permit no other partition or automatic retry."""
from recover35 import *
from deploy10 import reconnect
from tempfile import TemporaryDirectory
target='/dev/block/mapper/vendor_a'
def adb(t,*args,timeout=24):
 rc,txt=call([live.adb,'-t',t,*args],timeout)
 chk(rc==0,'adb failed for '+args[0]+', stop')
 return txt.strip()
def sh(t,cmd,timeout=25):
 return adb(t,'shell','set -e; '+cmd,timeout=timeout)
def verify_partition(t,name,n,h):
 chk(n%4096==0 and name in (target,'/dev/block/by-name/boot_a','/dev/block/mapper/system_a'),'source')
 value=sh(t,'set -o pipefail; dd if='+name+' bs=4096 count='+str(n//4096)+' 2>/dev/null | sha256sum').split()[0]
 log(name,n,value)
 chk(value==h,'readback mismatch')
def slot(t):
 dev='/dev/block/sde'
 chk(sh(t,'readlink -f /dev/block/by-name/boot_a')==dev+'11','boot path')
 chk(sh(t,'blockdev --getss '+dev)=='4096','block size')
 blocks=int(sh(t,'blockdev --getsize64 '+dev))//4096
 def read(pos,count):
  chk(0<=pos<blocks and 0<count<=32 and pos+count<=blocks,'read range')
  p=sp.run([live.adb,'-t',t,'exec-out','dd','if='+dev,'bs=4096','skip='+str(pos),'count='+str(count),'status=none'],capture_output=True,timeout=10)
  chk(p.returncode==0 and len(p.stdout)==count*4096,'table read')
  return p.stdout
 def state(i):
  h=read(i,1)
  size,crc=struct.unpack_from('<II',h,12)
  chk(h[:8]==b'EFI PART' and 92<=size<=4096 and zlib.crc32(h[:16]+bytes(4)+h[20:size])==crc,'table header')
  first,num,width,crc=struct.unpack_from('<QIII',h,72)
  chk(width==128 and num<=1024,'table length')
  data=read(first,(num*width+4095)//4096)[:num*width]
  chk(zlib.crc32(data)==crc,'table entries')
  flags=[data[x+54] for x in range(0,len(data),128) if data[x+56:x+128].decode('utf-16-le').rstrip('\x00')=='boot_a']
  chk(len(flags)==1,'one A slot')
  return flags[0]
 a=state(1)
 chk(a==state(blocks-1) and a&64 and a&4 and not a&128 and (a>>3)&7>=4,'slot A readiness')
 log('GPT pair, boot_a active successful retry',(a>>3)&7)
def guard(t,tag):
 chk(trusted(live.run('-t',t,'get-serialno'),tag) and live.run('-t',t,'get-state')=='recovery','not trusted TWRP')
 state=sh(t,'getprop ro.product.device; getprop ro.product.board; getprop ro.twrp.version; getprop ro.boot.slot_suffix; getprop ro.boot.verifiedbootstate').splitlines()
 log('Recovery',state)
 chk(state==['TB371FC','spinel','3.7.1_12-0','_a','orange'],'identity')
 a=sh(t,'cat /sys/class/typec/port0/{data_role,power_role};cat /sys/class/typec/port0-partner/accessory_mode').split()
 chk(a==['host','[device]','source','[sink]','none'],'not direct')
 info=sh(t,'cat /sys/class/power_supply/battery/{temp,capacity,voltage_now,status}').split()
 log('battery',info)
 chk(100<=int(info[0])<=400 and int(info[1])>=10 and 3650000<=int(info[2])<=4490000 and info[3] in ('Charging','Full'),'power')
 chk(sh(t,'blockdev --getsize64 /dev/block/by-name/boot_a;blockdev --getsize64 '+target+';blockdev --getro '+target).split()==['100663296','580661248','0'],'geometry')
 dm=sh(t,'readlink -f '+target).split('/')[-1]
 chk(re.fullmatch('dm-[0-9]+',dm) and sh(t,'cat /sys/block/'+dm+'/dm/name')=='vendor_a','wrong mapping')
 rows=sh(t,'cat /proc/self/mountinfo').splitlines()
 devno=sh(t,'cat /sys/block/'+dm+'/dev')
 chk(not any(r.split()[2]==devno or r.split()[4] in ('/vendor','/vendor_root') for r in rows),'mounted vendor')
 chk(any(r.split()[4]=='/tmp' and ' - tmpfs ' in r for r in rows),'tmpfs required')
 chk(not sh(t,'ls -A /sys/block/'+dm+'/holders'),'in use')
 chk(not re.search(r'^(fastbootd|dd|sideload|flash_image|updater|fsck.*|mkfs.*|tar)$',sh(t,'ps -A -o NAME'),re.M),'busy')
 slot(t)
 verify_partition(t,'/dev/block/by-name/boot_a',31657984,LEVEL)
 verify_partition(t,target,110534656,VENDOR)
def stage(t):
 partdir='/tmp/ug35-r2'
 sh(t,'mkdir -p '+partdir+'; test ! -L '+partdir+'; chmod 700 '+partdir)
 names=[]
 with TemporaryDirectory(dir=V) as tmp:
  with UG.open('rb') as f:
   while b:=f.read(32*1024*1024):
    name='x%02d'%len(names);rf=partdir+'/'+name;lf=Path(tmp)/name
    digest=sha(b)
    current=sh(t,'if test -f '+rf+'; then sha256sum '+rf+'; else echo pending; fi').split()[0]
    if current!=digest:
     lf.write_bytes(b)
     adb(t,'push',str(lf),rf,timeout=45)
    chk(sh(t,'sha256sum '+rf).split()[0]==digest,'chunk failed')
    log('chunk OK',len(names),len(b),digest)
    names.append(rf)
 chk(len(names)==4,'chunk count')
 dst=partdir+'/vendor.img'
 sh(t,'cat '+' '.join(names)+' > '+dst)
 chk(sh(t,'stat -c %s '+dst)=='110538752' and sh(t,'sha256sum '+dst).split()[0]==UGSHA,'whole file')
 log('PASS candidate in tmpfs',UGSHA)
 return dst
def run():
 files(); t,tag=wait_tw()
 guard(t,tag)
 if sys.argv[1:]!=['--ug35-once']:return
 chk(not (V/'.ug35-attempt').exists(),'already attempted')
 dst=stage(t)
 guard(t,tag);files()
 chk(sh(t,'sha256sum '+dst).split()[0]==UGSHA,'staged hash')
 with (V/'.ug35-attempt').open('x') as g:g.write(UGSHA)
 log('writing only vendor_a')
 log(sh(t,'dd if='+dst+' of='+target+' bs=1048576 conv=fsync; blockdev --flushbufs '+target+'; echo SYNC_DONE',timeout=90))
 verify_partition(t,target,110538752,UGSHA)
 verify_partition(t,'/dev/block/by-name/boot_a',31657984,LEVEL)
 log('verified. Reboot Android')
 chk(call([live.adb,'-t',t,'reboot'],15)[0]==0,'reboot')
 u,w=reconnect(tag)
 health(u,w,True,False,L)
 chk(disk(u,'mapper/vendor_a',26987)==UGSHA,'live vendor')
 chk(disk(u,'by-name/boot_a',7729)==LEVEL,'live boot')
 chk(disk(u,'mapper/system_a',324772)==SYSTEM,'live system')
 log('Three active partition digests OK')
 chk(root(u,'sha256sum /vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc').split()[0]=='fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79','service digest')
 log(root(u,'getprop init.svc.vendor.usb-gadget; ls -l /config/usb_gadget/g1/functions; cat /sys/class/udc/*/function; ls -Z /sys/class/udc/*/function'))
 hals(u)
 log('PASS UG35')
if __name__=='__main__':run()
