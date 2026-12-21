from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import re,sys,hashlib,struct,json,shutil
W=Path(__file__).parent
R=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
E=Path('<PROJECT_ROOT>')
OUT=W.parent/'outputs'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_text(encoding='utf8'))
def j(obj):return (json.dumps(obj,indent=2,ensure_ascii=False)+'\n').encode()
def filtered(d):
    x={k:v for k,v in d.items() if k not in ['gate','before','after','service','bootTag','adbd','luna']}
    for a in x.get('runs',[]):
        a.pop('pid',None)
        if 'syntheticLayer'in a:a['syntheticLayer']=[s for s in a['syntheticLayer']if not re.search(r'0x[0-9a-fA-F]{9,}',s)]
    return x
files={}
def save(path,src):
    if isinstance(src,Path):
        assert src.is_file(),str(src)
    files[path]=src
for component,base,cand,trial,repeat,rev in [('sf','surfaceflinger.base','surfaceflinger.sf01','sf10bit01','sfrepeat01','sfreverse01'),('hwc','composer.reference','composer.hdr','hwctarget03','hwcrepeat01','hwcreverse01')]:
    meta=read(R/(component+'-abi.json'))
    assert not meta['missing'] and not meta['newImports'] and meta['matchingControl']
    assert meta['installed']['sha256']==sha(W/base)==meta['control']['sha256']
    assert meta['candidate']['sha256']==sha(W/cand)
    for tag,ref in [(trial,cand),(repeat,cand),(rev,base)]:
        log=(R/(tag+'.log')).read_text()
        assert sha(W/ref) in log and 'RESTORED=1 BUILD_RC=0' in log
        save('evidence/build/'+tag+'.log',log.encode())
    save('evidence/'+component+'-abi.json',R/(component+'-abi.json'))
    save('binaries/'+('surfaceflinger'if component=='sf'else'android.hardware.composer.hwc3-service.drm'),W/cand)
for name,filename in [('hwc-photo25-base.patch','hwc-original.patch'),('hwc-client-target.patch','target.patch'),('surfaceflinger-gpu-sink.patch','sf.patch')]:
    assert sha(W/filename)==sha(R/filename)
    save('patches/'+name,W/filename)
save('patches/hwc-preparation-note.txt','The PHOTO25 source baseline already contains hwc-photo25-base.patch. Apply it only to the matching clean QPR2 external/drm_hwcomposer checkout. Do not apply it twice. The installed init RC, VINTF and task profiles are retained, not replaced.\n'.encode())
fw=read(R/'hdr-flow.json')
assert len(fw['physical'])==5 and len(fw['virtual'])==8
assert all(i['samples'][1]['maxAbsDiff']*1023<1.0 for i in fw['content'])
assert len(fw['planes'])==8
assert all('AB30=0' in s for s in fw['planes'])
save('evidence/hdr-flow.json',j(fw))
for src,dst in [('window02-1797822179233707100.json','consumer-format'),('sink02-1797823062639005200.json','native-window-roundtrip'),('native01-1797824058933928100.json','native-resolution'),('plane02-1797824408065393100.json','direct-layers'),('hdr01-1797821638369071500.json','source-precision')]:
    dt=read(R/src)
    assert dt['removed'] and dt['after']['dual'] and dt['endLevel']==1 and not dt['after']['screenOn']
    assert all('HDR_END' in case['lines'] for case in dt['runs'])
    if dst in ('direct-layers','native-resolution'):
        assert all(r['restoredOnlyInternal'] and 'hdrOutputType=SDR'in r['sf'] and ('AB24' in ''.join(r['scanout'])) for r in dt['runs'])
        assert all(all('AB24' in s for s in r['scanout']if 'format='in s)for r in dt['runs'])
    if dst=='direct-layers':
        assert len(dt['runs'])==9 and all(any('DIRECT committed=true' in s for s in r['lines']) and any('HdrPlaneCheck'in a for a in r['syntheticLayer'])for r in dt['runs'])
        assert dt['meta']['apk']==sha(W/'apk/plane02/instrument.apk')
    save('evidence/'+dst+'.json',j(filtered(dt)))
