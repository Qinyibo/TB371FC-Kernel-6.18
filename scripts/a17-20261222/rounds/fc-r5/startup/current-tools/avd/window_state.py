"""Public dimensions and display policy only. No device identifiers, payloads, app labels or setting changes."""
import re,sys,json,time
from pathlib import Path
def select(shell):
    prop=['ro.build.version.release','ro.build.version.sdk','ro.build.version.sdk_full','ro.build.version.codename','ro.build.version.preview_sdk','ro.build.id','ro.product.cpu.abi']
    built=shell(';'.join('getprop '+n for n in prop)).splitlines()
    display=shell('wm size;wm density;wm get-ignore-orientation-request -d 0;wm get-display-windowing-mode -d 0;wm fixed-to-user-rotation;getconf PAGE_SIZE').splitlines()
    ready=shell("dumpsys display |sed -n 's/^ *mCurrentOrientation=//p'").splitlines()
    style=shell("wm get-letterbox-style | grep -iE '^Aspect ratio:|^Default min aspect ratio|^Is using split screen aspect ratio|^Is using display aspect ratio|^Is the user aspect ratio settings enabled:|^Is the fullscreen option in user aspect ratio settings' || :").splitlines()
    return dict(build=dict(zip(prop,built)),metrics=display,orientation=ready,policy=style)
def application(shell,pkg):
    assert re.fullmatch(r'[A-Za-z0-9._]+',pkg)
    s=shell("dumpsys activity -p "+pkg+r""" activities | grep -E '^ +(areBoundsLetterboxed|isLetterboxRunning|letterboxReason|letterboxHorizontalPositionMultiplier|requestedOrientation)=' | sed 's/^ *//' | head -8""")
    return [t for t in s.splitlines() if re.fullmatch(r'[A-Za-z]+=[0-9A-Za-z_.-]+',t)]
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from pad import Pair,sh,write,check,R
    d=Pair()
    a=select(lambda x:sh(d.u,x))
    b=select(lambda x:sh(d.w,x))
    check(a==b and a['build']['ro.product.cpu.abi']=='arm64-v8a' and a['build']['ro.build.version.sdk_full']=='37.2','different policy or SDK')
    a['retainedApp']=application(lambda x:sh(d.u,x),'com.luna.music')
    a['coldTrial']=False
    a['gate']=d.gate()
    d.verify()
    name='physical-display-'+str(int(time.time()))+'.json'
    write(R/'startup'/name,a);print(name,json.dumps(a))
