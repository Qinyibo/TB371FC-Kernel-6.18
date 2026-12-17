"""Validate the installed factory APEX payloads and C17 boot classpaths locally."""
from pathlib import Path
import io, json, re, struct, subprocess, sys, tempfile, zipfile
from build import ROOT, H, sha, check, erofs, cat

def entries(img,path):
    return re.findall(r'^\s*\d+\s+[127]\s+([^\s.][^\s]*)$',erofs('dump','--ls','--path=/'+path,img).decode(),re.M)

def varint(data,i):
    value = 0
    for shift in range(0,70,7):
        b = data[i]
        i += 1
        value |= (b&127)<<shift
        if b<128:
            return value,i
    raise ValueError('bad protobuf integer')

def fields(data):
    i = 0
    while i<len(data):
        key,i = varint(data,i)
        v,i = varint(data,i)
        if key&7==2:
            check(i+v<=len(data),'truncated protobuf')
            v,i = data[i:i+v],i+v
        else:
            check(key&7==0,'unexpected wire type')
        yield key>>3,v

def verify(data,tmp):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        check(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,'zip')
        meta = dict(fields(z.read('apex_manifest.pb')))
        name = meta[1].decode()
        payload = z.read('apex_payload.img')
        key = z.read('apex_pubkey')
    check(payload[-64:-60]==b'AVBf',name)
    start = struct.unpack_from('>Q',payload,len(payload)-44)[0]
    check(payload[start:start+4]==b'AVB0',name)
    auth = struct.unpack_from('>Q',payload,start+12)[0]
    offset,size = struct.unpack_from('>QQ',payload,start+64)
    offset += start+256+auth
    check(size>0 and key==payload[offset:offset+size],name+' embedded key')
    img = tmp/'apex_payload.img'
    img.write_bytes(payload)
    p = subprocess.run([sys.executable,H/'avbtool.py','verify_image','--image',img],
                       text=True,capture_output=True)
    check(p.returncode==0 and 'Successfully verified' in p.stdout and 'hashtree' in p.stdout,
          name+p.stdout+p.stderr)
    fs = 'erofs' if payload[1024:1028]==bytes.fromhex('e2e1f5e0') else 'ext4'
    check(fs=='erofs' or payload[1080:1082]==b'\x53\xef',name+' fs')
    def read(path):
        if fs=='erofs':
            return cat(img,path)
        return subprocess.check_output([H/'e2fs-build/debugfs/debugfs','-R','cat /'+path,img],stderr=subprocess.DEVNULL)
    embedded = dict(fields(read('apex_manifest.pb')))
    check((embedded[1],embedded[2])==(meta[1],meta[2]),name+' inner manifest')
    return name,dict(version=meta[2],fs=fs,sha256=sha(data).hexdigest(),key=sha(key).hexdigest()),read

def main(out):
    imgs = {k:Path(v) for k,v in json.loads((out/'stage.json').read_text())['images'].items()}
    report = {'apex':{},'classpath':{},'jars':{}}
    paths = set()
    for conf in ('bootclasspath','systemserverclasspath'):
        pb = cat(imgs['system'],'system/etc/classpaths/'+conf+'.pb')
        rows = []
        for key,entry in fields(pb):
            if key!=1:
                continue
            row = dict(fields(entry))
            path = row[1].decode()
            paths.add(path)
            rows.append([path,row[2]])
        check(rows,conf)
        report['classpath'][conf] = rows
    def jar(path,data):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            check(z.testzip() is None,path)
            report['jars'][path] = dict(sha256=sha(data).hexdigest(),dex=sum(n.endswith('.dex') for n in z.namelist()))
    for path in sorted(paths):
        if path.startswith('/system/'):
            jar(path,cat(imgs['system'],path[1:]))
    with tempfile.TemporaryDirectory() as work:
        for part,prefix in [('system','system/apex'),('system_ext','apex'),('product','apex'),('vendor','apex')]:
            if part=='vendor' and 'apex' not in entries(imgs[part],''):
                continue
            for item in entries(imgs[part],prefix):
                check(item.endswith('.apex'),item)
                path = prefix+'/'+item
                name,row,read = verify(cat(imgs[part],path),Path(work))
                check(name not in report['apex'],name)
                report['apex'][name] = dict(row,partition=part,path=path)
                for target in paths:
                    if target.startswith('/apex/'+name+'/'):
                        jar(target,read(target.split('/',3)[3]))
                print(name,flush=True)
    check(paths==set(report['jars']),str(paths-set(report['jars'])))
    check(report['apex']['com.android.vndk.v30']['version']==1,'vndk')
    (out/'apex.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('verified',len(report['apex']),len(paths))

if __name__=='__main__':
    main(ROOT/'out/c17-m3')
