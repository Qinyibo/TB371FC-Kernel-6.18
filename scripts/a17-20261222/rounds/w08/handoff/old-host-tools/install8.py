"""One manual operation per call. Protected TB371FC #08D boot_a and vendor_a only."""
from site8 import *
import os,ipaddress,tempfile
from contextlib import contextmanager
import msvcrt
@contextmanager
def exclusive():
    with (ROOT/'install-01/.device.lock').open('a+b') as f:
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def run(args,sec=12):
    p=sp.run(list(map(str,args)),timeout=sec,capture_output=True)
    return p.returncode,(p.stdout+b'\n'+p.stderr).decode('utf8','replace').replace('\r','').strip()
def rows():
    return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)',adb('devices','-l'),re.M)
def fastboot():
    code,out=run([FB,'devices']);check(not code,'fastboot enumeration')
    return [x.split()[0]for x in out.splitlines()if x.split()[1:2]==['fastboot']]
def brief(boot,vendor,nxt,kind,op):
    check(re.fullmatch('[a-z0-9-]{3,30}',op),'operation name')
    check(boot in B and vendor in V,'baseline')
    before=V[vendor] if kind=='vendor' else B[boot]
    after=V[nxt] if kind=='vendor' else B[nxt]
    check(after!=before,'no delta')
    for item in (B[boot],V[vendor],after):local(item)
    if kind=='vendor':check((vendor,nxt)in [('V11','V12'),('V12','V11')]and boot=='W01','one vendor step')
    else:check((boot,nxt)in [('K2','W01'),('W01','K2')]and vendor=='V11','one boot step')
    current=(E/'BASELINE.md').read_text(encoding='utf-8-sig')
    check('580661248' in current and '100663296'in current and MEDIA[2]in current,'reference changed')
    plan=dict(operation=op,kind=kind,baseBoot=boot,baseVendor=vendor,next=nxt,expected=before[2],candidate=after[2],baseBytes=before[1],newBytes=after[1],bootSHA=B[boot][2],vendorSHA=V[vendor][2],media=MEDIA[2])
    return plan
def tw_find():
    ds=[(s,t) for s,st,t in rows()if st=='recovery'and ':'not in s]
    check(len(ds)==1 and trusted(ds[0][0]),'matching USB TWRP not present')
    return ds[0][1]
def tw_state(t,boot,vendor):
    check(tw_find()==t and trusted(adb('-t',t,'get-serialno')) and adb('-t',t,'get-state')=='recovery','TWRP connection changed')
    def read(cmd):return sh(t,'set -e; '+cmd)
    ident=read('getprop ro.product.device;getprop ro.product.board;getprop ro.twrp.version;getprop ro.boot.slot_suffix;getprop ro.boot.verifiedbootstate').splitlines()
    check(ident==['TB371FC','spinel','3.7.1_12-0','_a','orange'],'TWRP model or slot')
    flags=read('cat /sys/class/typec/port0/data_role /sys/class/typec/port0/power_role /sys/class/typec/port0-partner/accessory_mode').split()
    check(flags==['host','[device]','source','[sink]','none'],'TWRP USB role')
    bat=read('cat /sys/class/power_supply/battery/temp /sys/class/power_supply/battery/capacity /sys/class/power_supply/battery/voltage_now /sys/class/power_supply/battery/status').split()
    check(100<=int(bat[0])<=400 and 10<=int(bat[1])<=100 and 3650000<=int(bat[2])<=4490000 and bat[3] in ('Charging','Full'),'TWRP power')
    log('TWRP',ident,flags,bat)
    geom=read('blockdev --getsize64 '+BPATH+';blockdev --getsize64 '+VPATH+';blockdev --getro '+VPATH+';blockdev --getsize64 '+SPATH).split()
    check(geom==['100663296','580661248','0','1330266112'],'partition geometry')
    dm=read('readlink -f '+VPATH).split('/')[-1]
    check(re.fullmatch('dm-[0-9]+',dm) and read('cat /sys/block/'+dm+'/dm/name')=='vendor_a','dm mapping')
    info=read('cat /proc/self/mountinfo').splitlines();dn=read('cat /sys/block/'+dm+'/dev')
    check(all(s.split()[2]!=dn and s.split()[4]not in ('/vendor','/vendor_root')for s in info),'vendor in use')
    check(any(s.split()[4]=='/tmp'and' - tmpfs 'in s for s in info),'tmpfs not available')
    check(not read('ls -A /sys/block/'+dm+'/holders'),'dm busy')
    check(not re.search(r'^(fastbootd|dd|sideload|flash_image|updater|fsck.*|mkfs.*|tar)$',read('ps -A -o NAME'),re.M),'other operation active')
    gpt(t,False)
    verify_parts(t,boot,vendor,False)
