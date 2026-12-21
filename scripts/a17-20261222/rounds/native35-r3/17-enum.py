"""Observe only GPU capability properties. Avoid identifiers and unrelated application layers."""
from pathlib import Path
import subprocess as sp,json,sys,hashlib
q=Path(__file__).resolve().parent
sys.path.insert(0,str(q.parent/'build-01a291a2-r2'))
from live10 import dual,adb,check,identity
from fbguard import trusted
u,t=dual();sig=identity(u)
check(trusted(sig[1],json.loads((q.parent/'build-01a291a2-r2/.local-10A.json').read_text())),'target')
def get(t,sub):
 b=sp.check_output([adb,'-t',t,'exec-out','cmd','gpu',sub],timeout=16)
 return len(b),json.loads(b)
def v(n):
 n=int(n);return '%d.%d.%d'%(n>>22,(n>>12)&1023,n&4095)
last=None
for ch,tgt in [('wire',u),('tls',t)]:
 size,j=get(tgt,'vkjson')
 check(len(j['devices'])==1,'device count')
 d=j['devices'][0];prop=d['properties']
 ext=sorted(x['extensionName'] for x in d['extensions'])
 fmts={int(i):{k:int(v) for k,v in info.items()} for i,info in d['formats']}
 data={'loader':v(j['apiVersion']),'gpu':prop['deviceName'],'api':v(prop['apiVersion']),'driver':d['driverProperties'].get('driverInfo',''),'extensions':ext,'formats':fmts}
 print(ch,size,data['loader'],data['gpu'],data['api'],data['driver'],'extensions',len(ext),'formats',len(fmts))
 if last:check(data==last,'capability drift')
 last=data
print('nonzero formats',sum(any(f.values()) for f in fmts.values()))
for n in [37,44,58,64,97,126,1000156003,1000156013]:
 print(n,fmts.get(n,'not listed'))
size,profiles=get(u,'vkprofiles')
data['profiles']={n:'SUPPORTED' if v=='SUPPORTED' else 'not supported or query failed' for n,v in profiles.items()}
print('profiles',data['profiles'])
(q/'17-vk-data.json').write_text(json.dumps(data,indent=1)+'\n',encoding='utf8')
check(identity(t)==identity(u)==sig,'changed unit')
print('PASS repeatable GPU service JSON and matching capabilities, not an independent Vulkan loader')
