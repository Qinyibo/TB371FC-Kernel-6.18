from stock7 import *
import scanlive
boot,vendor,runid,*seq=sys.argv[1:]
check(re.fullmatch('[a-z0-9-]+',runid) and not (PROOF/(runid+'.json')).exists(),'new run id')
d=setup(boot,vendor);d.verify()
scanlive.OUT=PROOF
live.OUT=PROOF
test='finalscan'
a=js(W/'apk'/test/'checked.json')
check(a==js(ROOT/'finalscan-1797825302236095000.json')['meta'],'wrong test package')
check(all(re.fullmatch('[348][0-9]',k)for k in seq),'only synthetic surfaces')
before=set(PROOF.glob('finalscan-*.json'))
scanlive.run_window(test,['b'+s for s in seq])
p,=set(PROOF.glob('finalscan-*.json'))-before
rec=js(p)
check(rec['removed']==[INST] and all(r['vendorMapped'] and not r['testLoaded'] and not r['unloadBuiltin'] for r in rec['runs']),'not system provider')
summary=[]
for r in rec['runs']:
    planes=[s for s in r['lines'] if s.startswith('PLANE id=')]
    check('KMS_END result=0'in r['lines'] and len(planes)==8,'KMS inventory')
    summary.append(dict(code=r['code'],ab30=sum('AB30=1'in p for p in planes),gamma=[s for s in r['lines']if 'key=GAMMA_LUT' in s],kms=[s.strip().split()[0][7:]for s in r['scanout']if 'format='in s],output=[s for s in r['sf']if 'hdrOutputType' in s],mode=[s.strip() for s in r['scanout']if '2944x1840' in s and 'mode:'in s]))
check(all(r['ab30']==8 for r in summary)if boot!='ROLE03B'else all(r['ab30']==0 for r in summary),'format list mismatched')
write(PROOF/(runid+'.json'),dict(boot=boot,vendor=vendor,file=p.name,sha256=hashfile(p),rows=summary))
print('RESULT',[(r['code'],r['ab30'],r['kms'],r['output']) for r in summary])
