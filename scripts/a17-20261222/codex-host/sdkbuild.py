from pathlib import Path
w=Path(__file__).parent
a=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')/'turnip/base-inside.sh'
b=a.read_text()
b=b[:b.index('revert_tu=0')]+'''applied=0
checksoong() {
    echo "15346be15f3951b5c6b70fe57f21c8a7a861087e200ad47d8c75232726a9f9dc  build/soong/android/arch.go
61b5b243194addc6318b1c32d7c8c4c6501940bfac11c3395b0a6d8b4f6234f3  build/soong/android/arch_test.go
5f8b4a2f6cf17ae4b493f1db678e7c91d3c131262ceeef71694007149a908601  device/lenovo/tb371fc/device.mk" |sha256sum -c -
}
checksoong
apply_tu() {
    (cd build/soong; git apply --check /input/soong.patch; git apply --whitespace=error /input/soong.patch)
    applied=1
    grep -F 'vulkan.freedreno:64' device/lenovo/tb371fc/device.mk
}
undo_tu() {
    if [ "$applied" = 1 ];then
        (cd build/soong;git apply -R /input/soong.patch) || return 61
    fi
    checksoong && verify_mesa && echo "SOONG_RESTORED=1"
}
'''+b[b.index('    part='):]
b=b[:b.index('build/soong/soong_ui.bash')]+'''export ANDROID_BUILD_TOP=/work SOONG_ONLY=true
build/soong/bin/build_sdk build '{"targets":["-j4","out/target/product/tb371fc/vendor/lib64/hw/vulkan.freedreno.so"]}'
check_board "$edited"
grep -q '"vulkan.freedreno:64"' out/soong/soong.tb371fc.variables
sha256sum "$part/vendor/lib64/hw/vulkan.freedreno.so"
echo "FINISHED $(date -u +%FT%TZ)"
'''
(w/'inside.sh').write_text(b,encoding="utf8",newline="\n")
