"""Offline symbol sizes from the local, verified ACK Image. Does not handle live addresses."""
from pathlib import Path
import re,sys,struct,zlib,collections
from boot_read import parse,base
v=Path(__file__).resolve().parent
def table(k):
 p=k.find(b'0\x001\x002\x003\x004\x005\x006\x007\x008\x009\x00',0x2000000,0x2300000)
 assert p!=-1
 start=p
 for _ in range(48):start=k.rfind(b'\0',start-120,start-1)+1
 start&=~7
 toks=[];idx=[];loc=start
 for i in range(256):
  idx.append(loc-start);end=k.index(0,loc)
  toks.append(k[loc:end]);loc=end+1
 t=(loc+7)&~7
 assert list(struct.unpack_from('<256H',k,t))==idx
 for pos in range(0x1df0000,0x1ee0000,8):
  n=struct.unpack_from('<Q',k,pos)[0]
  if not 240000<n<270000:continue
  end=start-(((n+255)//256*4+7)&~7)
  if k[end:end+4]!=bytes(4) or not 1200<struct.unpack_from('<I',k,end+4)[0]<8000:continue
  syms=[];j=pos+8
  for i in range(n):
   if i%256==0 and j-(pos+8)!=struct.unpack_from('<I',k,end+(i//256)*4)[0]:break
   length=k[j];j+=1
   if length&128:length=(length&127)+(k[j]<<7);j+=1
   syms.append(b''.join(toks[b] for b in k[j:j+length]).decode());j+=length
  if len(syms)==n and ((j+7)&~7)==end:break
 else:raise RuntimeError('location not found')
 offs=struct.unpack_from('<%dI'%n,k,t+512)
 assert '_text' in [x[1:] for x in syms] and sorted(offs)==list(offs)
 return {name[1:]:y-x for name,x,y in zip(syms,offs,offs[1:]) if name[0] in 'Tt' and y>x and not name.startswith(('t.','t$'))}
if __name__=='__main__':
 import boot_read
 boot_read.BASE=Path('/mnt/e/TB371FC-Recovered-20261217/boot-qmp01-31657984.img')
 old=table(zlib.decompress(parse(base())['kernel'],31))
 new=table(Path(sys.argv[1]).read_bytes())
 for prefix in ['ufs','ufshcd','dwc3','msm_dsi','dsi','dpu','disp','rpmh','qcom','spmi','pmic_arb','smmu','tb371fc','msm_dp','tcp','usb_gadget','f_fs','ext4','f2fs','blk_','dm_','init_','phy_','regulator','arm_smmu','adreno','a6xx','q6','clk','icc','hid','pinctrl','cpuidle','cpufreq']:
  diff=[(n,old.get(n),new.get(n)) for n in sorted(set(old)|set(new)) if n.startswith(prefix) and new.get(n)!=old.get(n)]
  print(prefix,len(diff),diff[:8])
