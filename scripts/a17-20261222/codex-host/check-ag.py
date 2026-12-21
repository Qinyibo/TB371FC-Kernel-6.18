"""Local evidence check. No device calls."""
from install7 import *
import site7
from unittest.mock import patch
import collections
for file in ('site7.py','record7.py','plan7.py','install7.py','stock7.py','scan7.py','scanlive.py','pad.py','live.py'):
    compile((W/file).read_text(encoding='utf8'),file,'exec')
owner()
def wanted_error(f):
    try:f()
    except (RuntimeError,KeyError):return
    raise AssertionError('unexpected pass')
with patch.dict(os.environ,{'TB371FC_OWNER':'AG-test-01'}):
    wanted_error(owner)
    with patch.object(site7,'js',return_value=[dict(id='23',owner='AG-test-01',state='active')]):owner()
    with patch.object(site7,'js',return_value=[dict(id='47',owner='AG-test-01',state='active')]):wanted_error(owner)
    with patch.object(site7,'js',return_value=[]):wanted_error(owner)
print('PASS session owner, foreign holder, wrong task and unclaimed task')
verify_gates()
for item in [*V.values(),*B.values(),MEDIA]:local(item)
assert hashfile(ROOT/'release/TB371FC-HDR-TU03.zip')==ZIPHASH
assert hashfile(W.parent/'outputs/TB371FC-HDR-TU03.zip')==ZIPHASH
print('PASS exact images, archive hashes, CRC, ELF, VINTF and labels')
plan=(PROOF/'plan.md').read_text(encoding='utf8')
def check_plan(op,kind,b,v,nxt):
    p=brief(b,v,nxt,kind,op)
    assert p['expected'] in plan and p['candidate'] in plan
    return p
for xyz in ['v02 vendor AB30 TU03 TU03-HWC01','undo-v02 vendor AB30 TU03-HWC01 TU03','undo-b01 boot AB30 TU03 ROLE03B','undo-v01 vendor ROLE03B TU03 PHOTO25']:
    assert xyz in plan
    p=check_plan(*xyz.split())
    if p['operation']=='v02':first=p
    if p['operation']=='undo-v02':assert p['expected']==first['candidate'] and p['candidate']==first['expected']
wanted_error(lambda:brief('AB30','TU03','TU03','vendor','bad'))
wanted_error(lambda:brief('AB30','PHOTO25','TU03-HWC01','vendor','bad'))
assert [p.name for p in sorted(PROOF.glob('*.attempt'))]==['b01.attempt','v01.attempt']
assert not list(PROOF.glob('v02.*'))
print('PASS V02 and 3 rollback plans, same-image and wrong parent rejected, no V02 action')
logdata=(PROOF/'device.log').read_text(encoding='utf8')
s='stock-ROLE03B-TU03-1797828106645573200.json'
v=js(PROOF/s); c=js(PROOF/'b01-kms.json'); f=js(PROOF/c['file'])
assert v['passed'] and v['removedAll'] and v['systemDriver']==VK3
assert all(r['cold'] and int(r['vendorLibrary'])>0 and 'Vulkan' in r['pipeline'] for r in v['runs'])
assert len(set(r['pid'] for r in v['runs']))==10
px=[l for r in v['runs'] for l in r['lines'] if l.startswith('MAGENTA')]
assert len(px)==26 and all(all(z in l for z in ('status=0 kept=0 zero=0','opaque=8192','descents=0','total=8192'))for l in px)
assert hashfile(PROOF/c['file'])==c['sha256'] and c['boot']=='AB30' and c['vendor']=='TU03'
assert len(c['rows'])==len(f['runs'])==13
assert [x['code']for x in c['rows']]==('30 31 32 33 34 35 36 37 40 43 44 45 40'.split())
for x,y in zip(c['rows'],f['runs']):
    assert x['code']==y['code'] and x['ab30']==8 and x['output']==['hdrOutputType=SDR'] and not x['gamma']
    assert len(x['mode'])==1 and '"2944x1840": 144 'in x['mode'][0]
    assert sum(l.startswith('PLANE id=')and 'AB30=1'in l for l in y['lines'])==8
    assert y['vendorMapped'] and not y['testLoaded'] and not y['unloadBuiltin']
    if x['code']=='31':
        assert x['kms']==['AB30','AB24'] and 'format=AB30' in y['scanout'][2]and 'crtc-pos=2944x1840+0+0'in y['scanout'][3]
    else:assert set(x['kms'])=={'AB24'}
    if x['code'] in ('43','44','45'):
        assert any(l.startswith('SCALE out=RGBA_1010102 target=BT2020_') and 'distinct=64 descents=0 opaque=64'in l for l in y['lines'])
        assert any(l.startswith('DECODE ') and 'hw=true'in l for l in y['lines'])
