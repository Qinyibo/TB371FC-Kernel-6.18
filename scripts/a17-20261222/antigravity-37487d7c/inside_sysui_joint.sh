#!/bin/bash
set -eu -o pipefail
umask 022
test "$(id -u)" = 1000
test "$(awk '/^CapEff:/{print $2}' /proc/self/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/self/status)" = 1
test ! -w /input
cd /work
export TARGET_PRODUCT=tb371fc TARGET_RELEASE=trunk_staging TARGET_BUILD_VARIANT=userdebug
export OUT_DIR=out BUILD_NUMBER=eng LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
export BUILD_DATETIME=1796885727 GOMAXPROCS=4 SOONG_NINJA=ninja
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
KT=frameworks/base/packages/SystemUI/src/com/android/systemui/statusbar/pipeline/shared/ui/composable/StatusBarRoot.kt
CLEAN_SHA=3a99d559ff69cf376a2f125a65f24f19fd75c53118b439591b8407af3670034d
JOINT_SHA=0067cfdc8ab1f9ecff6c82c3a12136578e6febfe84682d3f35a59bf1ec2593e2
echo "ACTION=sysui-joint uid=$(id -u) START=$(date -u +%FT%TZ)"
echo "$CLEAN_SHA  $KT" | sha256sum -c -
a05=0; a06=0; a07=0
restore() {
    rc=$?
    trap - EXIT
    cd /work
    if [ "$a07" = 1 ]; then (cd frameworks/base; git apply --reverse /input/07-after-05-06b.patch); fi
    if [ "$a06" = 1 ]; then (cd frameworks/base; git apply --reverse /input/06b-after-05.patch); fi
    if [ "$a05" = 1 ]; then (cd frameworks/base; git apply --reverse /input/05-forward-pointer-membership.patch); fi
    echo "$CLEAN_SHA  $KT" | sha256sum -c -
    echo "RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT
(cd frameworks/base; git apply --check /input/05-forward-pointer-membership.patch; git apply /input/05-forward-pointer-membership.patch)
a05=1
(cd frameworks/base; git apply --check /input/06b-after-05.patch; git apply /input/06b-after-05.patch)
a06=1
(cd frameworks/base; git apply --check /input/07-after-05-06b.patch; git apply /input/07-after-05-06b.patch)
a07=1
echo "$JOINT_SHA  $KT" | sha256sum -c -
target=out/soong/.intermediates/frameworks/base/packages/SystemUI/SystemUI/android_common/SystemUI.apk
PATH=/work/prebuilts/jdk/jdk21/linux-x86/bin:/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d keepdepfile -d keeprsp -o usesphonyoutputs=yes -w dupbuild=warn -w missingdepfile=err -j4 -w missingoutfile=err "$target" -f out/combined-tb371fc.ninja
sha256sum "$target"
echo "FINISHED $(date -u +%FT%TZ)"
