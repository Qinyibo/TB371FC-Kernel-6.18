from pathlib import Path
w=Path(__file__).parent.parent
text=(w/'sf.patch').read_text()
tests=text[text.index('--- a/services/surfaceflinger/CompositionEngine/tests/'):]
assert 'RenderSurface.cpp' not in tests and 'gpuVirtualDisplayKeepsHighPrecisionRgb' in tests
(w/'sf-tests-only.patch').write_text(tests,newline='\n')
s=(w/'inside-sf.sh').read_text().replace('out/target/product/tb371fc/system/bin/surfaceflinger','out/target/product/tb371fc/data/nativetest64/libcompositionengine_test/libcompositionengine_test')
(w/'inside-sftest.sh').write_text(s,newline='\n')
(w/'inside.sh').write_text(s.replace('/input/sf.patch','/input/sf-tests-only.patch'),newline='\n')
