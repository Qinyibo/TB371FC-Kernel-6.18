from pathlib import Path
w=Path(__file__).resolve().parent.parent
s=(w/'ninja.sh').read_text()
s=s.replace("sha256sum -c - <<'SHA'","""sha256sum -c - <<'SHA'
106b23aee1908476fbc10b3f3d0f552049c7d2f2f881f27b6a3345698dbfb003  frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp
27e4bb1b06e2e8c08f040f393aef7587304d72b2895e251f893ebb71d8a914fc  frameworks/native/services/surfaceflinger/CompositionEngine/src/RenderSurface.cpp
a0832474622b342c3504117b272edc7f1d97349d371cc4eb2067d29784520e87  frameworks/native/services/surfaceflinger/CompositionEngine/tests/RenderSurfaceTest.cpp""")
s=s.replace('cd external/mesa3d;', 'cd frameworks/native;').replace('/input/driver.patch','/input/sf.patch')
s=s.replace('out/target/product/tb371fc/vendor/lib64/hw/vulkan.freedreno.so','out/target/product/tb371fc/system/bin/surfaceflinger')
s=s.replace('prebuilts/build-tools/linux-x86/bin/ninja -d','PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d')
(w/'inside.sh').write_text(s,newline='\n')
(w/'sf.patch').touch()
