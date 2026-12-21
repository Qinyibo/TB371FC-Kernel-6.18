from diff_core import *
from judgments import *
from collections import Counter
from functools import lru_cache
import itertools
qs=q/(q/'querypath').read_text().strip()
ps=q/(q/'probepath').read_text().strip()
assert (q/(qs.name+'.exit')).read_text().strip()=='EXIT=0'
assert (q/(ps.name+'.exit')).read_text().strip()=='EXIT=0'
assert len(list(ps.glob('*.config')))==105
names=['six','android','gki']
title={'six':'6.18','android':'Android','gki':'GKI','live':'在机','board':'设备片段','a16':'Android 16 片段'}
ref=parse(ps/'ack-gki.config')[0]
def getmeta(label):
 out={}
 for row in (qs/(label+'.tsv')).read_text(encoding='utf8').splitlines():
  f=row.split('\t')
  assert len(f)==10
  k,ty,v,vis,chg,loc,name,dep,rev,par=f
  if k in out:
   assert (out[k]['type'],out[k]['value'])==(ty,v)
   out[k]['src']+=' / '+loc
  else:out[k]=dict(type=ty,value=v,visibility=vis,change=chg,src=loc,prompt=name,dep=dep,rev=rev,parent=par)
  if ty in ('bool','tristate'):assert v==val(eff[label],k),(label,k,v,eff[label].get(k))
 return out
km={n:getmeta(n) for n in ['live',*names,'live_board_a16']}
K=km['live']
allnames=sorted(set(keys)|set(K))
assert len(K)==18421 and len(allnames)==18431
assert set(keys)-set(K)==set(raw['board'])-set(L)
T=json.loads((q/'probe-requests.json').read_text())
assert len(T)==95
for name in ['control','control-android','control-six','control-gki']:
 baseline=r/((name.split('-')[-1] if '-' in name else 'live')+'.config')
 assert (ps/(name+'.config')).read_bytes()==baseline.read_bytes()
def delta(v,base=L):
 return [k for k in sorted(set(base)|set(v)) if val(base,k)!=val(v,k)]
def fac(k):
 if k in raw['board']:return '设备片段'
 if k in raw['a16']:return 'Android 16 片段'
 return '补充核对'
@lru_cache(None)
def probe(k):
 if k not in T:return ('','',[])
 p=parse(ps/(k+'.config'))[0];d=delta(p);v=p.get(k,'—')
 if k not in K:status='无此符号'
 elif k=='QCOM_GDSC':status='m 值无效'
 elif v==T[k]:status='原已满足' if not d else '单设生效'
 elif v=='—':status='未进配置'
 else:status='值被改写'
 return status,v,d
arch={key:delta(v) for key,v in eff.items()}
distinct=set(itertools.chain.from_iterable(arch[n] for n in names))
missing={k for k in distinct if val(L,k)=='n' and any(val(eff[n],k) in ('y','m') for n in names)}
assert len(distinct)==336 and len(missing)==60
assert not [k for k in distinct if decide(k)[0]=='其他配置']
assert not missing-set(T)
must={'QCOM_GDSC','LSM','DEFAULT_SECURITY_SELINUX','HARDENED_USERCOPY','RANDOMIZE_BASE','FORTIFY_SOURCE','DEVMEM','TYPEC_MUX_PS5169','SPMI_MSM_PMIC_ARB','SM_GCC_8250','SCSI_UFS_QCOM','SCSI_UFS_CRYPTO','PM_USERSPACE_AUTOSLEEP','ARM64_VA_BITS','NR_CPUS','UCLAMP_BUCKETS_COUNT','NETFILTER_XT_TARGET_CT','EXTRA_FIRMWARE_DIR','DMABUF_HEAPS_CMA','COMMON_CLK_QCOM'}
def importance(k):
 if k in must:return 0
 if k in missing:return 1
 if k in rules:return 2
 return 3
def ordering(k):return (importance(k),decide(k)[0],k)
def status(k):
 if k not in K:return '源码无此符号'
 if k in missing:return '现版未开'
 if k in distinct:
  if val(L,k) in ['y','m'] and any(val(eff[n],k)=='n' for n in names):return '候选有关闭'
  if val(L,k) in ['y','m'] and any(val(eff[n],k)!=val(L,k) and val(eff[n],k) in ['m','y'] for n in names):return '内建或模块变更'
  return '参数不同'
 if any(val(raw[n],k)!=val(eff[n],k) for n in names):return '展开后相同'
 if any(raw[n].get(k)!=L.get(k) for n in names):return '仅条目呈现不同'
 if k in keys:return '相同'
 return '均未输出'
