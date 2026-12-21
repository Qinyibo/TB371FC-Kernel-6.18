#!/bin/bash
set -euo pipefail
cd /work
umask 022
test "$(id -u)" = 1000
test ! -w /input
export ANDROID_BUILD_TOP=/work LC_ALL=C.UTF-8 TMPDIR=/tmp TARGET_PRODUCT=tb371fc TARGET_BUILD_VARIANT=userdebug TARGET_RELEASE=trunk_staging
build/soong/bin/build_sdk build --help |head -80
cd /work/build/soong
export GOCACHE=/tmp/r6-go-cache GOMAXPROCS=4 GOFLAGS='-p=4' GOTOOLCHAIN=local GOPROXY=off PATH=/work/prebuilts/go/linux-x86/bin:$PATH
go version
verify() {
  echo '15346be15f3951b5c6b70fe57f21c8a7a861087e200ad47d8c75232726a9f9dc  android/arch.go
61b5b243194addc6318b1c32d7c8c4c6501940bfac11c3395b0a6d8b4f6234f3  android/arch_test.go'|sha256sum -c -
}
verify
fix=0
restore() {
    rc=$?
    trap - EXIT
    if [ "$fix" = 1 ];then git apply -R /input/bitness.patch;fi
    git apply -R /input/regression.patch
    verify
    echo "RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
git apply --check /input/soong.patch
git apply /input/regression.patch
trap restore EXIT
if go test -count=1 -run '^TestArchProductPackageBitness$' ./android; then
    echo EXPECTED_FAILURE_MISSING
    exit 46
fi
git apply /input/bitness.patch
fix=1
gofmt -d android/arch_test.go android/arch.go |head -30
go test -count=1 -run '^TestArchProductPackageBitness$' -v ./android
go test -count=1 ./android/...
echo ALL_PASSED
