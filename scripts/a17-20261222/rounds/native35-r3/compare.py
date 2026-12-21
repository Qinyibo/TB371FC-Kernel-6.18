from trace_board import *
other=Path('net-original.image').read_bytes()
new=table(other)
print('compare T/t symbols')
def calls(k,tab):
 rev={a:n for n,(a,b) in tab.items()}
 def inside(f):
  a,b=tab[f]
  res=[]
  for ins in md.disasm(k[a:b],a):
   if ins.mnemonic in ('bl','b'):
    if ins.op_str.startswith('#0x'):
     addr=int(ins.op_str[1:],16)
     if addr in rev:res.append(rev[addr])
   if ins.mnemonic=='blr':res.append('indirect')
  return collections.Counter(res)
 return inside
before=calls(blob,syms);after=calls(other,new)
for f in sorted(syms.keys() & new.keys()):
 if f.startswith(('dwc3_','msm_dsi','dsi_','dpu_','qcom_scm_','a6xx_','pmic_arb','clk_core','rpmh_','qcom_wdt')) and syms[f][1]-syms[f][0]!=new[f][1]-new[f][0]:
  b=before(f);a=after(f)
  print(f, 'original-only', dict(b-a),'new-only',dict(a-b))
