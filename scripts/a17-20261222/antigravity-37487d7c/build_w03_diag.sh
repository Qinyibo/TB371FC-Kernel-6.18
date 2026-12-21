#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=/var/tmp/kstack-37487d7c/graph.qBgJCc
N=/root/ack-net.A9YKhA
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w03-build
mkdir -p "$OUT"
W=/var/tmp/w03diag-$$
mkdir -p "$W/upper" "$W/work" "$W/mnt"
cleanup() {
    umount "$W/mnt/proc" 2>/dev/null || true
    umount "$W/mnt" 2>/dev/null || true
    rm -rf "$W"
}
trap cleanup EXIT

# Layer overlay read-only over K2 upper + base lower, with fresh writable upper
mount -t overlay overlay -o "lowerdir=$SRC_GRAPH/upper:$N,upperdir=$W/upper,workdir=$W/work" "$W/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$W/mnt/proc"

# Patch ONLY drivers/watchdog/qcom-wdt.c
python3 - "$W/mnt/build/src/drivers/watchdog/qcom-wdt.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()
anchor1 = '#define QCOM_WDT_ENABLE\t\tBIT(0)\n'
rep1 = anchor1 + '\nstatic bool arm_at_probe;\nmodule_param(arm_at_probe, bool, 0444);\n'
assert s.count(anchor1) == 1, 'anchor1'
s = s.replace(anchor1, rep1, 1)

anchor2 = '\tif (qcom_wdt_is_running(&wdt->wdd)) {\n\t\tqcom_wdt_start(&wdt->wdd);\n\t\tset_bit(WDOG_HW_RUNNING, &wdt->wdd.status);\n\t}\n'
rep2 = (
    '\t{\n'
    '\t\tint running = qcom_wdt_is_running(&wdt->wdd);\n\n'
    '\t\tif (arm_at_probe || running) {\n'
    '\t\t\tqcom_wdt_start(&wdt->wdd);\n'
    '\t\t\tset_bit(WDOG_HW_RUNNING, &wdt->wdd.status);\n'
    '\t\t}\n'
    '\t\tdev_info(dev, "TB371FC_WDT arm_at_probe=%d was_running=%d timeout=%u pretimeout=%u\\n",\n'
    '\t\t\t arm_at_probe, running, wdt->wdd.timeout, wdt->wdd.pretimeout);\n'
    '\t}\n'
)
assert s.count(anchor2) == 1, 'anchor2'
s = s.replace(anchor2, rep2, 1)
open(p, 'w').write(s)
PY
diff -u "$N/build/src/drivers/watchdog/qcom-wdt.c" "$W/mnt/build/src/drivers/watchdog/qcom-wdt.c" > "$OUT/qcom-wdt-arm-at-probe.patch" || true

# Build incremental Image.gz in exact K2 environment
cat > "$W/mnt/build/w03_make.sh" <<'EOF'
#!/bin/sh
set -eu
set -o pipefail
export HOME=/root LC_ALL=C ARCH=arm64 LLVM=1 PKG_CONFIG_PATH=/opt/cert/pkg
export PATH=/opt/host-check:/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026"
export KBUILD_BUILD_VERSION=4 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
cd /build
test "$(pahole --version)" = v1.22
clang --version | grep r596125
test "$(cat out/include/config/kernel.release)" = '6.18.65-tb371fc-android16-firststage'
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config' | sha256sum -c -
make -C /build/src -j12 O=/build/out ARCH=arm64 LLVM=1 \
    HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld \
    "KCFLAGS=-Werror -fdebug-prefix-map=/build/=/tb371fc/" \
    "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" \
    "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" \
    "PAHOLE_FLAGS=--btf_gen_floats -j1" \
    drivers/watchdog/qcom-wdt.o Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w03-kernel-id
echo W03_BUILT
EOF
chmod +x "$W/mnt/build/w03_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w03_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -30 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w03-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W03_KBUILD_DONE
