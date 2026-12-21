from pathlib import Path
w=Path(__file__).parent
orig=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'kernel/make23.sh'
src=orig.read_text().replace('control|dither|reverse|repeat','control|owner|gc|reverse|repeat')
src=src[:src.index('if [ "$1" = control ]; then')]+'''if [ "$1" = control ]; then
    touch "src/$DPU/dpu_crtc.c" "src/$DPU/dpu_rm.c" "src/$DPU/dpu_hw_dspp.c" "src/$DPU/dpu_hw_catalog.c" "src/$DPU/dpu_hw_ctl.c"
    build "$TCP.o"
fi
build "$DPU/dpu_crtc.o" "$DPU/dpu_hw_dspp.o" "$DPU/dpu_rm.o" "$DPU/dpu_hw_ctl.o" "$DPU/dpu_hw_catalog.o"
'''+src[src.index('build Image.gz modules'):]
src=src[:src.index('llvm-objdump')]+'''llvm-objdump -dr "out/$DPU/dpu_hw_dspp.o" > "/build/$1-gamma.asm"
echo "BUILT_$1"
'''
(w/'kmake.sh').write_text(src,encoding='utf8',newline='\n')
