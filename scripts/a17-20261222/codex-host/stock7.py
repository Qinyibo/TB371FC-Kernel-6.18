"""Run the original 4K probe against the installed system driver. No driver APK or instrumentation."""
from site7 import *
import live
from live import screen,installed,foreground,until,absent,VIDEO,INST,ORIGINAL
def setup(boot,vendor):
    d=inspect(boot,vendor)
    check(root(d.u,'sha256sum '+VKL).split()[0]==VK3,'TU03 missing')
    check(absent(d.u,VIDEO) and absent(d.u,INST),'another test')
    live.BASE={'gate':d.gate()}
    return d
def drm(t):
    return root(t,r"""grep -E '^plane\[|^crtc\[|^connector\[|^[[:space:]]*(format=|crtc=|crtc-pos=|active=|mode: |color-encoding=|color-range=|bpc=|colorspace=|HDR_OUTPUT_METADATA=|dspp\[|lm\[)' /sys/kernel/debug/dri/0/state|cut -c1-105""").splitlines()
def run_one(d,code,rec):
    t=d.u
    check(re.fullmatch('[078][0-3]',code) and foreground(t,VIDEO),'foreground/route')
    prev=sh(t,'pidof '+VIDEO+' || :')
    epoch=sh(t,'date +%s.%N')
    out=sh(t,'am start -W -S --user 0 -n '+VIDEO+'/org.example.tbvideo.VideoTest --ei route '+code[0]+' --ei clip '+code[1])
    check('Status: ok'in out and 'LaunchState: COLD'in out,'not cold')
    pid=sh(t,'pidof '+VIDEO)
    check(pid.isdigit() and pid!=prev,'process')
    case=dict(code=code,pid=pid,time=utc(),cold=True)
    rec['runs'].append(case)
    def read():
        lines=sh(t,'logcat -b main -d --pid='+pid+' -T '+epoch+' -v raw -s VideoRoute:I').splitlines()
        case['lines']=lines
        return any(x.startswith(('ERROR','FINISHED'))for x in lines) or sh(t,'pidof '+VIDEO+' || :')!=pid
    until(read,24,'test completion')
    lines=case['lines']
    check('FINISHED'in lines and not any('ERROR'in s for s in lines),'failed decode')
    case['pipeline']=sh(t,"dumpsys gfxinfo "+VIDEO+" |grep -E '^[[:space:]]*Pipeline=' |head -1")
    case['vendorLibrary']=root(t,'grep -cF /vendor/lib64/hw/vulkan.freedreno.so /proc/'+pid+'/maps || :')
    case['kms']=drm(t)
    check('Vulkan' in case['pipeline']and int(case['vendorLibrary'])>0 and absent(t,INST),'not system Vulkan')
    check(any('DRAIN inputs=12 pictures=12 eos=true'in s for s in lines),'EOS')
    copies=[s for s in lines if s.startswith('MAGENTA')]
    check(len(copies)==(2 if code[0]=='0'else 3),'missing readback')
    for c in copies:
        check(all(q in c for q in ('status=0 kept=0 zero=0','opaque=8192','descents=0','total=8192')) and int(re.search(r'distinct=(\d+)',c)[1])>=2,'bad copy '+code)
    if code[0]!='0':
        check(any('features=0x8ff001 sampled=1' in s for s in lines if s.startswith('VK_AHB')),'sampled feature')
        check(any(s.startswith('END_ID stable=true')for s in lines),'buffer replaced')
    if code in ('70','71','72'):check(any('LUMA matches=64/64'in s and 'lowBitsNonzero=0'in s and 'maxDiff=0'in s for s in lines),'bad source luma')
    check(pid==sh(t,'pidof '+VIDEO) and foreground(t,VIDEO),'renderer or foreground changed')
    log('system',code,pid,case['pipeline'],len(copies),copies[0].split('opaque=')[-1],[k.strip().split()[0]for k in case['kms']if 'format='in k])
def test(boot,vendor,seq):
    d=setup(boot,vendor)
    apk=R/'hdr23/video4.apk'
    with zipfile.ZipFile(apk)as z:check([s for s in z.namelist()if s.endswith('.so')]==['lib/arm64-v8a/libproperties.so'],'unexpected native dependency')
    rec={'boot':boot,'vendor':vendor,'systemDriver':VK3,'video':ORIGINAL,'runs':[],'begin':utc()}
    path=PROOF/('stock-'+boot+'-'+vendor+'-'+str(time.time_ns())+'.json')
    try:
        with screen(d,rec),installed(d,VIDEO,apk,ORIGINAL,rec):
            for c in seq:run_one(d,c,rec)
        rec['passed']=True
    finally:
        d.verify();rec['removedAll']=absent(d.u,VIDEO) and absent(d.u,INST);rec['end']=utc()
        write(path,rec);log('probe evidence',path.name,'removed',rec['removedAll'])
if __name__=='__main__':test(sys.argv[1],sys.argv[2],sys.argv[3:])
