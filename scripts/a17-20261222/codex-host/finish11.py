"""Close only the existing S03/V11 work. No flash, power, settings, or package changes."""
from install7 import Pair, exclusive, adb, root, sh, hashfile, check, kernel_id, trusted, js, write, E, W, ROOT, PROOF, utc
from pathlib import Path
import os,sys,re,subprocess as sp,secrets,shlex,shutil,json,time
OWNER='Codex-01a2965a-close11'
OUT=PROOF/'close-v11'
SCR=Path('<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch')
SDK=Path('E:/android-sdk')
AJ=SDK/'platforms/android-35/android.jar'
D8=SDK/'build-tools/35.0.0/lib/d8.jar'
def own():
    ownlist=[(x['id'],x['owner'])for x in js(E/'queue.json')if x['state']=='active']
    check(ownlist in [ [(k,OWNER)]for k in ('16','17','19','20') ],'queue')
    return ownlist[0][0]
def getstate():
    own()
    d=Pair(); d.verify()
    check(trusted(d.tag[1]) and d.tag[-1]=='_a','target')
    check(kernel_id(d.u)=='80a692594609c249de315b7534a968bc15a1ee26','unexpected kernel')
    check(root(d.u,'bootctl get-current-slot;bootctl is-slot-marked-successful 0')=='0\n1','slot')
    check(sh(d.u,'cat /sys/class/typec/port0/data_role').endswith('[device]'),'role')
    return d
def java(name,*sources):
    check(re.fullmatch('[a-z0-9-]+',name),'build id')
    p=W/('client-'+name);p.mkdir()
    for src in sources:shutil.copyfile(src,p/src.name)
    sp.run(['javac.exe','--release','11','-encoding','UTF-8','-classpath',str(AJ),*[f.name for f in sources]],cwd=p,check=True)
    sp.run(['java.exe','-cp',str(D8),'com.android.tools.r8.D8','--lib',str(AJ),'--min-api','34','--output','.',*sorted(f.name for f in p.glob('*.class'))],check=True,cwd=p)
    print('built',name,hashfile(p/'classes.dex'))
def state(d):
    t=d.u
    g=d.gate();g.pop('bootTag');g.pop('adbd')
    g['services']=root(t,"ps -A -o PID,NAME|grep -E ' (android.hardware.media.c2-default-service|surfaceflinger|android.hardware.composer.hwc3-service.drm|media.swcodec)$'").splitlines()
    g['volume']=sh(t,'cmd media_session volume --stream 3 --get |tail -1')
    g['hz']=sh(t,"settings get system min_refresh_rate;settings get system peak_refresh_rate;settings get global low_power;dumpsys display|grep -E 'mDefault(Peak)?RefreshRate:'|head -3;dumpsys SurfaceFlinger|grep -oE 'renderRate=[0-9.]+ Hz'|head -1").splitlines()
    g['faults']=root(t,"dmesg |grep -Ei '(venus.*(fatal|crash|watchdog|timed out|iommu.*fault)|arm-smmu.*(fault|unhandled)|msm_vidc.*fatal)'|wc -l || :")
    g['tombs']=root(t,"ls -l /data/tombstones | sha256sum").split()[0]
    return g
def save(name,obj):
    OUT.mkdir(exist_ok=True)
    p=OUT/(name+'-'+str(time.time_ns())+'.json')
    write(p,obj);print(p.name,flush=True)
def runprobe(d,file,name,main='',args='',sec=85):
    before=state(d)
    check(before['playing']==0 and before['displayCount']==1,'busy')
    check(re.fullmatch('[A-Za-z0-9 ._-]*',main+args),'test command')
    t=d.u;d.verify();own()
    digest=hashfile(file)
    folder='/data/local/tmp/tb11-'+secrets.token_hex(6)
    path=folder+('/probe.dex'if main else '/probe')
    record=dict(start=utc(),title=name,sha=digest,before=before,main=main,args=args)
    sh(t,'mkdir -m 700 '+folder)
    try:
        adb('-t',t,'push',file,path,timeout=15)
        check(sh(t,'sha256sum '+path).split()[0]==digest,'probe hash')
        sh(t,'chmod '+('400'if main else '500')+' '+path)
        cmd=(('CLASSPATH='+path+' app_process /system/bin '+main)if main else path)+' '+args
        record['epoch']=sh(t,'date +%s.%N')
        res=sp.run([str(__import__('pad').ADB),'-t',str(t),'shell',cmd],capture_output=True,timeout=sec)
        out=(res.stdout+res.stderr).decode('utf8','replace').replace('\r','')
        record.update(exit=res.returncode,lines=out.strip().splitlines())
        print(out[:3100],flush=True)
    finally:
        d.verify()
        sh(t,'rm -f '+path+' && rmdir '+folder)
        check(sh(t,'test ! -e '+folder+' && echo absent')=='absent','cleanup')
        record.update(clean=True,after=state(d),end=utc())
        save(name,record)
    print('rc',res.returncode,'stable services',record['before']['services']==record['after']['services'],'faults',record['after']['faults'],'tombstones unchanged',record['before']['tombs']==record['after']['tombs'])
    return record
if __name__=='__main__':
    cmd=sys.argv[1];own()
    if cmd=='compile':
        java('ag',SCR/'HevcEncProbe.java',E/'live-01a293b9-r4/Check19.java')
    elif cmd=='build':
        java(sys.argv[2],W/'Verify11.java')
    else:
        with exclusive():
            d=getstate()
            if cmd=='state':print(state(d))
            if cmd=='java':
                label,main,name=sys.argv[2:5]
                assert re.fullmatch('[a-z0-9-]+',label+name)
                r=runprobe(d,W/('client-'+label)/'classes.dex',name,main,' '.join(sys.argv[5:]))
                sys.exit(r['exit'])
