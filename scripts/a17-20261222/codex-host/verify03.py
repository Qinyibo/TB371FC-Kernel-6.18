from review_tu import *
from collections import Counter
from zipfile import ZipFile
main=R/'tu03-1797825215583056900.json'
mixed=R/'mix03-1797825270536077900.json'
control=R/'order01-1797825185979763400.json'
def results(d):
    assert d['before']['bootTag']==d['after']['bootTag'] and d['after']['dual'] and not d['after']['screenOn'] and d['endLevel']==1 and d['removed']
    pids=[r['pid']for r in d['runs']]
    assert len(set(pids))==len(pids)
    for r in d['runs']:
        assert r['testLoaded']==r['unloadBuiltin']==(r['driver']=='test')
        if r['driver']=='test':assert r['testExecOffsets'] and max(r['testExecOffsets'])>0
        assert not any(s.startswith(('ERROR','FAIL'))for s in r['lines'])
def rows(r,tag):
    return [s for s in r['lines']if s.startswith(tag)]
def verify(final=None):
    ordered=read(control); results(ordered)
    assert sha(W/'order01.so')==ordered['meta']['driver']
    original=read(record)
    d=read(main);results(d);m=read(mixed);results(m)
    assert d['meta']['driver']==m['meta']['driver']==sha(W/'tu03.so')=='b0cef8e80bba23e2bd97fe2d91c8acda34384876836bfea252c1c7ffbdf6d656'
    for f,z in [(d,'tu03'),(m,'mix03')]:
        apk=W/('apk/'+z+'/instrument.apk')
        assert sha(apk)==f['meta']['apk'] and f['original']==sha(H/'video4.apk')
        with ZipFile(apk)as archive:assert archive.read('assets/driver/vulkan.freedreno.so')==(W/'tu03.so').read_bytes()
    assert [r['code'] for r in d['runs']]==('70 03 00 01 02 73 70 71 72 83 81 93 50 51 52 53 54 55 73 70').split()
    video={r['code']:r for r in original['runs']if r['testLoaded'] and r['code']!='93'}
    actual={r['code']:r for r in d['runs'] if r['testLoaded'] and r['code']in video}
    assert set(video)==set(actual) and len(video)==10
    for code,item in video.items():
        assert rows(item,'MAGENTA')==rows(actual[code],'MAGENTA')
        assert any('DRAIN inputs=12 pictures=12 eos=true'in s for s in actual[code]['lines'])
        assert actual[code]['hwui']=='Pipeline=Skia (Vulkan)'
    copies=[v for r in actual.values()for v in rows(r,'MAGENTA')]
    assert len(copies)==26 and all('opaque=8192' in s and 'descents=0'in s and 'status=0 kept=0 zero=0'in s for s in copies)
    for r in ordered['runs']+[r for r in d['runs']if not r['testLoaded']]:
        assert len(rows(r,'MAGENTA'))==3
        if r['code']!='73':
            assert all('zero=8192' in s for s in rows(r,'MAGENTA'))
            assert 'sampled=0' in rows(r,'VK_AHB')[0]
        else:assert all('opaque=8192'in s for s in rows(r,'MAGENTA'))
    for r in m['runs'][1:]:assert rows(r,'MAGENTA')==rows(actual[r['code']],'MAGENTA')
    proof=[]
    for run in [d['runs'][11],m['runs'][0]]:
        p=R/run['pixels'];assert sha(p)==run['digest']=='1e07847b301e0e9be2b7004d903e06021d70ac588b021104cfacf77fa9d9d83c'
        sample=assess(p,False)
        assert len(sample)==63 and all(k['grayLevels']==1024 and k['descents']==0 and k['alpha']==4096 for k in sample)
        assert all(k['errMax']<(.5/255 if k['case'][3]else 1e-6)for k in sample)
        assert len({k['hash']for k in sample})==21
        assert len(rows(run,'COPY'))==2 and all('yDiff=0 uvDiff=0'in s for s in rows(run,'COPY'))
        proof.append(dict(sha256=sha(p),maxError=max(s['errMax']for s in sample),cases=len(sample)))
    assert 'CHROMA_FILTER independent=1 luma=opposite' in m['runs'][0]['lines']
    ref={r['code']:r for r in read(R/'hdr01-1797821638369071500.json')['runs']}
    high={r['code']:r for r in d['runs']if r['code'].startswith('5')}
    assert len(high)==6
    for code,r in high.items():
        assert 'RAW correct=64/64 stride=7680' in r['lines'] and 'HDR_EOS frames=12'in r['lines']
        assert rows(r,'SCALE')==rows(ref[code],'SCALE')
        assert all('distinct=64 descents=0 opaque=64'in s for s in rows(r,'SCALE')[:2])
    history=read(R/'tu02-verified.json')
    def summary(s):
        e=elf(s)
        assert e['imports']==elf(OLD/'installed.so')['imports'] and e['exports']==elf(OLD/'installed.so')['exports'] and e['deps']==history['elf'][0]['deps']
        return {k:e[k]for k in ['name','sha256','size','buildId','deps','alignment']}
    elfs=[summary(W/p) for p in ('order01.so','tu03.so')]
    hdr_hash='d6b199fa6125a593d773f1b3e35a159a975c670459430ccc1d351c2fed368c8a'
    for n,i in [('order01',0),('tu03',1),('order02',0),('tu03repeat',1)]:
        l=(R/(n+'.log')).read_text()
        assert 'RESTORED=1 BUILD_RC=0'in l and 'ORDERED_HEADERS_MATCH'in l
        assert l.count(hdr_hash)==6 and elfs[i]['sha256'] in l
        assert 'encode.h generate encode.h'in l
    prior=(R/'ir3test01.log').read_text()
    assert prior.count('same_permutation True')==5 and len(set(re.findall(r'^(\w{64})  /tmp/',prior,re.M)))==5
    summary=dict(elf=elfs,probe=d['meta'],probeSHA=d['original'],videos=10,pixelCopies=len(copies),pixelsPerCopy=8192,controls='stock before and after plus deterministic source without P010 all transparent on P010',gpu=proof,highlights=6,originalHeaderVariants=5,newHeadersIdentical=20,prebuild=history['mesa'])
    if final:
        f=read(final);results(f)
        assert f['meta']['driver']==elfs[1]['sha256']
        assert f['meta']['apk']==sha(W/'apk/finalscan/instrument.apk')
        assert [r['code'] for r in f['runs']]==('40 43 44 45 46 47 48 49 40 73 74 75 70 63 64 65 60 80').split()
        vm={r['code']:r for r in read(R/'window02-1797822179233707100.json')['runs']}
        for r in f['runs']:
            assert 'HDR_END'in r['lines'] and r['restoredOnlyInternal']
            if r['code']=='80':
                assert 'actual=43 distinct=1024 mismatch=0 down=0' in rows(r,'SINK_RESULT')[3]
                continue
            assert r['testLoaded']
            assert 'KMS_COLOR_CAP result=-1 errno=95'in r['lines']
            assert all('distinct=64 descents=0 opaque=64'in s for s in rows(r,'SCALE')[:2])
            if r['code'].startswith('4'):
                assert 'hdrOutputType=SDR'in r['sf']
                assert rows(r,'SINK')[0].find('2944x1840')>0
                assert any('format=AB24' in s for s in r['scanout'])
            else:
                assert 'hardware=1 ' in rows(r,'RECEIVED')[0]
                assert rows(r,'COMPOSED')[-1].split('values=')[-1]==rows(vm[r['code']],'COMPOSED')[-1].split('values=')[-1]
        summary['physicalScanout']='AB24 SDR'
        summary['physicalWindows']=9
        summary['virtualSinks']=8
    save(R/'tu03-verified.json',summary)
    print('VERIFIED',len(actual),len(copies),len(high),proof,summary.get('physicalWindows'))
    return summary
if __name__=='__main__':verify(next(R.glob('finalscan-*.json'),None))
