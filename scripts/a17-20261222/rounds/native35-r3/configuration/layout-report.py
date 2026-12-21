"""Verify compiler-generated CRC controls and attribute bounded deltas. Never alter symbol versions."""
from boardmeta import *
P=q/(q/'layoutpath').read_text().strip()
assert (q/(P.name+'.exit')).read_text().strip()=='EXIT=0'
def entries(p):
 rows=[s.split() for s in p.read_text().splitlines() if s.strip()]
 assert all(len(r)==3 and r[0]=='#SYMVER' for r in rows)
 v={r[1]:int(r[2],16) for r in rows};assert len(v)==len(rows) and 'module_layout' in v
 return v
def version_info(n,a,baseline):
 lost=set(baseline)-set(a)
 new=set(a)-set(baseline)
 changed={k for k in set(a)&set(baseline) if a[k]!=baseline[k]}
 impacts={mod for mod,m in M.items() if (lost|changed)&set(m['versions'])}
 return [n,f"0x{a['module_layout']:08x}",'变化' if a['module_layout']!=baseline['module_layout'] else '相同',len(a),len(changed),len(lost),len(new),len(impacts),', '.join(sorted(changed|lost))]
cases={p.stem:entries(p) for p in P.glob('*.syms')}
assert len(cases)==28
c=cases['control']
assert len(c)==217 and c==cases['QCOM_GDSC']
for m in M.values():
 for k,v in m['versions'].items():
  if k in c:assert v==c[k]
out=[]
for n in ['control','QCOM_GDSC','six','android','gki']+sorted(set(cases)-{'control','QCOM_GDSC','six','android','gki'}):
 a=version_info(n,cases[n],c)
 out.append(a)
 print(*a[:8])
head=['实验','布局接口值','与实机布局比较','导出数','校验值改变','移除','新增','至少影响的实装模块','改变或移除的接口']
with (q/'evidence'/'局部重编.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(head);w.writerows(out)
t={'header':head[:8],'rows':[a[:8] for a in out]}
(q/'layout-results.json').write_text(json.dumps(t,ensure_ascii=False,indent=1),encoding='utf8')
