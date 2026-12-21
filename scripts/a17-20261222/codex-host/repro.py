from pathlib import Path
import hashlib,tarfile,difflib,subprocess as sp,shutil
w=Path(__file__).parent
work=w/'repro'
base=work/'mesa'
p=Path('<PROJECT_ROOT>')/'TB371FC-Kernel-Evolution/aosp17/patches/mesa-0001-include-turnip-static-drirc.patch'
tar=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'turnip/canonical.tar'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(tar)=='fddf40142337856524b27e54ce52a4ebb0a6240fa0aebcd1b5837e06351b0f5f'
isa='src/compiler/isaspec/isa.py'
with tarfile.open(tar)as obj:
    for name in ('src/freedreno/vulkan/Android.bp','src/util/Android.bp',isa,'src/freedreno/fdl/fd6_view.cc','src/freedreno/fdl/fd6_format_table.c','src/freedreno/vulkan/tu_image.cc','src/freedreno/vulkan/tu_formats.cc'):
        out=base/name
        out.parent.mkdir(exist_ok=True,parents=True)
        out.write_bytes(obj.extractfile('turnip-src/'+name).read())
raw=(base/isa).read_text()
assert sha(base/isa)=='f435e8125f3c0fce867eef59f9a840ff459c6bdb47da102d1af164618bcfe0aa'
after=raw.replace('self.fieldnames = list(set(re.findall(', 'self.fieldnames = list(dict.fromkeys(re.findall(')
assert raw!=after and raw.count('list(set(')==1
patch=''.join(difflib.unified_diff(raw.splitlines(True),after.splitlines(True),'a/'+isa,'b/'+isa))
(w/'isa-order.patch').write_text(patch,newline='\n')
(w/'tu03.patch').write_bytes((w/'isa-order.patch').read_bytes()+(w/'driver.patch').read_bytes())
shutil.copyfile(p,w/'mesa-drirc.patch')
for file in (w/'mesa-drirc.patch',w/'isa-order.patch',w/'driver.patch'):
    for arg in [['--check'],[],['--reverse','--check']]:
        sp.run(['git','-c','core.autocrlf=false','apply',*arg,file],cwd=base,check=True)
    print(file.name,sha(file))
assert sha(base/'src/freedreno/vulkan/Android.bp')=='bf03953e36d83859b65a8fc5ef48672ae0512cd0deb35c2c897ff1421784b61d'
assert sha(base/'src/util/Android.bp')=='aff9c2398ec74a2bdc021567c305759ed4454f3e179a05ec0d69a124a4fc24d4'
print('CONFIRMED project drirc, P010, generator order')
s=(w/'ninja.sh').read_text()
s=s.replace("sha256sum -c - <<'SHA'","""sha256sum -c - <<'SHA'
f435e8125f3c0fce867eef59f9a840ff459c6bdb47da102d1af164618bcfe0aa  external/mesa3d/src/compiler/isaspec/isa.py
bf03953e36d83859b65a8fc5ef48672ae0512cd0deb35c2c897ff1421784b61d  external/mesa3d/src/freedreno/vulkan/Android.bp
aff9c2398ec74a2bdc021567c305759ed4454f3e179a05ec0d69a124a4fc24d4  external/mesa3d/src/util/Android.bp""")
s=s.replace('/input/driver.patch','"$delta"').replace('restore() {','delta=/input/tu03.patch\nif [ "$1" = order ];then delta=/input/isa-order.patch;fi\nrestore() {')
s=s.replace('prebuilts/build-tools/linux-x86/bin/ninja -d','PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d')
s=s.replace('sha256sum "$target"', '''sha256sum "$target"
host=out/soong/.intermediates/external/mesa3d/src/compiler/isaspec/encode_py_binary/linux_glibc_x86_64/encode_py_binary
gen=out/soong/.intermediates/external/mesa3d/src/freedreno/isa/encode.h/gen/src/freedreno/isa/encode.h
src=external/mesa3d/src/freedreno/isa/ir3.xml
d=$(mktemp -d /tmp/r6-ordered.XXXXXX)
sha256sum "$gen"
for n in 1 2 3 4 5;do
   "$host" --xml "$src" --out-h "$d/$n.h"
   sha256sum "$d/$n.h"
   cmp "$gen" "$d/$n.h"
done
echo ORDERED_HEADERS_MATCH
''')
(w/'inside-repro.sh').write_text(s,newline='\n')
