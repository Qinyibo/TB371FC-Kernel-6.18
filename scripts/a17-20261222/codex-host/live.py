"""Only for the two temporary, test-signed, permission-free packages on the verified A slot."""
from pad import *
from contextlib import contextmanager
import base64
W=Path(__file__).parent
OUT=E/'live-1221-01a2965a-r6'
BASE=json.loads((OUT/'baseline.json').read_text())
VIDEO='org.example.tbvideo.r5'
INST='org.example.tucheck.r6'
ORIGINAL='7886c2e8359d07a23d072e48ebbe851cd59623062b8b205286e6de8345e41588'
def pkg(t,name):
    return sh(t,'pm path --user 0 '+name+' || :').removeprefix('package:')
def absent(t,name):
    return not sh(t,'pm list packages -u '+name+' |grep -Fx package:'+name+' || :')
def foreground(t,app=''):
    names='com.android.launcher3'+('|'+app if app else '')
    return sh(t,'dumpsys window displays | grep -Ec '+shlex.quote('mCurrentFocus=.*('+names.replace('.','[.]')+')/')+' || :')=='1'
def until(fn,sec,why):
    end=time.monotonic()+sec
    while time.monotonic()<end:
        value=fn()
        if value:return value
    raise RuntimeError(why)
def level(t):
    audio=sh(t,"dumpsys audio |grep -A8 '^- STREAM_MUSIC:'")
    check('Devices: speaker(2)' in audio,'speaker not selected')
    return int(re.search(r'streamVolume:\s*(\d+)',audio)[1])
def connected(d):
    d.verify()
    check(d.key==BASE['gate']['bootTag'] and int(d.tag[3])==BASE['gate']['adbd'],'different boot')
    check(sh(d.u,'cat /sys/class/typec/port0/data_role').endswith('[device]'),'role changed')
    check(sh(d.u,'dumpsys battery | grep -E "USB powered|Dock powered"').splitlines()[0].endswith('true'),'direct host required')
@contextmanager
def screen(d,rec):
    connected(d);t=d.u
    g=d.gate();vol=level(t)
    check(not g['playing'] and g['displayCount']==1 and g['orientation'] in (['1'],['3']) and vol in (0,1),'screen/audio')
    check(sh(t,'dumpsys lock_settings | grep -i CredentialType').strip()=='CredentialType: NONE','secured')
    check(sh(t,"dumpsys trust |grep -oE 'deviceLocked=[01]'|head -1")=='deviceLocked=0','locked')
    rec.update(before=g,volume=vol)
    try:
        if not g['muted']:
            root(t,'cmd media_session volume --stream 3 --set 0')
        check(level(t)==0 and d.gate()['muted'],'silence failed')
        if not g['interactive']:sh(t,'input keyevent KEYCODE_WAKEUP')
        until(lambda:d.gate()['screenOn'],8,'wake')
        if not d.gate()['unlocked']:sh(t,'wm dismiss-keyguard')
        until(lambda:d.gate()['unlocked'] and foreground(t),8,'not launcher')
        yield
    finally:
        connected(d)
        cur=d.gate()
        if not g['interactive'] and cur['interactive'] and not cur['playing'] and cur['displayCount']==1:
            if until(lambda:foreground(t),6,'foreground changed, skipping sleep'):
                sh(t,'input keyevent KEYCODE_SLEEP')
                until(lambda:not d.gate()['screenOn'],7,'sleep')
        if not g['muted'] and level(t)==0 and not d.gate()['playing']:
            root(t,'cmd media_session volume --stream 3 --set '+str(vol))
        rec.update(after=d.gate(),endLevel=level(t))
        check(rec['endLevel']==vol and rec['after']['muted']==g['muted'],'audio restoration')
        print('restored',rec['after']['screenOn'],rec['endLevel'],flush=True)
@contextmanager
def installed(d,name,file,h,rec):
    t=d.u
    check(name in (VIDEO,INST) and absent(t,name) and hashfile(file)==h,'package name in use or wrong hash')
    check('Success' in adb('-t',t,'install','-t','--user','0',file,timeout=100),'install '+name)
    path=pkg(t,name)
    def same():
        d.verify()
        check(re.fullmatch(r'/data/app/[^/]+/[^/]+/base\.apk',path) and pkg(t,name)==path,'path')
        check(sh(t,'sha256sum '+shlex.quote(path)).split()[0]==h,'device APK hash')
    try:
        same()
        perms=sh(t,"dumpsys package "+name+r" | grep -E '^ +([[:alnum:]_]+\.)+permission\.[[:alnum:]_]+(:|$)' || :")
        check(not perms or all(s.strip().startswith('android.permission.POST_NOTIFICATIONS') and 'granted=true' not in s for s in perms.splitlines()),'unexpected permission')
        yield path
    finally:
        same()
        check('Success' in adb('-t',t,'uninstall',name,timeout=80) and absent(t,name),'cleanup '+name)
        rec.setdefault('removed',[]).append(name)
