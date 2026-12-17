"""Run the pinned libvintf against candidate XML on a TB371FC via unprivileged adb."""
from pathlib import Path
import argparse, json, re, subprocess, tempfile, zipfile, io
from build import ROOT, H, K, L, cat, erofs, check, sha, digest
from audit_apex import entries

NDK = H/'ndk-r27d/android-ndk-r27d/toolchains/llvm/prebuilt/darwin-x86_64/bin'
ADB = K/'artifacts/2026-11-29/platform-tools/platform-tools/adb'
LIB = '82fc5b8e1768e0f36ad80af61ac230d7198486c95036bdbc13ca681037a83825'

def prepare(imgs, work, jni_only):
    bundle = work/'payload'
    bundle.mkdir()
    xml = {}
    for part,img in imgs.items():
        prefix = 'system/' if part=='system' else ''
        for rel in ('etc/vintf','etc/vintf/manifest'):
            for name in entries(img,prefix+rel):
                if name=='manifest':
                    continue
                check(re.fullmatch(r'[A-Za-z0-9_.@+-]+\.xml',name),name)
                path = part+'/'+rel+'/'+name
                data = cat(img,prefix+rel+'/'+name)
                dest = bundle/'candidate'/path
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
                xml[path] = sha(data).hexdigest()
    lib = cat(imgs['system'],'system/lib64/libvintf.so')
    check(sha(lib).hexdigest()==LIB,'C17 ABI lock')
    (bundle/'libvintf.so').write_bytes(lib)
    (work/'libc++.so').write_bytes(cat(imgs['system'],'system/lib64/libc++.so'))
    with zipfile.ZipFile(io.BytesIO(cat(imgs['system'],'system/apex/com.android.runtime.apex'))) as z:
        z.extract('apex_payload.img',work)
    for name in ('libc.so','libdl.so'):
        (work/name).write_bytes(cat(work/'apex_payload.img','lib64/bionic/'+name))
    calls = {}
    for location,expected,mask in [
        ('system/lib64/libvintf_jni.so','9e4988b23112ae8bb0f022c73af5fbffdc9b72602734e1dd8a6dec6e46083cb0',-6),
        ('system/bin/vintf','d63447ce5ed30e2a257217d652a6544a7c8c52a5857ba045746245d16e050e06',-2)]:
        data = cat(imgs['system'],location)
        check(sha(data).hexdigest()==expected,location)
        (work/'caller').write_bytes(data)
        code = subprocess.check_output([NDK/'llvm-objdump','-d',work/'caller'],text=True).splitlines()
        sites = [i for i,l in enumerate(code) if re.search(r'\bbl\s+.*VintfObject18checkCompatibility.*@plt>',l)]
        check(len(sites)==1 and any(('w2, #-'+hex(-mask)+' ') in l for l in code[sites[0]-2:sites[0]]),location)
        calls[location]=dict(sha256=expected,flags=mask)
    binary = bundle/'check'
    subprocess.run([NDK/'aarch64-linux-android30-clang++','-std=c++17','-O2','-fno-rtti','-fno-exceptions',
                    *(['-DC17_JNI_ONLY'] if jni_only else []),'-nostdlib','-pie','-Wl,-e,_start','-Wl,--dynamic-linker,/system/bin/linker64',
                    ROOT/'check_candidate.cpp','-L'+str(work),'-lc++','-lc','-ldl','-o',binary],check=True)
    return bundle,dict(xml=xml,callers=calls,libvintf=LIB,helper=digest(binary),source=digest(ROOT/'check_candidate.cpp'))

def run(out,serial,jni_only=False):
    stem = "vintf-jni" if jni_only else "vintf-device"
    images = {k:Path(v) for k,v in json.loads((out/'stage.json').read_text())['images'].items()}
    check(re.fullmatch('[a-zA-Z0-9]+',serial) and serial+' ' in (L/'identity').read_text(),'baseline identity')
    adb = [ADB,'-s',serial]
    def shell(command):
        return subprocess.check_output(adb+['shell',command],text=True,timeout=30).strip()
    identity = shell('getprop ro.hardware; getprop ro.boot.slot_suffix; uname -r; id -u').splitlines()
    check(identity[:3]==['tb371fc','_a','6.18.65-tb371fc-android16-firststage+'] and identity[3] in ('0','2000'),'unexpected device')
    with tempfile.TemporaryDirectory() as tmp:
        bundle,report = prepare(images,Path(tmp),jni_only)
        report['runtime'] = identity
        root = shell('mktemp -d /data/local/tmp/c17-vintf.XXXXXXXX')
        check(re.fullmatch('/data/local/tmp/c17-vintf[.][a-zA-Z0-9]{8}',root),'temp dir')
        try:
            subprocess.run(adb+['push',bundle,root+'/'],check=True,timeout=45)
            if identity[3]=='0':
                shell('chown -R 2000:2000 '+root)
            p = subprocess.run(adb+['shell','cd '+root+'/payload && chmod 700 check && ./check'],
                               capture_output=True,text=True,timeout=60)
            log = p.stdout+p.stderr
            (out/(stem+'.log')).write_text(log)
            print(log[-1400:])
            report['probe_uid'] = re.findall(r'^probe_uid=(\d+)',log,re.M)
            report['exit'] = p.returncode
            report['status'] = re.findall(r'^(manifest_status|runtime_status|all_flags_status|jni_status)=(-?\d+)',log,re.M)
            report['read_paths'] = sorted(set(re.findall(r'^FS 0 (/.+\.xml)$',log,re.M)))
        finally:
            shell('find '+root+' -depth -delete')
            check(shell('test ! -e '+root+' && echo cleaned')=='cleaned','cleanup')
            report['cleaned'] = True
        (out/(stem+'.json')).write_text(json.dumps(report,indent=2)+'\n')
        check(set('/'+p for p in report['xml']).issubset(report['read_paths']),'incomplete candidate XML coverage')
        if jni_only:
            check(report['probe_uid']==['2000'] and p.returncode==0 and report['status']==[('jni_status','0')],'JNI VINTF failed')
            return
        check(report['probe_uid']==['2000'] and p.returncode==0 and report['status']==[('manifest_status','0'),('runtime_status','0'),('all_flags_status','0')],'VINTF failed')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--serial',required=True)
    ap.add_argument('--jni-only',action='store_true')
    args=ap.parse_args()
    run(ROOT/'out/c17-m4',args.serial,args.jni_only)