def prepare_vendor(t,item):
    f,n,h=item
    base='/tmp/tb23-'+h[:12]
    sh(t,'set -e; mkdir -p '+base+'; test ! -L '+base+'; chmod 700 '+base)
    names=[]
    with tempfile.TemporaryDirectory(dir=W)as tmp,f.open('rb')as src:
        while b:=src.read(32*1024*1024):
            name='piece%02d'%len(names);path=base+'/'+name
            digest=sha(b)
            present=sh(t,'if test -f '+path+'; then sha256sum '+path+';else echo pending;fi').split()[0]
            if present!=digest:
                file=Path(tmp)/name;file.write_bytes(b)
                adb('-t',t,'push',file,path,timeout=55)
            check(sh(t,'sha256sum '+path).split()[0]==digest,'chunk verify')
            log('verified tmpfs chunk',len(names)+1,len(b),digest)
            names.append(path)
    check(len(names)==4,'chunk count')
    dst=base+'/vendor.img'
    sh(t,'set -e; cat '+' '.join(names)+' > '+dst)
    check(sh(t,'stat -c %s '+dst)==str(n)and sh(t,'sha256sum '+dst).split()[0]==h,'tmpfs complete hash')
    log('verified full tmpfs file',n,h);return dst
def var(s,key):
    code,out=run([FB,'-s',s,'getvar',key])
    m=re.search(r'^(?:\(bootloader\)\s*)?'+re.escape(key)+r':\s*(\S+)',out,re.M|re.I)
    check(code==0 and m,'fastboot getvar '+key)
    return m[1]
def fbgate():
    ds=fastboot();check(len(ds)==1 and trusted(ds[0]),'wrong fastboot device')
    s=ds[0];check(var(s,'serialno')==s,'fastboot identity')
    fields='product is-userspace unlocked current-slot slot-successful:a slot-unbootable:a slot-retry-count:a partition-size:boot_a battery-voltage battery-soc-ok'.split()
    a=[var(s,k)for k in fields];log('bootloader',dict(zip(fields,a)))
    check(a[:6]==['spinel','no','yes','a','yes','no']and int(a[6],0)>=4,'wrong A slot, locked or fastbootd')
    check(int(a[7],0)==100663296 and 3650<=int(a[8],0)<=4490 and a[9]=='yes','boot capacity or voltage')
    return s
def reconnect(op,prev):
    start=time.monotonic();tried=set();usb=False;dual=False
    while time.monotonic()-start<90:
        r=rows()
        u=[(s,t) for s,state,t in r if state=='device'and ':'not in s and '_adb-tls'not in s]
        if u:
            check(len(u)==1 and trusted(u[0][0]),'different USB unit')
            t=u[0][1]
            if not usb:log('USB Android back',round(time.monotonic()-start,1));usb=True
            k=identity(t);check(k[0]=='tb371fc' and trusted(k[1]) and sha(k[2].encode())[:12]!=prev and k[-1]=='_a','wrong Android boot')
            wifi=sh(t,'settings get global adb_wifi_enabled 2>/dev/null || :')
            if wifi=='1':
                ports=re.search(r'\btls_port=(\d+)',sh(t,'dumpsys adb 2>/dev/null |grep tls_port || :'))
                ip=re.search(r'\binet ([\d.]+)/',sh(t,'ip -4 addr show wlan0 2>/dev/null || :'))
                if ports and ip and 1024<int(ports[1])<=65535 and ports[1]!='5555' and ipaddress.ip_address(ip[1]).is_private:
                    ep=ip[1]+':'+ports[1]
                    peers=[q for s,state,q in r if state=='device' and (s==ep or ('_adb-tls-connect.' in s and k[1]in s))]
                    if not peers and ep not in tried:
                        tried.add(ep);rc,_=run([ADB,'connect',ep],10);log('paired TLS connect',rc)
                    if peers:
                        tag=identity(peers[0])
                        check(tag[:4]==k[:4] and tag[-1]==k[-1],'TLS peer mismatch')
                        if not dual:log('dual verified',round(time.monotonic()-start,1));dual=True
                        if k[4]=='1'and root(t,'bootctl is-slot-marked-successful 0 || :')=='1':
                            log('boot complete, successful A',round(time.monotonic()-start,1));return
            elif k[4]=='1'and wifi=='0':raise RuntimeError('wireless disabled; leave off')
        time.sleep(.45)
    raise RuntimeError('90s observation elapsed; inspect, no repeat')
