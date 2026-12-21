from finish11 import *
import zipfile
from live import absent,pkg
bt=SDK/'build-tools/35.0.0'
app='org.example.tbcodec11'
def pack(ver):
    p=W/('client-'+ver)
    def run(*argv):return sp.check_output(list(map(str,argv)),cwd=p).decode('utf8','replace')
    xml=p/'AndroidManifest.xml'
    xml.write_text(f"""<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{app}">
    <uses-sdk android:minSdkVersion="34" android:targetSdkVersion="35"/>
    <application android:allowBackup="false" android:testOnly="true"/>
    <instrumentation android:name=".Verify11" android:targetPackage="{app}"/>
</manifest>""",encoding='utf8')
    run(bt/'aapt2.exe','link','-o','unsigned.apk','-I',AJ,'--manifest',xml)
    with zipfile.ZipFile(p/'unsigned.apk','a')as z:z.write(p/'classes.dex','classes.dex')
    run(bt/'zipalign.exe','4','unsigned.apk','aligned.apk')
    signer=['java.exe','-jar',bt/'lib/apksigner.jar']
    run(*signer,'sign','--ks',Path.home()/'.android/debug.keystore','--ks-key-alias','androiddebugkey','--ks-pass','pass:android','--key-pass','pass:android','--out','verify.apk','aligned.apk')
    sig=run(*signer,'verify','--verbose','--print-certs','verify.apk')
    assert 'df43145ddc60ad5a7915dd5d9c5cc2138523e8160893c7551cbcd10d283cac8a' in sig
    m=run(bt/'aapt2.exe','dump','xmltree','verify.apk','--file','AndroidManifest.xml')
    assert 'org.example.tbcodec11'in m and not re.search('E: (activity|service|provider|receiver|uses-permission|permission)',m)
    return p/'verify.apk'
def app_test(apk):
    digest=hashfile(apk)
    d=getstate();t=d.u;before=state(d)
    check(before['playing']==0 and before['displayCount']==1 and absent(t,app),'busy or duplicate')
    rec=dict(start=utc(),sha=digest,source=hashfile(apk.parent/'Verify11.java'),before=before)
    check('Success'in adb('-t',t,'install','-t','--user','0',apk,timeout=60),'install')
    def identity():
        d.verify()
        path=pkg(t,app)
        check(re.fullmatch(r'/data/app/[^/]+/[^/]+/base\.apk',path)and sh(t,'sha256sum '+shlex.quote(path)).split()[0]==digest,'test package identity')
    try:
        identity()
        output=sh(t,'am instrument -w -r --user 0 '+app+'/.Verify11',155)
        rec['lines']=output.splitlines()
        print(output[:2600],flush=True)
        rec['pass']='VERIFIED_APP'in output and 'INSTRUMENTATION_CODE: -1'in output
    finally:
        identity()
        check('Success'in adb('-t',t,'uninstall',app,timeout=45)and absent(t,app),'uninstall')
        after=state(d)
        rec.update(clean=True,after=after,end=utc())
        save('app-'+apk.parent.name,rec)
        print('cleanup OK unchanged:',[k for k in before if before[k]!=after[k]],flush=True)
    return rec['pass'] and all(before[k]==after[k]for k in ('services','faults','tombs','playing','volume','screenOn','hz'))
if __name__=='__main__':
    own()
    apk=pack(sys.argv[1])
    print('NO_PERMISSIONS',hashfile(apk),flush=True)
    with exclusive(): ok=app_test(apk)
    sys.exit(0 if ok else 1)
