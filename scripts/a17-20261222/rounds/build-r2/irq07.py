"""Rebuild a v2 boot with the native SM8250 SPMI IRQ type; DTBO stays untouched."""
from boot_read import *
from boot_pack import unpack
import sys,subprocess as sp,hashlib,difflib
v=Path(__file__).resolve().parent
src=v/'images/10A-boot.img';orig=src.read_bytes()
chk(len(orig)==31657984 and sha(orig)=='07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da','10A hash')
root=Path('irq07');root.mkdir(exist_ok=True)
args=unpack(src,root/'orig')
d=root/'orig/dtb';chk(d.read_bytes()==parse(orig)['dtb'],'dtb')
dtc=Path('out/scripts/dtc/dtc')
def convert(f,o,reverse=False):
 sp.run([dtc,'-q','-q','-q','-I','dts' if reverse else 'dtb','-O','dtb' if reverse else 'dts','-o',o,f],check=True)
def pack(tag,dt):
 p=args.copy();p[p.index('--dtb')+1]=str(dt)
 dst=root/(tag+'.img')
 sp.run([sys.executable,'-B',v/'host/mkbootimg.py',*p,'-o',dst],check=True)
 return dst.read_bytes()
convert(d,root/'orig.dts')
convert(root/'orig.dts',root/'empty.dtb',True)
chk((root/'empty.dtb').read_bytes()==d.read_bytes(),'DTC identity')
chk(pack('empty',root/'empty.dtb')==orig,'boot roundtrip')
s=(root/'orig.dts').read_text()
old='interrupts-extended = <0x76 0x01 0x01>;'
new='interrupts-extended = <0x76 0x01 0x04>;'
node=s.split('spmi@c440000 {',1)[1].split('qcom,ee =',1)[0]
chk(s.count(old)==1 and old in node and '"periph_irq"' in node and 'qcom,spmi-pmic-arb' in node,'spmi path')
chk('phandle = <0x76>;' in s.split('interrupt-controller@b220000 {',1)[1].split('};',1)[0],'PDC path')
ref=Path('src/arch/arm64/boot/dts/qcom/sm8250.dtsi').read_text()
chk('interrupts-extended = <&pdc 1 IRQ_TYPE_LEVEL_HIGH>;' in ref.split('spmi@c440000 {')[1].split('qcom,ee')[0],'native reference')
post=s.replace(old,new)
(root/'post.dts').write_text(post)
(v/'07-level.patch').write_bytes(''.join(difflib.unified_diff(s.splitlines(True),post.splitlines(True),'a/board.dts','b/board.dts')).encode())
convert(root/'post.dts',root/'post.dtb',True)
newimg=pack('level',root/'post.dtb')
before=parse(orig);after=parse(newimg)
chk(len(newimg)==len(orig) and all(before[x]==after[x] for x in before if x!='dtb'),'other boot components changed')
chk(orig[:576]==newimg[:576] and orig[596:4096]==newimg[596:4096],'header')
diff=[(i,x,y) for i,(x,y) in enumerate(zip(before['dtb'],after['dtb'])) if x!=y]
chk(len(diff)==1 and diff[0][1:]==(1,4),'DTB delta')
unpack(root/'level.img',root/'verify')
convert(root/'verify/dtb',root/'verify.dts')
chk((root/'verify.dts').read_text()==post,'target property')
for n in ('kernel','ramdisk','dtb'): chk((root/'verify'/n).read_bytes()==after[n],'split '+n)
print('PASS DTC and boot roundtrip. RAMDISK/KERNEL identical. DTB delta',diff,sha(after['dtb']))
print('old',len(orig),sha(orig));print('new',len(newimg),sha(newimg))
with (v/'images/07-level-boot.img').open('xb') as f:f.write(newimg)
