"""Read-only review of active module versions with proposed network Image. No packaging or device access."""
from pathlib import Path
from elf64 import *
from boot_read import cpio,parse
from delivery_check import exported
import hashlib,zlib,tempfile,collections
v=Path(__file__).resolve().parent
p=v/'images/07-level-boot.img'
check(sha(p.read_bytes())=='5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0','installed boot')
check(sha((v/'images/vendor-ug35.img').read_bytes())=='ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5','installed vendor')
raw=zlib.decompress(parse(p.read_bytes())['ramdisk'],31)
config=Path('out/.config').read_text()
for key in 'NF_CT_PROTO_GRE NF_CONNTRACK_FTP NF_CONNTRACK_PPTP NF_NAT_FTP NF_NAT_PPTP NETFILTER_XT_TARGET_CT IP6_NF_MATCH_RPFILTER NET_SCH_INGRESS NET_CLS_BPF'.split():
 check('CONFIG_'+key+'=y\n' in config,key)
print('9 networking configuration items and dependencies built in')
old=Path('/root/ack-10a.KE7rGK/build/ref0/Module.symvers')
syms=symbols(Path('out/Module.symvers').read_text())
previous=symbols(old.read_text())
print('changed CRCs relative to diagnostic control',[n for n,c in previous.items() if syms.get(n)!=c])
providers={r[1]:int(r[0],16) for row in Path('out/Module.symvers').read_text().splitlines() if (r:=row.split('\t'))[2]=='vmlinux'}
with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
 d=Path(tmp)
 for name,_,data,*_ in cpio(raw):
  if name.startswith('lib/modules/') and name.endswith('.ko'):(d/Path(name).name).write_bytes(data)
 paths=list(d.glob('*.ko'))+list(Path('/root/ug35-r2/staging/lib/modules').glob('*.ko'))
 check(len(paths)==121,'module inventory')
 imports_all=[]
 for f in paths:
  sec=sections(f);vers=versions(sec)
  check(bool(vers) and bool(bid(sec)),'module header')
  for key,val in exported(f,sec).items():
   check(key not in providers,'duplicate provider '+key)
   providers[key]=val
  imports_all.extend((f.name,n,c) for n,c in vers.items())
 errors=[(mod,n) for mod,n,c in imports_all if providers.get(n)!=c]
 print('07-level + UG35 modules',len(paths),'CRC entries',len(imports_all),'unresolved or mismatched',len(errors),errors[:8])
 check(not errors,'CRC')
 for f in ('drivers/net/wireless/ath/ath11k/ath11k.ko','net/wireless/cfg80211.ko','net/mac80211/mac80211.ko'):
  current=d/Path(f).name
  print(current.name,'executable code identical',sections(current)['.text']==sections('out/'+f)['.text'])
fw=Path('../var/tmp/tb371fc-sync-full-build/fw-embedded')
image=Path('out/arch/arm64/boot/Image').read_bytes()
for line in (v/'firmware.inputs').read_text().splitlines():
 _,h,n=line.split()
 b=(fw/n).read_bytes()
 check(sha(b)==h and b in image,'firmware '+n)
print('9 embedded firmware hashes and contents confirmed')
print('NOT CLEARED FOR BOOT. The full Image is not the original QMP01 reference. Review display handoff, power, UFS and recovery first.')
