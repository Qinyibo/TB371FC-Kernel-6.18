from pathlib import Path
import shutil,difflib
w=Path(__file__).parent
src=w/'probe';dst=w/'mixed'
dst.mkdir(exist_ok=True)
for n in ['DriverRun.java','AndroidManifest.xml','HdrSample.java','display.c','build.sh','color.comp']:shutil.copyfile(src/n,dst/n)
before=(src/'color.c').read_text()
after=before.replace('VkSamplerCreateInfo si={ST(SAMPLER_CREATE_INFO),.pNext=&cv,.magFilter=filter,.minFilter=filter,','''VkFilter luma=filter==VK_FILTER_NEAREST?VK_FILTER_LINEAR:VK_FILTER_NEAREST;
    VkSamplerCreateInfo si={ST(SAMPLER_CREATE_INFO),.pNext=&cv,.magFilter=luma,.minFilter=luma,''')
after=after.replace('    REQUIRE(fmt.formatProperties.optimalTilingFeatures&VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT);','''    REQUIRE(fmt.formatProperties.optimalTilingFeatures&VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT);
    REQUIRE(fmt.formatProperties.optimalTilingFeatures&fmt.formatProperties.linearTilingFeatures&
            VK_FORMAT_FEATURE_SAMPLED_IMAGE_YCBCR_CONVERSION_SEPARATE_RECONSTRUCTION_FILTER_BIT);
    LOG("CHROMA_FILTER independent=1 luma=opposite");''')
assert 'magFilter=luma' in after and 'opposite' in after
(dst/'color.c').write_text(after,newline='\n')
(dst/'change.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),'a/color.c','b/color.c')),newline='\n')
base=(w/'compile-color.sh').read_text().replace('/work/probe','/work/mixed').replace('H=/var/tmp/tu23-01a2965a-r6/color','H=/var/tmp/tu23-01a2965a-r6/mixed')
base=base.replace('exec 7<"$U/graph.lock"','exec 7<"$H"')
base=base.replace('cp "$U/ubuntu/work/out/soong/.intermediates/external/deqp-deps/glslang/glslangValidator/linux_glibc_x86_64/glslangValidator" "$H/"','cmp "$H/color.comp" /var/tmp/tu23-01a2965a-r6/color/color.comp\ncp /var/tmp/tu23-01a2965a-r6/color/color.h "$H/"')
base=base.replace('./glslangValidator -V -o color.h --vn color_spv color.comp && ','')
assert '/ubuntu/work' not in base
(w/'compile-mixed.sh').write_text(base,newline='\n')