def sample(d,code,driverpath,meta,result,driver='test'):
    t=d.u;g=d.gate()
    check(g['muted'] and not g['playing'] and g['unlocked'] and g['displayCount']==1 and foreground(t,VIDEO),'test state')
    check(re.fullmatch(r'[0789][0123]|[4567][0-9]|3[0-9]',code),'bad input')
    old=sh(t,'pidof '+VIDEO+' || :')
    mark=sh(t,'date +%s.%N')
    # This platform API is private. Instrumentation scopes access to this single test process.
    cmd='am instrument --user 0 --no-hidden-api-checks -e route '+code[0]+' -e clip '+code[1]+' -e driver '+driver+' '+INST+'/.DriverRun'
    start=sh(t,cmd)
    check(not start or 'Error' not in start,'instrumentation '+start[:160])
    row=dict(code=code,start=utc(),driver=driver,lines=[])
    result['runs'].append(row)
    def proc():
        p=sh(t,'pidof '+VIDEO+' || :')
        return p if p.isdigit() and p!=old else ''
    pid=until(proc,8,'test process not started')
    row['pid']=pid
    def read():
        lines=sh(t,'logcat -b main -d --pid='+pid+' -T '+mark+' -s VideoRoute:I TurnipRun:I -v raw').splitlines()
        row['lines']=[s for s in lines if not s.lstrip().startswith('at ')]
        return any(s.startswith(('FINISHED','ERROR','Driver selection failed','COLOR_END','HDR_END')) for s in lines) or sh(t,'pidof '+VIDEO+' || :')!=pid
    until(read,35,'timeout')
    if sh(t,'pidof '+VIDEO+' || :')!=pid or not any(s.startswith(('FINISHED','COLOR_END','HDR_END')) for s in row['lines']):
        logs=sh(t,'logcat -b main -b crash -d --pid='+pid+' -T '+mark+' -v raw -s TurnipRun:I VideoRoute:I vulkan:E linker:E AndroidRuntime:E DEBUG:E libc:F | head -26')
        row['failure']=re.sub(r'/data/app/[^ ]+','[apk]',logs)
        print(row['failure'],flush=True)
        raise RuntimeError('test exited or failed')
    maps=root(t,'cat /proc/'+pid+'/maps |grep -E "vulkan[.]freedreno|org[.]example[.]tucheck[.]r6" || :')
    offsets=[int(s.split()[2],16) for s in maps.splitlines() if driverpath in s and 'r-xp' in s]
    row['testExecOffsets']=offsets
    row['vendorMapped']='/vendor/lib64/hw/vulkan.freedreno.so' in maps
    row['unloadBuiltin']=sh(t,'logcat -b main -d --pid='+pid+' -T '+mark+" -s vulkan:D -v raw |grep -cF 'Unload builtin Vulkan driver.' || :")=='1'
    off=meta['sections']['assets/driver/vulkan.freedreno.so']
    row['testLoaded']=any(off<=x<off+meta['size'] for x in offsets)
    row['hwui']=sh(t,"dumpsys gfxinfo "+VIDEO+" |grep -E '^[[:space:]]*Pipeline=' |head -1 || :")
    row['end']=utc()
    print(code,pid,row['testLoaded'],row['vendorMapped'],row['hwui'],flush=True)
    print(*[s for s in row['lines'] if s.startswith(('VK_','MAGENTA','LUMA','COLOR_END'))],sep='\n',flush=True)
    # A zygote mapping can survive dlclose. Match the loader's handoff AND executable APK offsets.
    check(row['testLoaded']==(driver=='test') and row['unloadBuiltin']==(driver=='test'),'driver handoff mismatch')
    if driver=='builtin':check(row['vendorMapped'],'missing vendor control')
    if code[0]=='5' or VIDEO==INST:
        print(*[s.split(' values=')[0] for s in row['lines'] if s.startswith(('KMS_COLOR_CAP','RAW ','FORMAT','DECODE','HDR_BUFFER','SCALE','HDR_EOS'))],sep='\n',flush=True)
    elif code[0]=='9':
        print(*row['lines'],sep='\n',flush=True)
        field=next(s for s in row['lines'] if s.startswith('COLOR_END'))
        testfile='/data/user/0/'+VIDEO+'/cache/p010.bin'
        on_device=root(t,'sha256sum '+testfile).split()[0]
        data=base64.b64decode(root(t,'base64 '+testfile,45))
        check(len(data)==int(field.split('bytes=')[1]) and hashlib.sha256(data).hexdigest()==on_device,'readback integrity '+str(len(data)))
        fp=OUT/(meta['name']+'-pixels-'+str(time.time_ns())+'.bin')
        with fp.open('xb') as raw:raw.write(data)
        row.update(pixels=fp.name,digest=hashfile(fp))
        check('code=0 ' in field,'compute failed')
    else:check('Vulkan' in row['hwui'],'wrong renderer')
    check(sh(t,'pidof '+VIDEO+' || :')==pid,'renderer changed')
def run(name,codes):
    d=Pair()
    a=W/'apk'/name
    meta=json.loads((a/'checked.json').read_text())
    rec=dict(meta=meta,original=ORIGINAL,runs=[],start=utc())
    log=OUT/(name+'-'+str(time.time_ns())+'.json')
    try:
        with screen(d,rec),installed(d,VIDEO,R/'hdr23/video4.apk',ORIGINAL,rec),installed(d,INST,a/'instrument.apk',meta['apk'],rec) as path:
            for code in codes:sample(d,code[-2:],path,meta,rec,'builtin' if code.startswith('b') else 'test')
    finally:
        rec.update(end=utc())
        write(log,rec)
        print(log.name,flush=True)
if __name__=='__main__':run(sys.argv[1],sys.argv[2:])