def enter(plan):
    owner();archive()
    check(not list(PROOF.glob(plan['operation']+'.*')),'retained operation exists')
    check(not fastboot() and not any(st in ('recovery','sideload')for _,st,_ in rows()),'other transport')
    d=inspect(plan['baseBoot'],plan['baseVendor'])
    g=d.gate();check(g['displayCount']==1 and g['playing']==0,'active media or second screen')
    if g['interactive']:
        check(sh(d.u,"dumpsys window displays |grep -cE 'mCurrentFocus=.*(com.android.launcher3/|NotificationShade|Keyguard)' || :")=='1','foreground changed')
    check(sh(d.u,'settings get global adb_wifi_enabled')=='1','TLS was disabled')
    owner();power(d.u);d.verify()
    plan.update(previous=d.key,epoch=time.time())
    write(PROOF/(plan['operation']+'.transition.json'),plan)
    mode='recovery'if plan['kind']=='vendor'else'bootloader'
    log('enter',mode,'no write');adb('-t',d.u,'reboot',mode,timeout=15)
    start=time.monotonic();hop=False
    while time.monotonic()-start<90:
        if mode=='recovery' and any(st=='recovery'for _,st,_ in rows()):
            t=tw_find();tw_state(t,plan['baseBoot'],plan['baseVendor']);log('READY TWRP');return
        if mode=='bootloader' and fastboot():fbgate();log('READY FASTBOOT');return
        if mode=='recovery' and not hop and fastboot():
            unit=fbgate();hop=True
            code,resp=run([FB,'-s',unit,'reboot','recovery'],15)
            log('recovery hop',code,resp.replace(unit,'[unit]'))
            check(code==0,'reboot recovery')
        time.sleep(.4)
    raise RuntimeError('no verified transition within 90 s; do not retry')
def install(plan):
    op=plan['operation'];old=plan['baseBoot'];v=plan['baseVendor'];new=plan['next'];kind=plan['kind']
    marker=PROOF/(op+'.attempt')
    check(not marker.exists(),'previous write attempted, inspect')
    owner();verify_gates()
    check(time.time()-plan['epoch']<240 and time.time()>=plan['epoch'],'enter stage stale')
    if kind=='vendor':
        t=tw_find();tw_state(t,old,v)
        dst=prepare_vendor(t,V[new])
        tw_state(t,old,v);owner();local(V[new]);local(V[v])
        check(tw_find()==t and sh(t,'sha256sum '+dst).split()[0]==plan['candidate'],'staged hash or transport drift')
        with marker.open('x')as f:f.write(utc()+' '+plan['candidate'])
        log('single vendor_a write',V[new][1],V[new][2])
        out=sh(t,'set -e; dd if='+dst+' of='+VPATH+' bs=1048576 conv=fsync; blockdev --flushbufs '+VPATH+'; echo SYNC_DONE',90)
        check('SYNC_DONE'in out,'sync incomplete')
        verify_parts(t,old,new,False);gpt(t,False)
        log('TWRP exact readback passed');check(tw_find()==t,'device changed at reboot')
        adb('-t',t,'reboot',timeout=15);v=new
    else:
        s=fbgate()
        check(0<=time.time()-plan['epoch']<150,'fresh fastboot checks needed')
        item=B[new];local(B[old]);local(item);owner();check(fastboot()==[s],'last peer')
        with marker.open('x')as f:f.write(utc()+' '+plan['candidate'])
        log('single boot_a write',item[1],item[2])
        rc,out=run([FB,'-s',s,'flash','boot_a',item[0]],80);out=out.replace(s,'[unit]')
        log('result',rc,out)
        check(rc==0 and out.count("Sending 'boot_a'")==1 and out.count("Writing 'boot_a'")==1 and not re.search('Erasing|Setting current.slot|Switching slot',out,re.I),'uncertain fastboot result')
        check(re.search(r"Sending 'boot_a' \("+str(item[1]//1024)+r" KB\)\s+OKAY",out) and re.search(r"Writing 'boot_a'\s+OKAY",out)and'Finished. Total time:'in out,'transfer or write status')
        warning=[x.strip()for x in out.splitlines()if re.search('fail|error',x,re.I)]
        known=["Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'unknown command')","Failed to fetch first 1048576 bytes of super partition"]
        check(not warning or(warning==known and out.index('Fetching super')<out.index("Sending 'boot_a'")),'unknown warning')
        check(fastboot()==[s] and var(s,'current-slot')=='a'and var(s,'slot-unbootable:a')=='no','after write A')
        check(run([FB,'-s',s,'reboot'],15)[0]==0,'fastboot reboot result');old=new
    log('rebooted; monitoring 90s')
    reconnect(op,plan['previous'])
    inspect(old,v)
    write(PROOF/(op+'.receipt.json'),dict(boot=old,vendor=v,finished=utc(),readback=True,transport='USB + paired TLS',hash=plan['candidate']))
    log('VERIFIED',op,old,v)
if __name__=='__main__':
    mode,op,kind,boot,vendor,nextid=sys.argv[1:]
    check(kind in ('vendor','boot'),'scope')
    with exclusive():
        owner();plan=brief(boot,vendor,nextid,kind,op)
        if mode=='inspect':inspect(boot,vendor,True)
        elif mode=='enter':enter(plan)
        elif mode=='write-once':
            prior=js(PROOF/(op+'.transition.json'))
            check(all(prior[k]==v for k,v in plan.items()),'operation mismatch')
            install(prior)
        else:raise RuntimeError('explicit verb')
