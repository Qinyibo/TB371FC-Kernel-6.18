"""Repack only the kernel payload with AOSP mkbootimg, verify both extrations."""
from pathlib import Path
import sys,tempfile,zlib,subprocess as sp,struct,json
Q=Path(__file__).resolve().parent
P=Q.parent/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from boot_read import parse,sha,cpio,chk
from boot_pack import unpack
b0=P/'images/07-level-boot.img'
orig=b0.read_bytes()
chk(sha(orig)=='5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0' and len(orig)==31657984,'control')
a=parse(orig)
chk(sha(a['dtb'])=='9d059e3dc4bbb8645341c639d5ca33601f747a7da1563cb2c21e84081e90bc16','PDC level')
chk(len(list(cpio(zlib.decompress(a['ramdisk'],31))))==196,'ramdisk')
kernel=Path('out/arch/arm64/boot/Image.gz').resolve()
raw=zlib.decompress(kernel.read_bytes(),31)
chk(raw==kernel.with_suffix('').read_bytes(),'Image.gz')
old=zlib.decompress(a['kernel'],31)
chk(b'Linux version 6.18.65-tb371fc-android16-firststage ' in raw,'release')
chk(raw[56:60]==old[56:60]==b'ARM\x64','arm64')
chk(b'lenovo,tb371fc-dsi-phy-7nm\0' in raw,'PHY')
chk(b'Disabled firmware scanout' in raw,'DPU')
chk(b'nf_ct_gre_keymap_add\0' in raw,'GRE')
chk(b'cls_bpf\0' in raw or b'cls_bpf_classify' in Path('out/System.map').read_bytes(),'cls_bpf')
cfg=Path('out/.config').read_bytes()
chk(sha(cfg)=='9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3','config')
chk(zlib.decompress(raw.split(b'IKCFG_ST',1)[1],31)==cfg,'kernel config')
chk(Path('out/Module.symvers').read_bytes() and sha(Path('out/Module.symvers').read_bytes())=='95b02c89b4be8203612558360a8340f8c3a82cf8ddf01a50e27dc5570528547e','symbols')
print('old',len(orig),sha(orig))
with tempfile.TemporaryDirectory(dir=Path.cwd()) as td:
 d=Path(td);args=unpack(b0,d/'orig')
 def make(label,file):
  opt=args.copy();opt[opt.index('--kernel')+1]=str(file)
  out=d/(label+'.img')
  sp.run([sys.executable,'-B',P/'host/mkbootimg.py',*opt,'-o',out],check=True)
  img=out.read_bytes()
  h=parse(img)
  chk(h['ramdisk']==a['ramdisk'] and h['dtb']==a['dtb'],'not kernel only')
  chk(img[:8]==orig[:8] and img[12:576]==orig[12:576] and img[596:4096]==orig[596:4096],'header fields')
  chk(len(img)<=100663296 and not len(img)%4096,'size')
  unpack(out,d/label)
  for n in ('kernel','ramdisk','dtb'):chk((d/label/n).read_bytes()==h[n],'unpack '+n)
  return img
 chk(make('empty',d/'orig/kernel')==orig,'empty drift')
 one=make('one',kernel);two=make('two',kernel)
 chk(one==two and parse(one)['kernel']==kernel.read_bytes(),'nondeterministic')
 print('new',len(one),sha(one),'Image',sha(raw),'gzip',sha(kernel.read_bytes()))
 print('PASS empty identical, 2 equal repacks, only kernel and generated header fields change')
 dest=Q/('NET35-'+sha(one)[:8]+'.img')
 if dest.exists():chk(dest.read_bytes()==one,'conflict')
 else:
  with dest.open('xb') as f:f.write(one)
 chk(dest.read_bytes()==one,'host verification')
 print(dest.name)