gt=[]
for f in sorted(R.glob('sf-gtest-*.json')):
    d=read(f)
    assert d['removed'] and d['sameServices']
    text='\n'.join(d['run']['lines'])
    is_control=d.get('expectedFailure',False)
    if is_control:
        assert d['run']['rc']==1 and 'setBuffersFormat(1)'in text
    else:
        assert not d['run']['rc'] and '[  FAILED  ]'not in text
        assert d['sha256']==sha(W/'libcompositionengine_test')
        assert 'RenderSurfaceTest.gpuVirtualDisplayKeepsHighPrecisionRgb' in text
    gt.append((is_control,re.findall(r'\[  PASSED  \] (\d+) tests',text)))
    save('evidence/tests/'+f.name,j(filtered(d)))
assert gt.count((False,['598']))==2 and (False,['109','109'])in gt and (True,['0']) in gt
print('on-device tests',gt)
for f in ['sf-control-id.json','sf-test-id.json']:save('evidence/tests/'+f,W/f)
for f in ['sfbase02','hwcbase03','sftest01','sftestcontrol01','sftestrepeat01']:
    lines=(R/(f+'.log')).read_text().splitlines()
    assert 'RESTORED=1 BUILD_RC=0'in lines
    save('evidence/build/'+f+'.log',('\n'.join(s for s in lines if s.startswith(('ACTION=','FINISHED ','RESTORED=1')) or ('  out/target/product/tb371fc/' in s and re.match(r'^[0-9a-f]{64} ',s)) or ('RenderSurfaceTest.cpp' in s and 'clang++' in s))+'\n').encode())
save('evidence/tests/hwc-selection.log',R/'hwc-selection.log')
save('tests/CompositionEngine/libcompositionengine_test',W/'libcompositionengine_test')
save('tests/DisplayProbe.apk',W/'apk/plane02/instrument.apk')
for item in (W/'scan').iterdir():
    if item.suffix in ['.java','.xml']:save('tests/source/'+item.name,item)
save('tests/source/sink.cpp',W/'sink.cpp')
save('tests/source/choice.inc',('    int32_t format = HAL_PIXEL_FORMAT_RGBA_8888;\n    if (candidate) {\n        const int32_t sinkFormat = ANativeWindow_getFormat(window);\n        if (sinkFormat == HAL_PIXEL_FORMAT_RGBA_1010102) {\n            format = sinkFormat;\n        }\n    }\n').encode())
for item in ['color.c','color.comp','build.sh','display.c']:save('tests/source/'+item,W/'probe'/item)
for f in ['levels.json','exact.json']:save('tests/source/'+f,W/'scan/media'/f)
save('tests/source/hwc-cases.py',(W/'hwc/cases.py').read_text().replace("r=Path(__file__).parent/'candidate'","r=Path(__import__('sys').argv[1])").encode())
with ZipFile(W/'apk/plane02/instrument.apk')as z:
    assert not z.testzip() and z.read('assets/driver/vulkan.freedreno.so')==(W/'tu02.so').read_bytes()
    assert len([f for f in z.namelist() if f.endswith('.mp4')])==10
    for f in ['libcolor.so','libsinktest.so']:assert z.read('lib/arm64-v8a/'+f)==(W/'scan'/f).read_bytes()
    for item in read(W/'scan/media/exact.json'):assert hashlib.sha256(z.read('assets/'+item['name']+'gray.mp4')).hexdigest()==item['hash']
