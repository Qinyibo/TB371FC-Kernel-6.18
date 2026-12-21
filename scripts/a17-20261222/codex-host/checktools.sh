#!/bin/bash
set -euo pipefail
test "$(id -u)" = 1000
test ! -w /input
cd /work
export TARGET_PRODUCT=tb371fc TARGET_RELEASE=trunk_staging TARGET_BUILD_VARIANT=userdebug
export OUT_DIR=out BUILD_NUMBER=eng LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
export BUILD_DATETIME=1796885727 GOMAXPROCS=4 SOONG_NINJA=ninja
export GIT_TERMINAL_PROMPT=0 PYTHONDONTWRITEBYTECODE=1
targets=(out/host/linux-x86/bin/checkvintf out/host/linux-x86/bin/host_init_verifier)
PATH=/work/prebuilts/build-tools/path/linux-x86:/work/out/.path prebuilts/build-tools/linux-x86/bin/ninja -d keepdepfile -d keeprsp -o usesphonyoutputs=yes -w dupbuild=err -w missingdepfile=err -j4 -w missingoutfile=err "${targets[@]}" -f out/combined-tb371fc.ninja
sha256sum "${targets[@]}"
echo TOOLS_OK
