"""Summarize the bounded, on-device transfer trials from their local evidence."""
import csv,hashlib,json,re
from pathlib import Path
Q=Path(__file__).resolve().parent
D=Q/'stream01'
def need(v,why):
 if not v:raise ValueError(why)
def read(n):
 b=(Q/n).read_bytes()
 return b.decode('utf-16' if b.startswith(b'\xff\xfe') else 'utf-8-sig').replace('\r','')
def digest(f):
 h=hashlib.sha256()
 with f.open('rb') as r:
  for b in iter(lambda:r.read(1048576),b''):h.update(b)
 return h.hexdigest()
m=json.loads((D/'test.json').read_text())
n=2**30
need(m['n']==n and m['sha']==digest(D/(m['id']+'.bin')),'input')
rows=[]
for name,state in [('awake1','Awake'),('awake2','Awake'),('sleep1','Asleep'),('sleep2','Asleep')]:
 t=read('01-'+name+'.log')
 need('before '+state in t and 'PASS '+name+' continuous 1 GiB both ways '+m['sha']+' screen '+state in t,name)
 need(t.count('start push -Z')==1 and t.count('start pull -Z')==1 and 'tablet sha256 '+m['sha'] in t,name+' single transfer')
 need('Traceback' not in t and 'exception' not in t and 'offline' not in t,name+' faults')
 irqs=list(map(int,re.findall(r'irq=(\d+)',t)))
 need(all(a<=b for a,b in zip(irqs,irqs[1:])) and irqs[-1]>irqs[0],name+' irq')
 stats=set(re.findall('sleep=(\\d+) fail=(\\d+)',t))
 need(len(stats)==1 and all('configured high-speed active' in l for l in t.splitlines() if 'irq=' in l),name+' state')
 f=D/(name+'-'+m['id']+'.bin')
 need(f.stat().st_size==n and digest(f)==m['sha'],name+' host')
 out=[]
 for mode in ('push','pull'):
  a=re.search(mode+r' '+str(n)+r' seconds ([0-9.]+) MiB/s ([0-9.]+) screen '+state,t)
  need(a,mode)
  progress=list(map(int,re.findall(mode+r' B (\d+)',t)))
  need(len(progress)>=5 and 0<progress[0] and progress[-1]<=n and progress==sorted(progress),mode+' progress')
  elapsed,rate=map(float,a.groups())
  need(abs(rate-1024/elapsed)<0.02,mode+' rate')
  out.extend([elapsed,rate])
 rows.append([name,'亮屏' if state=='Awake' else '熄屏',n,*out,irqs[0],irqs[-1],*next(iter(stats)),m['sha']])
 print(name,*out,'IRQ',irqs[0],irqs[-1],'PM',stats)
for k in ['shortawake2','shortsleep']:
 txt=read('01-'+k+'.log')
 need(txt.count('109772800 097e644339a01654606e5cc51e1f7bde96a0fddda5b5d6feee5eed3377dd0f7d')==2,k)
 print('PASS',k)
with (D/'rates.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f)
 w.writerow(['批次','屏幕','每方向字节','推送秒','推送 MiB/s','读回秒','读回 MiB/s','中断起始','中断结束','挂起次数','失败次数','SHA-256'])
 w.writerows(rows)
print('PASS 4 single round trips and legacy byte-count controls, no retries')
