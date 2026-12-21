"""Run only the Android RenderSurface gtests, with mock displays. No root or changes to system components."""
from live import *
from elf import elf
import hashlib,subprocess as sp
d=Pair();connected(d)
t=d.u
control=sys.argv[1:]==['control']
f=W/('libcompositionengine_test.control' if control else 'libcompositionengine_test')
e=elf(f)
expected=json.loads((W/('sf-control-id.json' if control else 'sf-test-id.json')).read_text())
check(e['sha256']==expected['sha256'] and e['buildId']==expected['buildId'],'test ELF')
check(sh(t,'id -u')=='2000','shell only')
rec=dict(start=utc(),sha256=e['sha256'],binaryBytes=f.stat().st_size,buildID=e['buildId'],before=d.gate(),service=sh(t,'pidof surfaceflinger; pidof android.hardware.composer.hwc3-service.drm'))
sub=sh(t,'mktemp -d /data/local/tmp/tu23-r6-test.XXXXXX')
check(re.fullmatch('/data/local/tmp/tu23-r6-test[.][a-zA-Z0-9]{6}',sub),'temp path')
remote=sub+'/libcompositionengine_test'
def run(filter,repeat=1):
    cmd='cd '+sub+' && TMPDIR='+sub+' ./libcompositionengine_test --gtest_color=no --gtest_filter='+shlex.quote(filter)+' --gtest_repeat='+str(repeat)
    result=sp.run([ADB,'-t',str(t),'shell',cmd],capture_output=True,timeout=80)
    data=(result.stdout+result.stderr).decode('utf8','replace').replace('\r','')
    log=re.sub(r'0x[a-fA-F0-9]{9,}','[address]',data.replace(sub,'[test]'))
    rec['run']=dict(rc=result.returncode,filter=filter,repeat=repeat,lines=log.splitlines())
    print(log[:460],log[-650:]if len(log)>460 else '',flush=True)
    if control:
        check(result.returncode==1 and 'gpuVirtualDisplayKeepsHighPrecisionRgb' in log and '[  FAILED  ]' in log,'unpatched regression did not reproduce')
        rec['expectedFailure']=True
    else:
        check(result.returncode==0 and log.count('[  PASSED  ]')==repeat and '[  FAILED  ]'not in log,'test failed')
try:
    print('push',f.stat().st_size,flush=True)
    adb('-t',t,'push',f,remote,timeout=150)
    d.verify()
    check(sh(t,'sha256sum '+remote).split()[0]==e['sha256'],'transfer mismatch')
    sh(t,'chmod 700 '+remote)
    run('RenderSurfaceTest.gpuVirtualDisplayKeepsHighPrecisionRgb' if control else '*',1)
finally:
    d.verify()
    sh(t,'rm -f '+remote+' && rmdir '+sub)
    rec['removed']=sh(t,'test ! -e '+sub+' && echo removed')=='removed'
    rec['after']=d.gate()
    rec['sameServices']=sh(t,'pidof surfaceflinger; pidof android.hardware.composer.hwc3-service.drm')==rec['service']
    dest=OUT/('sf-gtest-'+str(time.time_ns())+'.json')
    write(dest,rec)
    print('removed',rec['removed'],'unchanged',rec['sameServices'],dest.name,flush=True)
