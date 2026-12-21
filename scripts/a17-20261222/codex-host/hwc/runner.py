from pathlib import Path
import hashlib
w=Path(__file__).parent.parent
base=w/'hwc/base'
hashes=[hashlib.sha256(f.read_bytes()).hexdigest()+'  external/drm_hwcomposer/'+f.relative_to(base).as_posix()for f in sorted(base.rglob('*')) if f.is_file()]
s=(w/'ninja.sh').read_text()
s=s.replace("sha256sum -c - <<'SHA'","sha256sum -c - <<'SHA'\n"+'\n'.join(hashes))
s=s.replace('cd external/mesa3d;', 'cd external/drm_hwcomposer;').replace('/input/driver.patch','/input/target.patch')
s=s.replace('out/target/product/tb371fc/vendor/lib64/hw/vulkan.freedreno.so','out/target/product/tb371fc/vendor/bin/hw/android.hardware.composer.hwc3-service.drm')
s=s.replace('prebuilts/build-tools/linux-x86/bin/ninja -d','PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d')
s=s.replace("sha256sum -c - <<'SHA'","""sha256sum -c - <<'SHA'
220ae86713115e2139f379b717dfae7c7e70ab2532f9745cdfd3993c2f1cb1d8  external/drm_hwcomposer/drm/DrmDisplayPipeline.cpp
7df71696a9dd01dad60fe9ca9f621b32e56b7fb68bc2c7b46e0f31188ddef648  external/drm_hwcomposer/drm/DrmAtomicStateManager.cpp
0a87689cb7024824ad10a9074c29516d8b3e4cd6a48dd55570d2f81c947b344f  external/drm_hwcomposer/compositor/CompositionPlanner.h
52b31dd5638cee1e29c881d988fa1750211c0eb34cc37be10ae098c4a423a0a4  /input/hwc-original.patch""")
s=s.replace('/input/target.patch','"$delta"').replace('[ "$1" != base ]','[ "$1" != clean ]')
s=s.replace('restore() {','delta=/input/hwc-original.patch\nif [ "$1" = target ];then delta=/input/hwc-full.patch;fi\nrestore() {')
(w/'hwc-full.patch').write_bytes((w/'hwc-original.patch').read_bytes()+(w/'target.patch').read_bytes())
(w/'inside-hwc.sh').write_text(s,newline='\n')
