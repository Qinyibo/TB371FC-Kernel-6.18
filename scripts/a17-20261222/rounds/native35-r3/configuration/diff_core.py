from pathlib import Path
import collections,hashlib,re,csv,json
q=Path(__file__).resolve().parent
r=q/Path((q/'runpath').read_text().strip()).name
assert (q/(r.name+'.exit')).read_text().strip()=='EXIT=0'
def parse(p):
 data={};sections={};idx={};group='开头';nextgroup=False;dups=[]
 for num,line in enumerate(p.read_text(encoding='utf-8-sig').splitlines(),1):
  m=re.fullmatch(r'(CONFIG_[A-Za-z0-9_]+)=(.*)',line)
  n=re.fullmatch(r'# (CONFIG_[A-Za-z0-9_]+) is not set',line)
  if not (m or n):
   if nextgroup and line.startswith('# ') and not line.startswith(('# end of','# Automatically','# Linux/')):group=line[2:].strip()
   nextgroup=(line=='#');continue
  key=(m or n)[1][7:];v=m[2] if m else 'n'
  if key in data:dups.append((key,data[key],v,num))
  data[key]=v;idx[key]=num;sections[key]=group;nextgroup=False
 return data,idx,sections,dups
raw={};eff={};idx={};sections={};dups={}
for k,file in {'live':'installed.config','six':'tb371fc_6.18_defconfig','android':'tb371fc_android_defconfig','gki':'tb371fc_gki_defconfig','board':'tb371fc_GKI.config','a16':'tb371fc_android16.config'}.items():
 raw[k],idx[k],sections[k],dups[k]=parse(q/file)
for p in r.glob('*.config'):eff[p.stem]=parse(p)[0]
assert len(eff)==11 and raw['live']==eff['live']
L=eff['live']; keys=sorted(set().union(*[set(d) for d in [*raw.values(),*eff.values()]]))
def val(d,k):
 return d.get(k,'n')
def kind(a,b):
 if a==b:return '='
 if a in ('y','m','n') and b in ('y','m','n'):return a+'>'+b
 if a=='n':return 'absent>value'
 if b=='n':return 'value>absent'
 return 'value'
def stats(a,b,ks=keys):
 return dict(collections.Counter(kind(val(a,k),val(b,k)) for k in ks if val(a,k)!=val(b,k)))
if __name__=='__main__':
 print('union',len(keys),'live',len(L),'duplicates',dups)
 for k in ['six','android','gki','live_board','live_a16','gki_board_a16']:
  v=eff[k];print(k,len(v),'live to eff',stats(L,v),'raw vs eff',stats(raw[k],v) if k in raw else '')
 for k in ['board','a16']:
  v=raw[k];print(k,'explicit',len(v),'different',stats(L,v,v))
  print(' '.join(x+':'+L.get(x,'?')+'/'+v[x]+'/'+eff['live_board_a16'].get(x,'?') for x in v if L.get(x)!=v[x]))
 print('names only; in live + not in six',sum(x not in raw['six'] for x in L))
 print('all live->six normalized y/m added',' '.join(x for x in keys if val(L,x)=='n' and val(eff['six'],x) in ['y','m']))
