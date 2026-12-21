"""Build and verify a test-only instrumentation APK. The original video APK stays untouched."""
from pathlib import Path
import hashlib, re, subprocess as sp, struct, sys, zipfile, json
here=Path(__file__).resolve().parent
sdk=Path('E:/android-sdk')
android=sdk/'platforms/android-35/android.jar'
bt=sdk/'build-tools/35.0.0'
probe=here/(sys.argv[3] if len(sys.argv)>3 and sys.argv[3] in ('scan','mixed') else 'probe')
cert='df43145ddc60ad5a7915dd5d9c5cc2138523e8160893c7551cbcd10d283cac8a'
def run(*argv):
    return sp.check_output(argv,cwd=here).decode('utf8','replace')
def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def build(name,lib):
    assert re.fullmatch('[a-z0-9_-]+',name)
    out=here/'apk'/name
    out.mkdir(exist_ok=False,parents=True)
    classes=out/'classes'
    classes.mkdir()
    run('javac.exe','-encoding','UTF-8','--release','8','-classpath',android,'-d',classes,*probe.glob('*.java'))
    run('java.exe','-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--min-api','34','--lib',android,'--output',out,*classes.rglob('*.class'))
    apk=out/'instrument.apk'
    raw=out/'unsigned.apk'
    aligned=out/'aligned.apk'
    run(bt/'aapt2.exe','link','-o',raw,'-I',android,'--manifest',probe/'AndroidManifest.xml')
    entries={'assets/driver/vulkan.freedreno.so':lib, 'classes.dex':out/'classes.dex'}
    if (probe/'libcolor.so').exists():
        entries['lib/arm64-v8a/libcolor.so']=probe/'libcolor.so'
    if (probe/'libsinktest.so').exists():
        entries['lib/arm64-v8a/libsinktest.so']=probe/'libsinktest.so'
    for video in (probe/'media').glob('*.mp4'):
        if video.name.startswith('one') and video.name not in ('one709gray.mp4','onePQgray.mp4','oneHLGgray.mp4','one2020gray.mp4'):continue
        entries['assets/'+video.name]=video
    with zipfile.ZipFile(raw,'a') as z:
        for dst,f in entries.items(): z.write(f,dst,compress_type=zipfile.ZIP_STORED)
    run(bt/'zipalign.exe','-P','16','4',raw,aligned)
    signer=['java.exe','-jar',bt/'lib/apksigner.jar']
    run(*signer,'sign','--ks',Path.home()/'.android/debug.keystore','--ks-key-alias','androiddebugkey',
        '--v2-signing-enabled','true','--v3-signing-enabled','false',
        '--ks-pass','pass:android','--key-pass','pass:android','--out',apk,aligned)
    run(bt/'zipalign.exe','-c','-P','16','4',apk)
    sig=run(*signer,'verify','--verbose','--print-certs',apk)
    assert 'certificate SHA-256 digest: '+cert in sig and 'v2 scheme (APK Signature Scheme v2): true' in sig
    manifest=run(bt/'aapt2.exe','dump','xmltree',apk,'--file','AndroidManifest.xml')
    assert not re.search('E: (service|provider|receiver|uses-permission|permission)',manifest)
    assert 'org.example.tucheck.r6' in manifest
    if probe.name=='scan':
        assert manifest.count('E: activity (')==1 and 'HdrWindow' in manifest
    else:
        assert 'org.example.tbvideo.r5' in manifest and 'E: activity (' not in manifest
    with zipfile.ZipFile(apk) as z:
        data=apk.read_bytes()
        offsets={}
        for dst,f in entries.items():
            assert z.read(dst)==f.read_bytes()
            info=z.getinfo(dst)
            off=info.header_offset
            start=off+30+sum(struct.unpack_from('<HH',data,off+26))
            if dst.endswith('.so'):
                assert info.compress_type==0 and start%16384==0, (dst,start)
                offsets[dst]=start
    manifest=dict(name=name,apk=digest(apk),driver=digest(lib),size=lib.stat().st_size,sections=offsets,
                  dex=digest(out/'classes.dex'),cert=cert,permissions=[])
    (out/'checked.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(manifest)
if __name__=='__main__':build(sys.argv[1],Path(sys.argv[2]).resolve())