assert f['removed']==['org.example.tucheck.r6'] and not f['after']['screenOn'] and f['endLevel']==1 and f['after']['playing']==0 and f['after']['dual']
assert f['meta']['apk']==hashfile(W/'apk/finalscan/instrument.apk') and v['video']==hashfile(R/'hdr23/video4.apk')
for op,target in [('v01',V['TU03']),('b01',B['AB30'])]:
    r=js(PROOF/(op+'.receipt.json'))
    assert r['hash']==target[2] and r['readback'] and 'VERIFIED '+op in logdata
assert 'PASS AB30 TU03 A, 17 services, USB & TLS, kernel 27581bbe627bc8353d25f5cac9e112710425a3f8' in logdata
print('PASS receipts, V01 10/26, B01 13, 31 AB30 primary, 43/44/45 AB24, all SDR, restored')
docs=[E/'MASTER.md',E/'BASELINE.md',R/'ANTIGRAVITY.md',R/'ANTIGRAVITY-INDEX.md',OLD/'NEXT-SESSION.md',ROOT/'TU03.md',PROOF/'plan.md',E/'tasks/tb371fc-23-hdr-output/SKILL.md',E/'NATIVE-HDR-AUDIO-MASTERPLAN.md']
for d in docs:
    txt=d.read_text(encoding='utf-8-sig')
    assert not any(phrase in txt for phrase in ['禁止刷机','不得直接刷','禁止直接刷','不要直接刷','不允许刷','缺证不刷','先交付候选','禁止写入','刷写前由 Codex','不按本文自动刷入','禁止写 system','过度防御性','只出 Linux 主机库的问题','P010 新库未完成','由 Codex 在本机逐项核验','禁止自动重刷']),d
    assert txt.count('```')%2==0 and '\ufffd' not in txt
summary={'asOf':f['end'],'phase':'B01','platform':'TB371FC / CP4A.261205.010 / ACK 6.18.65','boot_a':'AB30','vendor_a':'TU03','system_a':'MEDIA32','services':17,'driverCases':10,'pixelCopies':len(px),'panelOutput':'SDR','primaryAb30':['31'],'pqHlgVideosAb24':['43','44','45'],'cases':len(c['rows']),'planesSupportingAb30':8,'next':'TU03-HWC01','nextInstalled':False,'nextRollback':'TU03','testAppsRemoved':True,'hashes':{}}
for file in docs+[PROOF/s,PROOF/'b01-kms.json',PROOF/c['file'],PROOF/'v01.receipt.json',PROOF/'b01.receipt.json',PROOF/'vendor-gates.log',ROOT/'target.patch',ROOT/'hwc-original.patch',ROOT/'ab30/0001-dpu-linear-ab30.patch',ROOT/'tu03-verified.json',ROOT/'patches/mesa/0003-turnip-p010.patch']:
    summary['hashes'][file.relative_to(E).as_posix()]=hashfile(file)
summary['pcTools']={name:hashfile(W/name)for name in ['site7.py','install7.py','record7.py','scan7.py','stock7.py','scanlive.py','live.py','pad.py','apk/finalscan/instrument.apk']}
summary['images']={k:dict(bytes=n,sha256=h,file=f.name)for k,(f,n,h)in [('AB30',B['AB30']),('TU03',V['TU03']),('MEDIA32',MEDIA),('TU03-HWC01',V['TU03-HWC01']),('ROLE03B',B['ROLE03B']),('PHOTO25',V['PHOTO25'])]}
out=PROOF/'HANDOFF-B01.json'
if not out.exists():write(out,summary)
else:assert js(out)==summary
print('PASS 9 project docs and verified proof digest',hashfile(out))
