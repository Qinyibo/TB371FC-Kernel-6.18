"""Check for names of the removed HIDL service in regular vendor binaries and VNDK."""
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path
from build import ROOT, H, L, cat, check, digest, erofs, sha

def scan(img, directory):
    listing = erofs('dump','--ls','--path=/'+directory,img).decode()
    for kind,name in re.findall(r'^\s*\d+\s+([12])\s+(\S+)$',listing,re.M):
        if name in ('.','..','modules','firmware'):
            continue
        path = directory+'/'+name
        if kind=='2':
            yield from scan(img,path)
        elif 'bin' in directory.split('/') or name.endswith('.so'):
            yield path

def uses_scheduler(data):
    return b'schedulerservice' in data or b'ISchedulingPolicyService' in data

def main():
    vendor = L/'v3/vendor-ufs.raw'
    check(digest(vendor)=='86c55471485775d8957a97780a1cc33ea883ab39cb21928e80771133a468222c','vendor')
    out = ROOT/'out/c17-m3'
    candidate = out/'vendor.img'
    summary = {}
    for directory in ('bin','lib','lib64','tb371fc-c2-v4l2'):
        paths = sorted(scan(vendor,directory))
        check(paths==sorted(scan(candidate,directory)),directory)
        hits = []
        for path in paths:
            data = cat(candidate,path)
            if uses_scheduler(data):
                hits.append(path)
        summary[directory] = dict(scanned=len(paths),hits=hits)
    apex = cat(out/'system.img','system/apex/com.android.vndk.v30.apex')
    check(sha(apex).hexdigest()=='f3c03c5cdfb8a1c1d92768dfc87d3526fa229fc4904a984da79ead97b3b7f6bd','VNDK')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work/'vndk.apex').write_bytes(apex)
        with zipfile.ZipFile(work/'vndk.apex') as z:
            z.extract('apex_payload.img',work)
        for lib in ('lib','lib64'):
            cmd = [H/'e2fs-build/debugfs/debugfs','-R']
            def debugfs(action):
                return subprocess.check_output(cmd+[action,work/'apex_payload.img'],stderr=subprocess.DEVNULL)
            names = [row.split('/')[5] for row in debugfs('ls -p /'+lib).decode().splitlines()
                     if row.startswith('/') and '.so/' in row]
            hits = []
            for name in names:
                data = debugfs('cat /'+lib+'/'+name)
                check(data.startswith(b'\x7fELF'),name)
                if uses_scheduler(data):
                    hits.append(name)
            summary['vndk30/'+lib] = dict(scanned=len(names),hits=hits)
    print(summary)
    (out/'scheduler.json').write_text(json.dumps(summary,indent=2)+'\n')
    for key,row in summary.items():
        expected = ['android.frameworks.schedulerservice@1.0.so'] if key.startswith('vndk30/') else []
        check(row['hits']==expected and row['scanned']>0,key)

if __name__=='__main__':
    main()
