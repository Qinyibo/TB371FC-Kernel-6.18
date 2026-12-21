"""Public Android navigation artifacts only. Emit digests and branch features, no upstream source copied."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import re, sys, ssl, json, time, io, urllib.request as request, hashlib, zipfile
from xml.etree import ElementTree as ET
m2='https://dl.google.com/dl/android/maven2/'
cache=Path(__file__).resolve().parent/'nav-sources'
cache.mkdir(exist_ok=True)
def get(rel):
    key=cache/rel.replace('/','_')
    if key.exists():return key.read_bytes()
    exc=None
    for k in range(3):
        try:
            with request.urlopen(m2+rel,timeout=22) as f:
                assert f.url.startswith('https://') and f.status==200
                data=f.read(4*1024*1024)
                assert data and len(data)<4*1024*1024
            if rel.endswith('.jar'):assert zipfile.is_zipfile(io.BytesIO(data))
            if rel.endswith('.xml'):ET.fromstring(data)
            with key.open('xb') as f:f.write(data)
            return data
        except Exception as e:
            exc=e
            if getattr(e,'code',None)==404:break
            time.sleep(1+2*k)
    raise exc
def one(v):
    base='android/arch' if v.startswith('1.') else 'androidx'
    rel=f'{base}/navigation/navigation-runtime/{v}/navigation-runtime-{v}-sources.jar'
    try:
        data=get(rel)
        with zipfile.ZipFile(io.BytesIO(data)) as f:
            name=next(n for n in f.namelist() if n.endswith('/NavController.java'))
            src=f.read(name).decode()
        a=re.search(r'private void onGraphCreated\([^\{]+\{(.*?)\n    \}',src,re.S)
        rc={'v':v,'source':m2+rel,'sha256':hashlib.sha256(data).hexdigest(),'class':name.replace('/','.')[:-5]}
        if a:
            s=re.sub(r'\s+',' ', a[1].strip())
            rc.update(navigatorRestore=('mNavigatorStateToRestore != null' in s),arrayRestore=('mBackStackToRestore != null' in s),testsEmpty='mBackStack.isEmpty()' in s,handlesDeepLink='handleDeepLink' in s,guard=[x for x in re.findall(r'if \((.*?)\) \{',s) if 'mBackStack.isEmpty()' in x],flags=re.findall(r'boolean (\w+) = (true|false);',s))
        return rc
    except Exception as e:return {'v':v,'error':type(e).__name__,'code':getattr(e,'code',None)}
if __name__=='__main__':
    versions=[v.text for v in ET.fromstring(get('android/arch/navigation/navigation-runtime/maven-metadata.xml')).findall('.//version')]
    versions+=['2.0.0','2.1.0','2.2.0','2.3.5']
    res={}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for row in pool.map(one,versions):
            res[row['v']]=row
            print(row['v'],row.get('guard'),row.get('flags',''),row.get('error',''),row.get('code',''))
    if any('error' in v for v in res.values()):sys.exit(1)
    if len(sys.argv)>1:
        with Path(sys.argv[1]).open('x',encoding='utf8',newline='\n') as f:json.dump(res,f,indent=2);f.write('\n')
    print('PROBE_DONE')
