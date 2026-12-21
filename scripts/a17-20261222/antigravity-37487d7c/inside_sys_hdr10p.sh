#!/bin/bash
set -eu -o pipefail
umask 022
test "$(id -u)" = 1000
test "$(awk '/^CapEff:/{print $2}' /proc/self/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/self/status)" = 1
test ! -w /input
cd /work
export OUT_DIR=out LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
echo "ACTION=sys-hdr10p uid=$(id -u) START=$(date -u +%FT%TZ)"

restore() {
    rc=$?
    trap - EXIT
    python3 /input/patch_sys_hdr10p.py --reverse || true
    rm -f /tmp/sys_wrap.ninja
    echo "SYS_HDR10P_RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT

# Adapt W path inside patch_sys_hdr10p.py? Pass patched copy from /input (chroot root IS /work!).
python3 - <<'PY'
from pathlib import Path
src = Path('/input/patch_sys_hdr10p.py').read_text(encoding='utf8')
src = src.replace("W = Path('/var/tmp/role47-01a293b9/ubuntu/work')", "W = Path('/work')")
Path('/tmp/patch_sys_chroot.py').write_text(src, encoding='utf8')
PY
# Update trap to use /tmp/patch_sys_chroot.py
restore() {
    rc=$?
    trap - EXIT
    python3 /tmp/patch_sys_chroot.py --reverse || true
    rm -f /tmp/sys_wrap.ninja /tmp/patch_sys_chroot.py
    echo "SYS_HDR10P_RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT

python3 /tmp/patch_sys_chroot.py /input/st2094_40.h

# Build clean unified diff patch into /tmp/st2094-40-system.patch? Copy to out dir after exit from host!
cat > /tmp/sys_wrap.ninja <<'EOF'
pool local_pool
  depth = 8
pool remote_pool
  depth = 8
pool highmem_pool
  depth = 2
pool midmem_pool
  depth = 4
subninja out/soong/build.tb371fc.ninja
EOF

SF_TARGET=out/soong/.intermediates/frameworks/native/services/surfaceflinger/surfaceflinger/android_arm64_armv8-a/surfaceflinger
# Also try building libtonemap_test if present in ninja graph
prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j10 -f /tmp/sys_wrap.ninja "$SF_TARGET"
ls -la "$SF_TARGET"
sha256sum "$SF_TARGET"
TEST_TARGET=out/soong/.intermediates/frameworks/native/libs/tonemap/tests/libtonemap_test/android_arm64_armv8-a/libtonemap_test
if prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j10 -f /tmp/sys_wrap.ninja "$TEST_TARGET"; then
    ls -la "$TEST_TARGET"
    sha256sum "$TEST_TARGET"
    echo "LIBTONEMAP_TEST_BUILT=1"
else
    echo "LIBTONEMAP_TEST_BUILT=0"
fi
echo "FINISHED $(date -u +%FT%TZ)"
