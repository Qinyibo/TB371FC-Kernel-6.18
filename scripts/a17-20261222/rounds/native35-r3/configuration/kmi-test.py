"""Offline interface/delivery test against the unchanged 106+15 module payload. No flashing."""
import json,sys,collections,hashlib,zlib,re,csv
from pathlib import Path
Q=Path(__file__).resolve().parent
A=Path('audit.PncZov')
p=json.loads((Q/'providers.json').read_text())
mods=p['modules']
def shas(b):return hashlib.sha256(b).hexdigest()
def symtab(f):
 return {r[1]:int(r[0],16) for row in f.read_text().splitlines() if (r:=row.split('\t'))[2]=='vmlinux'}
def modindex(f):
 return {Path(n).stem.replace('-','_'):n for n in f.read_text().splitlines() if n.strip()}
baseline=symtab(Path('out/Module.symvers'))
important=['clk_qcom','gcc_sm8250','spmi_pmic_arb','arm_smmu','arm_smmu_qcom','pinctrl_sm8250','pinctrl_msm','ufs_qcom','phy_qcom_qmp_ufs','qnoc_sm8250','icc_rpmh','qcom_rpmh_regulator','rpmh','dispcc_sm8250','gpucc_sm8250','videocc_sm8250','msm','sch_ingress','ps5169','qcom_pmic_tcpm','tcpm','phy_qcom_qmp_combo','ath11k_pci','ath11k']
for v in sys.argv[1:]:
 assert v in ['live','six','android','gki']
 d=Path('out') if v=='live' else A/('build-'+v)
 if v!='live':assert v+' build=0 ' in (Q/'compare-build.log').read_text(),'no successful exit'
 config=(d/'.config').read_bytes()
 assert config==(Q/A/(v+'.config')).read_bytes()
 raw=(d/'arch/arm64/boot/Image').read_bytes()
 assert zlib.decompress((d/'arch/arm64/boot/Image.gz').read_bytes(),31)==raw
 assert zlib.decompress(raw.split(b'IKCFG_ST',1)[1],31)==config
 fw=Path('../var/tmp/tb371fc-sync-full-build/fw-embedded')
 count=0
 for l in (Q/'firmware.log').read_text().splitlines():
  name=l.split(':')[0];assert (fw/name).read_bytes() in raw,name;count+=1
 assert count==9
 k=symtab(d/'Module.symvers');src=modindex(d/'modules.order');bi=modindex(d/'modules.builtin')
 coll=set(k).intersection(p['old_ex'])
 act={**p['old_ex'],**k}
 missing={};bad={};errs=[]
 for mod,x in mods.items():
  for name,val in x['versions'].items():
   if name not in act:missing.setdefault(mod,[]).append(name)
   elif act[name]!=val:bad.setdefault(mod,[]).append(name)
   else:continue
   errs.append([v,mod,x['origin'],name,'无提供者' if name not in act else '版本不匹配',hex(val),hex(act[name]) if name in act else '—'])
 for mod,x in mods.items():
  for sym in coll.intersection(x['exports']):errs.append([v,mod,x['origin'],sym,'重复导出',hex(x['exports'][sym]),hex(k[sym])])
 moved=sorted((set(p['builtin'])-set(bi))&set(src))
 required=[n for n in important if n in moved and n not in mods]
 rows=[]
 for n in important:
  st='编入内核' if n in bi else '生成模块' if n in src else '不在该构建'
  rows.append([n,st,'已装' if n in mods else '未单装',len(missing.get(n,[])),len(bad.get(n,[]))])
 if 'clk_qcom' in src:
  c=(d/'drivers/clk/qcom/clk-qcom.mod').read_text()
  assert 'gdsc.o' in c and 'clk_qcom' not in mods
 else:
  assert 'clk_qcom' in bi
  assert 'gdsc_register' in (d/'System.map').read_text()
 missing_count=sum(map(len,missing.values()));bad_count=sum(map(len,bad.values()))
 issue=set(missing)|set(bad)|{r[1] for r in errs}
 summary=dict(profile=v,image=shas(raw),config=shas(config),compressed=(d/'arch/arm64/boot/Image.gz').stat().st_size,firmwares=count,orders=len((d/'modules.order').read_text().splitlines()),built_in=len(bi),added=len(set(k)-set(baseline)),gone=len(set(baseline)-set(k)),changed=sum(k[x]!=baseline[x] for x in set(k)&set(baseline)),missing=missing_count,bad=bad_count,overlap=len(coll),affected=len(issue),unavailable=sorted(issue),moved=moved,required=required,key=rows,missingby={x:len(y) for x,y in missing.items()},badby={x:len(y) for x,y in bad.items()})
 print(v,'compiled',summary['orders'],'modules. Of 6902 installed imports, missing',missing_count,'mismatched',bad_count,'duplicate exports',len(coll),'modules affected',len(issue))
 print('newly needed',required,'moved',len(moved),'legacy exports removed',summary['gone'],'changed',summary['changed'])
 print('example missing',collections.Counter(x[3] for x in errs if x[4]=='无提供者').most_common(5))
 print('example changed',collections.Counter(x[3] for x in errs if x[4]=='版本不匹配').most_common(5))
 (Q/(v+'-kmi.json')).write_text(json.dumps(summary,ensure_ascii=False,indent=2))
 with (Q/(v+'-kmi.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.writer(f);wr.writerow(['配置','现有模块','位置','接口','问题','实装要求','新内核或原包能提供']);wr.writerows(errs)
