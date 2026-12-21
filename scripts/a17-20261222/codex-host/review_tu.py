from pathlib import Path
import json,sys,re,hashlib,zipfile,shutil
from pixels import assess
from elf import elf
W=Path(__file__).parent
out=W.parent/'outputs'
R=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
H=Path('<PROJECT_ROOT>/live-1221-fc-r5')/'hdr23'
OLD=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'turnip'
record=R/'kms01-1797821061431136600.json'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding="utf8",newline='\n')
def collect(x):
    data=read(x)
    assert data['endLevel']==data['volume']==1 and data['before']['bootTag']==data['after']['bootTag']
    assert not data['after']['screenOn'] and not data['after']['playing'] and data['after']['dual']
    assert data['removed']==['org.example.tucheck.r6','org.example.tbvideo.r5']
    assert len({r['pid']for r in data['runs']})==len(data['runs'])
    rows=[];probe=None
    for run in data['runs']:
        code=run['code']
        test=run['driver']=='test'
        assert run['testLoaded']==run['unloadBuiltin']==test
        assert not test or (data['meta']['sections']['assets/driver/vulkan.freedreno.so']+0x95c000) in run['testExecOffsets']
        lines=run['lines']
        if code=='93':
            assert 'COLOR_END code=0 bytes=4130784' in lines
            assert sha(R/run['pixels'])==run['digest']
            assert all(f'COPY kind={k} bytes=12288 yDiff=0 uvDiff=0' in lines for k in [0,1])
            probe=(R/run['pixels'],lines)
            continue
        assert run['hwui']=='Pipeline=Skia (Vulkan)' and 'FINISHED'in lines
        assert any(s.startswith('DRAIN inputs=12 pictures=12 eos=true')for s in lines)
        copies=[dict(re.findall(r'(\w+)=([^ ]+)',s))for s in lines if s.startswith('MAGENTA ')]
        assert len(copies)==(2 if code[0]=='0'else 3)
        if code[0]!='0':
            assert any(s.startswith('END_ID stable=true')for s in lines)
        if code in ('70','71','72'):assert any('LUMA matches=64/64' in s and 'lowBitsNonzero=0' in s and 'maxDiff=0' in s and 'row=7680' in s for s in lines)
        values=set()
        for c in copies:
            assert c['status']==c['kept']==c['descents']=='0' and c['total']=='8192'
            values.add((c['opaque'],c['zero'],c['distinct'],c['min'],c['max']))
        assert len(values)==1
        opaque,zero,distinct,lo,hi=map(int,values.pop())
        vk=[s for s in lines if s.startswith('VK_AHB')]
        rows.append(dict(code=code,test=test,loaded=run['testLoaded'],execOffsets=run['testExecOffsets'],handoff=run['unloadBuiltin'],copies=len(copies),opaque=opaque,clear=zero,distinct=distinct,min=lo,max=hi,descents=0,vk=vk[0] if vk else None))
    return data,rows,probe
def review():
    data,rows,(pixels,lines)=collect(record)
    assert data['meta']['driver']==sha(W/'tu02.so')=='6986613aaff476a5741c59085a67ef62176df40c6a77a2eb35a5c54f0a229850'
    assert data['meta']['apk']==sha(W/'apk/kms01/instrument.apk')
    assert data['original']==sha(H/'video4.apk')
    cases=[r for r in rows if r['test']]
    controls=[r for r in rows if not r['test']]
    assert [r['code'] for r in cases]=='03 00 01 02 73 70 71 72 83 81'.split() and sum(r['copies']for r in cases)==26
    assert all(r['opaque']==8192 and r['clear']==0 and r['distinct']==[64,47,58,64][int(r['code'][1])] for r in cases)
    assert all(r['vk'] is None or 'features=0x8ff001 sampled=1' in r['vk'] for r in cases)
    assert [r['clear'] for r in controls]==[8192,0,8192]
    assert 'KMS_END result=0' in lines and sum('KMS CRTC' in s for s in lines)==3
    assert sum('KMS plane' in s for s in lines)==8 and not any(re.search(r'key=(GAMMA_LUT|COLOR_PIPELINE|Colorspace|HDR_OUTPUT_METADATA)',s)for s in lines)
    detail=assess(pixels,False)
    assert len(detail)==63
    assert all(i['grayLevels']==1024 and not i['descents'] and i['alpha']==4096 for i in detail)
    assert all(i['errMax']<(0.5/255 if i['case'][3]else .000001) for i in detail)
    for i in range(21):
        assert detail[i]['hash']==detail[i+21]['hash']==detail[i+42]['hash']
    assert all(sha(p)==sha(pixels)for p in R.glob('*-pixels-*.bin'))
    assert len(list(R.glob('*-pixels-*.bin')))>=4
    for rec in ['tu01a-1797819695565491800.json','tu02-1797820188196859000.json']:
        d,tests,probe=collect(R/rec)
        assert [(r['code'],r['opaque'],r['distinct'],r['min'],r['max'])for r in tests]==[(r['code'],r['opaque'],r['distinct'],r['min'],r['max'])for r in cases]
    elfs=[elf(p) for p in (OLD/'installed.so',W/'base01.so',W/'tu02.so')]
    for k in ('deps','exports','imports','alignment'):assert elfs[0][k]==elfs[1][k]==elfs[2][k]
    for v in elfs:
        v['importCount']=len(v['imports']);v['exportCount']=len(v['exports'])
        del v['imports'],v['exports'],v['sections']
    for f,h in [('sdk01',elfs[1]['sha256']),('reverse01',elfs[1]['sha256']),('sdkp010',elfs[2]['sha256']),('repeat02',elfs[2]['sha256']),('tu02',elfs[2]['sha256'])]:
        s=(R/(f+'.log')).read_text();assert h in s and 'BUILD_RC=0' in s
    assert 'ALL_PASSED' in (R/'archtest02.log').read_text()
    summary=dict(elf=elfs,mesa=read(OLD/'source-verified.json'),checkpoints={'probe':data['original'],'instrumentation':data['meta'],'driverDeployedSystemwide':False,'probeRemoved':True,'originalLevelRestored':True,'vendorP010TransparentBeforeAfter':True},video=rows,
        observations={'pixelsSha256':sha(pixels),'cases':63,'rawPixels':63*4096,'fullRampCodes':1024,'maxNearest':max(i['errMax']for i in detail if not i['case'][3]),'maxLinear':max(i['errMax']for i in detail if i['case'][3]),'thresholdLinear':0.5/255,'thresholdNearest':1e-6,'equalAcrossThreePaths':True,'separateReconstructionFiltersTested':False},colorLog=lines)
    save(R/'tu02-verified.json',summary)
    save(R/'tu02-gpu-cases.json',detail)
    print('VERIFIED',summary['observations'])
    return data,summary,pixels
if __name__=='__main__':review()