def outv(d,k):return d.get(k,'—')
def difftext(label,k):
 rawv=raw[label].get(k);rv=eff[label].get(k)
 if k not in K:return '本树未定义'
 if rawv is None:return '运行配置新增' if rv not in (None,'n') else '未要求'
 if rawv==rv:return '一致'
 if k=='QCOM_GDSC' and rawv=='m':return '布尔值错误'
 if rv is None:return '未输出'
 return '依赖或派生值'
def value(k,x):
 if not x or x in ('—','n','y','m'):return x
 return int(x) if re.fullmatch('-?(0|[1-9][0-9]{0,10})',x or '') and k not in ('BUILD_SALT','CMDLINE') else x
def final(k,n):return value(k,outv(eff[n],k))
def short(k,n):return value(k,outv(raw[n],k))
def rowk(k):
 z=K.get(k,{})
 category,mark,why=decide(k)
 return [k,status(k),category,*[final(k,n) for n in ['live',*names]],mark,why,z.get('src','—'),outv(ref,k)]
def exprow(k):
 st0,res,shifts=probe(k)
 category,mark,why=decide(k)
 mapped=mapping[k][0] if k in mapping else '—'
 return [k,fac(k),value(k,T[k]),final(k,'live'),value(k,res),st0,len(shifts),final(k,'live_board_a16'),value(k,outv(ref,k)),mark,why,mapped,K.get(k,{}).get('src','—')]
def raws(k):
 return [k,status(k),K.get(k,{}).get('type','未定义'),final(k,'live'),short(k,'six'),final(k,'six'),short(k,'android'),final(k,'android'),short(k,'gki'),final(k,'gki'),short(k,'board'),short(k,'a16'),final(k,'live_board_a16'),value(k,outv(ref,k))]
with (q/'board-current.tsv').open() as f:board=list(csv.DictReader(f,delimiter='\t'))
assert len(board)==291
prov=json.loads((q/'providers.json').read_text())
M=prov['modules']
assert len(M)==121
def rulevalue(rule,n):
 if rule['expected']=='packaged':return rule['actual'] or '当前包无'
 k=rule['key'][7:]; v=eff[n].get(k,'omitted')
 if v.startswith('"'):v=json.loads(v)
 return v
def board_result(rule):
 x=rule['key']; key=x[7:] if x.startswith('CONFIG_') else x
 vals=[rulevalue(rule,n) for n in ['live',*names]]
 if rule['expected']=='packaged':
  a='实际模块' if key in M else ('内建同名' if key in prov['builtin'] else '未打包')
  return [x,rule['area'],rule['level'],'打包',vals[0],rule['result'],None,None,None,a]
 assert rule['actual']==vals[0],(rule,vals)
 a=decide(key)[1] if key in rules else ('按场景复核' if rule['result']!='match' else '已满足')
 return [x,rule['area'],rule['level'],rule['expected'],vals[0],rule['result'],*vals[1:],a]
def rulefail(n):
 return [j['key'][7:] for j in board if j['expected']!='packaged' and j['level'] in ('keep','m3') and rulevalue(j,n)!=j['expected']]
def moduledata():
 out=[]
 for n,m in M.items():
  why='独立模块' if not m['local'] else ('构建标识相同' if m['compiled_id']==m['buildID'] else '代码段相同' if m['code_equal'] else '代码段不同')
  out.append([n,m['origin'],why,len(m['versions']),len(m['exports']),m['buildID'],m.get('compiled_id','—'),m['sha'],m.get('depends') or '—'])
 return sorted(out,key=lambda e:(['代码段不同','独立模块','代码段相同','构建标识相同'].index(e[2]),e[0]))
def summary():
 for n in ['live',*names,'live_a16']:
  h=stats(L,eff[n])
  print(n,h,'unmet keep+m3',len(rulefail(n)))
 print('unique',len(distinct),Counter(status(k) for k in distinct))
 print('missing groups',Counter(decide(k)[1] for k in missing))
 print('missing also ACK',sum(val(ref,k) in ('y','m') for k in missing))
 print('single',Counter(probe(k)[0] for k in T))
 print('modules',Counter(row[2] for row in moduledata()))
 print('unverified',[(b['key'],board_result(b)[-1]) for b in board if b['expected']=='packaged' and b['result']=='review'])
if __name__=='__main__':summary()