before=read(R/'baseline.json')
after=read(sorted(R.glob('baseline-end-*.json'))[-1])
for k in ['partitions','slot','build','config','tcpm','serviceCount','missing']:assert before[k]==after[k]
assert after['serviceCount']==17 and not after['missing'] and after['gate']['bootTag']==before['gate']['bootTag']
assert after['gate']['dual'] and not after['gate']['screenOn'] and not after['gate']['playing']
last=read(sorted(R.glob('readback-*.json'))[-1])
assert last['packagesRemoved'] and last['media']=='streamVolume:1' and last['rotation']=='1'
snap={k:v for k,v in last.items() if k not in ['gate','services']}
snap.update(partitions=after['partitions'],changedPartitions=[],initial=before['gate']['time'],final=after['end'],services=17,transportsVerified=True)
save('evidence/unchanged.json',j(snap))
save('licenses/NOTICE',W/'AOSP-NOTICE');save('licenses/HWC-LICENSE',W/'HWC-LICENSE');save('licenses/Mesa-LICENSE',W/'Mesa-LICENSE')
hardware=read(Path('<PROJECT_ROOT>/live-1221-fc-r5')/'hdr23/panel/reference-and-module.json')
save('evidence/panel.json',j(filtered(hardware)))
control=Path('<PROJECT_ROOT>/native35-01a291a2-r3/photo26')/'vendor-PHOTO25-af1fdf65.img'
packages={'PHOTO25':control,'TU02':R/'vendor/vendor-TU02-494a990f.img','HWC01':R/'vendor-hwc/vendor-HWC01-8a231e7d.img','TU02-HWC01':R/'vendor-tu-hwc/vendor-TU02-HWC01-c9162ee5.img'}
manifest={}
for variant,file in packages.items():
    assert file.stat().st_size==110546944
    digest=sha(file)
    if variant=='PHOTO25':assert digest==after['partitions']['mapper/vendor_a']['live']
    else:
        assert (file.parent/'SHA256SUMS').read_text().strip()==digest+'  '+file.name
        log=file.parent/'vendor-tree.log'
        assert 'entries 696 bad labels 0 diffs 1'in log.read_text()
        save('evidence/vendor/'+variant+'.log',log)
    manifest[variant]=dict(file=file.name,bytes=file.stat().st_size,sha256=digest,parent={'PHOTO25':None,'TU02':'PHOTO25','HWC01':'PHOTO25','TU02-HWC01':'TU02'}[variant])
    if variant=='TU02-HWC01':
        target=OUT/file.name
        if not target.exists():shutil.copyfile(file,target)
        assert sha(target)==digest
save('vendor/manifest.json',j(manifest))
save('vendor/'+packages['HWC01'].name,packages['HWC01'])
save('vendor/pack-ab.sh',W/'vendor-HWC01.sh');save('vendor/pack-staged.sh',W/'vendor-TU02-HWC01.sh');save('vendor/vendor-tree.py',E/'build-01a291a2-r2/vendor-tree.py')
save('README.md',(W/'display-readme.md').read_bytes())
report=dict(verified=True,sfCandidate=sha(W/'surfaceflinger.sf01'),hwcCandidate=sha(W/'composer.hdr'),programsInstalled=False,imagesFlashed=False,virtualDisplayReportedFormat=43,virtualDisplayActualFormat=1,screenOutput='AB24 SDR',system=after['partitions']['mapper/system_a']['live'],tests=gt,manifest=manifest)
(R/'display-verified.json').write_bytes(j(report));save('evidence/result.json',j(report))
dest=OUT/'HDR-Display-R6.zip'
with ZipFile(dest,'w') as z:
    sums=[]
    for name,p in sorted(files.items()):
        b=p if isinstance(p,bytes)else p.read_bytes()
        if name.endswith(('.json','.log','.md','.patch','.py','.sh')):
            assert not any(s in b for s in (b'Administrator',b'-----BEGIN PRIVATE',b'bootTag',b'192.168.',b'\\\\Users\\\\')),name
        z.writestr(name,b,compress_type=ZIP_STORED if name.endswith(('.img','.apk'))else ZIP_DEFLATED)
        sums.append(hashlib.sha256(b).hexdigest()+'  '+name+'\n')
    z.writestr('SHA256SUMS',''.join(sums))
with ZipFile(dest) as z:
    assert not z.testzip()
    for line in z.read('SHA256SUMS').decode().splitlines():
        h,n=line.split('  ',1)
        assert hashlib.sha256(z.read(n)).hexdigest()==h
print('VERIFIED',dest.name,dest.stat().st_size,sha(dest),len(files))
