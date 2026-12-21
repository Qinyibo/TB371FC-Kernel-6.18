from verify03 import *
E=R.parent
import zipfile as zf,stat,time,os
final=R/'finalscan-1797825302236095000.json'
s=verify(final)
def dump(d):return (json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode('utf8')
def clean(d):
    result={k:v for k,v in d.items()if k not in ['gate','before','after','bootTag','services','service','luna']}
    for r in result.get('runs',[]):
        r.pop('pid',None)
        if 'syntheticLayer'in r:r['syntheticLayer']=[x for x in r['syntheticLayer'] if not re.search(r'0x[0-9a-f]{9,}',x)]
    return result
log=read(sorted(R.glob('baseline-end-*.json'))[-1])
start=read(R/'baseline.json')
ck=read(sorted(R.glob('readback-*.json'))[-1])
for k in ['partitions','config','tcpm','serviceCount','missing','build','slot']:assert log[k]==start[k]
assert log['gate']['dual'] and not log['missing'] and log['serviceCount']==17 and log['gate']['bootTag']==start['gate']['bootTag']
assert ck['media']=='streamVolume:1' and ck['rotation']=='1' and ck['packagesRemoved']
assert not log['gate']['screenOn'] and not log['gate']['playing']
base=list(log['partitions'].values())
manifest=dict(platform=log['build'][:3],slot=log['slot'][:4],activeBase=log['partitions'],currentDevice='ROLE03B PHOTO25 MEDIA32',reviewedAt=log['end'],systemUnchanged=True,physicalScanout='AB24 SDR',deployed=False,passedServices=17,drivers=s['elf'],images=[],integratedTestsPending=True,rollback={'boot_a':'live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img','vendor_a':'native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img','system_a':'read only'})
dest=out/'TB371FC-HDR-TU03.zip'
checks=[]
def put(name,p):
    src=p.read_bytes() if isinstance(p,Path)else p
    assert name not in names and '..' not in name and not name.startswith('/')
    names.add(name)
    if name.endswith(('.md','.log','.py','.cpp','.json','.patch','.sh','.java','.c')):
        assert not any(t in src for t in [b'Administrator',b'bootTag',b'192.168.',b'BEGIN PRIVATE KEY',b'/data/app/~~',b'\\\\Users\\\\']),name
    checks.append(hashlib.sha256(src).hexdigest()+'  '+name+'\n')
    z.writestr(name,src,compress_type=zf.ZIP_STORED if name.endswith(('.img','.apk','.zip'))else zf.ZIP_DEFLATED)
names=set()
with ZipFile(dest,'w')as z:
    put('README.md',W/'tu03-notes.md')
    for label,v,prior,h in [('TU03','vendor-tu03','PHOTO25','67f179d5172b322f5aa762ae6ae416bb12aaac6b36125bf2f591a8ccc039a7ba'),('TU03-HWC01','vendor-tu03-hwc','TU03','2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519')]:
        folder=R/v
        img,=folder.glob('vendor-*.img')
        assert sha(img)==h and img.stat().st_size==110546944 and (folder/'SHA256SUMS').read_text().strip()==h+'  '+img.name
        assert 'entries 696 bad labels 0 diffs 1' in (folder/'vendor-tree.log').read_text()
        manifest['images'].append(dict(label=label,file='images/'+img.name,bytes=img.stat().st_size,sha256=h,parent=prior,flashed=False))
        put('images/'+img.name,img)
        put('evidence/'+label+'-inventory.log',folder/'vendor-tree.log')
        put('pack/vendor-'+label+'.sh',W/('vendor-'+label+'.sh'))
    with ZipFile(out/'ACK-6.18.65-HDR-candidates.zip')as k:
        assert k.testzip()==None
        for fname in k.namelist():
            if fname=='SHA256SUMS':continue
            b=k.read(fname)
            if fname.endswith('.img'):
                info=json.loads(k.read(fname.split('/')[0]+'/manifest.json'))
                assert info['sha256']==hashlib.sha256(b).hexdigest() and info['bytes']==len(b)
                manifest['images'].append(dict(label=fname.split('/')[0],file='kernel/'+fname,bytes=len(b),sha256=info['sha256'],parent='ROLE03B',flashed=False))
            put('kernel/'+fname,b)
    with ZipFile(out/'HDR-Display-R6.zip')as arc:
        assert arc.testzip()==None
        for name in arc.namelist():
            if name.startswith(('evidence/tests/','evidence/build/','binaries/','licenses/','patches/','tests/source/','tests/CompositionEngine/')) or name in ['evidence/hwc-abi.json','evidence/sf-abi.json','evidence/panel.json','evidence/tests/hwc-selection.log','evidence/consumer-format.json','evidence/native-window-roundtrip.json']:
                put('display/'+name,arc.read(name))
    for name,path in [('mesa/0001-static-drirc.patch','mesa-drirc.patch'),('mesa/0002-isa-order.patch','isa-order.patch'),('mesa/0003-turnip-p010.patch','driver.patch'),('soong/0001-package-bitness.patch','soong.patch')]:
        put('patches/'+name,W/path)
        q=R/'patches'/name;q.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(W/path,q)
        assert sha(q)==sha(W/path)
    put('turnip/lib64/hw/vulkan.freedreno.so',W/'tu03.so')
    put('pack/vendor-tree.py',E/'build-01a291a2-r2/vendor-tree.py')
    put('tests/video4.apk',H/'video4.apk')
    put('tests/video4-source.zip',H/'video4-source.zip')
    for which,tag in [('tu03','TU03'),('mix03','TU03-mixed'),('finalscan','DisplayProbe')]:
        apk=W/'apk'/which/'instrument.apk'
        with ZipFile(apk)as a:
            assert not a.testzip() and a.read('assets/driver/vulkan.freedreno.so')==(W/'tu03.so').read_bytes()
            assert a.read('lib/arm64-v8a/libcolor.so')==(W/('mixed' if which=='mix03' else 'probe')/'libcolor.so').read_bytes()
            if which=='finalscan':assert a.read('lib/arm64-v8a/libsinktest.so')==(W/'scan/libsinktest.so').read_bytes()
        put('tests/'+tag+'.apk',apk)
    put('tests/pixels.py',W/'pixels.py')
    for p in (W/'probe').iterdir():
        if p.suffix in ('.c','.comp','.java','.sh','.xml'):put('tests/source/'+p.name,p)
    put('tests/source/mixed-filter.patch',W/'mixed/change.patch')
    put('tests/source/levels.json',W/'probe/media/levels.json')
    for p in [main,mixed,control,final,R/'plane02-1797824408065393100.json']:
        put('evidence/'+p.name,dump(clean(read(p))))
    for name in ['ir3test01.log','order01.log','tu03.log','order02.log','tu03repeat.log','sdk01.log','archtest02.log','tu03-verified.json','tu02-gpu-cases.json']:
        put('evidence/'+name.replace('tu02-gpu-cases','reference-gpu-cases'),R/name)
    put('evidence/rgba.bin',R/read(main)['runs'][11]['pixels'])
    put('evidence/physical.json',dump(clean(ck)))
    put('evidence/source.json',OLD/'source-verified.json')
    put('manifest.json',dump(manifest))
    z.writestr('SHA256SUMS',''.join(checks))
with ZipFile(dest) as z:
    assert len(names)==len(z.namelist())-1 and not z.testzip()
    for row in z.read('SHA256SUMS').decode().splitlines():
        digest,name=row.split('  ',1)
        assert hashlib.sha256(z.read(name)).hexdigest()==digest,name
meta=dict(zip=dest.name,sha256=sha(dest),bytes=dest.stat().st_size,files=len(checks),manifest=manifest)
save(R/'release-TU03.json',meta)
(out/'TB371FC-HDR-TU03.sha256').write_text(sha(dest)+'  '+dest.name+'\n',newline='\n')
print('FINAL_VERIFIED',len(names),sha(dest),dest.stat().st_size)
