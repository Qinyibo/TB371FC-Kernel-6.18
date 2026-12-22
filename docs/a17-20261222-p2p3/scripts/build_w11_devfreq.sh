#!/bin/sh
set -eu
set -o pipefail
SRC_GRAPH=<BASE_OVERLAY_GRAPH>
N=<ACK_BUILD_ROOT>
DIAG=<PROJECT_ROOT>/live-1221-01a2965a-w08/hang-diag
OUT="$DIAG/w11devfreq-build"
mkdir -p "$OUT"
W=/var/tmp/w11devfreq-$$
mkdir -p "$W/upper" "$W/work" "$W/mnt"
cleanup() {
    umount "$W/mnt/proc" 2>/dev/null || true
    umount "$W/mnt" 2>/dev/null || true
    rm -rf "$W"
}
trap cleanup EXIT

mount -t overlay overlay -o "lowerdir=$SRC_GRAPH/upper:$N,upperdir=$W/upper,workdir=$W/work" "$W/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$W/mnt/proc"

# Keep proven W07 DPU teardown + W10-FINAL early firmware scanout halt intact
patch -N "$W/mnt/build/src/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c" "$DIAG/w07-build/dpu-kms-w07-clean.patch"
patch -N "$W/mnt/build/src/drivers/gpu/drm/msm/msm_mdss.c" "$DIAG/w10final-build/msm-mdss-w10-halt-fw-scanout.patch"

# Minimal native GPU devfreq tuning for 144 Hz responsiveness + wider hysteresis
python3 - "$W/mnt/build/src/drivers/gpu/drm/msm/msm_gpu_devfreq.c" <<'PY'
import sys

p = sys.argv[1]
s = open(p).read()

def rep1(a, b):
    global s
    assert s.count(a) == 1, f'anchor mismatch: {a!r}'
    s = s.replace(a, b, 1)

rep1('\t.polling_ms = 50,\n', '\t.polling_ms = 20,\n')
rep1('\tpriv->gpu_devfreq_config.upthreshold = 50;\n',
     '\tpriv->gpu_devfreq_config.upthreshold = 45;\n')
rep1('\tpriv->gpu_devfreq_config.downdifferential = 10;\n',
     '\tpriv->gpu_devfreq_config.downdifferential = 12;\n')

open(p, 'w').write(s)
PY

diff -u "$N/build/src/drivers/gpu/drm/msm/msm_gpu_devfreq.c" "$W/mnt/build/src/drivers/gpu/drm/msm/msm_gpu_devfreq.c" > "$OUT/msm-gpu-devfreq-w11.patch" || true

cat > "$W/mnt/build/w11_make.sh" <<'EOF'
#!/bin/sh
set -eu
set -o pipefail
export HOME=/root LC_ALL=C ARCH=arm64 LLVM=1 PKG_CONFIG_PATH=/opt/cert/pkg
export PATH=/opt/host-check:/clang-r596125/bin:/usr/bin:/bin:/usr/sbin:/sbin
export KBUILD_BUILD_TIMESTAMP="Fri Dec 11 12:34:53 CST 2026"
export KBUILD_BUILD_VERSION=5 KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=builder
export SOURCE_DATE_EPOCH=1796963693
cd /build
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config' | sha256sum -c -
make -C /build/src -j16 O=/build/out ARCH=arm64 LLVM=1 \
    HOSTCC=/usr/lib/llvm21/bin/clang HOSTCXX=/usr/lib/llvm21/bin/clang++ HOSTLD=/usr/bin/ld.lld \
    "KCFLAGS=-Werror -fdebug-prefix-map=/build/=/tb371fc/" \
    "KAFLAGS=-fdebug-prefix-map=/build/=/tb371fc/" \
    "CC_COMPAT=clang --target=arm-linux-gnueabi -fdebug-prefix-map=/build/=/tb371fc/" \
    "PAHOLE_FLAGS=--btf_gen_floats -j1" \
    drivers/gpu/drm/msm/msm_mdss.o \
    drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o \
    drivers/gpu/drm/msm/msm_gpu_devfreq.o \
    Image.gz
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers' | sha256sum -c -
llvm-readelf -n out/vmlinux | grep -m1 'Build ID:' > /build/w11-kernel-id
! llvm-nm out/vmlinux | grep -qE 'w09p_|w09e_|w09c_|w08_dump_fail|w08_write_sde54'
echo W11_BUILT_CLEAN
EOF
chmod +x "$W/mnt/build/w11_make.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$W/mnt" /bin/sh /build/w11_make.sh > "$OUT/kbuild.log" 2>&1 || { tail -60 "$OUT/kbuild.log"; exit 1; }
tail -10 "$OUT/kbuild.log"
for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
    cmp "$W/mnt/build/out/$f" "$N/build/out/$f"
done
cp "$W/mnt/build/out/arch/arm64/boot/Image.gz" "$OUT/Image.gz"
cp "$W/mnt/build/w11-kernel-id" "$OUT/build-id"
cat "$OUT/build-id"
sha256sum "$OUT/Image.gz"
echo W11_KBUILD_DONE
