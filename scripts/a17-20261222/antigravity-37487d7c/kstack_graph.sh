#!/bin/sh
set -eu
set -o pipefail
test "$PARENT" != "$(readlink /proc/self/ns/mnt)"
test "$$" -eq 1
mount -t overlay overlay -o "lowerdir=$N,upperdir=$A/upper,workdir=$A/work" "$A/mnt"
M="$A/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$M/proc"
cd "$M/build"
cp "$S/kstack_make.sh" kstack_make.sh
T=drivers/usb/typec/tcpm/tcpm.c
cmp "src/$T" "$REF/check/$T"
cmp "src/$DPU/dpu_encoder.c" "$REF/check/$DPU/dpu_encoder.c"
for p in "$L"/role03/000[12]-*.patch "$L"/role03b/0003-*.patch; do
    (cd src && patch --no-backup-if-mismatch -F0 -p1 < "$p")
done
cmp "src/$T" "$REF/tcpm.checked.c"
run_build() {
    tag=$1
    mkdir "$A/$tag"
    echo "PHASE $tag $(date -u +%FT%TZ)"
    env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$M" /bin/sh /build/kstack_make.sh "$tag" > "$A/$tag/kbuild.log" 2>&1 || {
        rc=$?; tail -30 "$A/$tag/kbuild.log"; return "$rc";
    }
    tail -8 "$A/$tag/kbuild.log"
    for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do
        cmp "out/$f" "$N/build/out/$f"
    done
    cmp "src/$T" "$REF/tcpm.checked.c"
    cp "$tag-tcpm.ko" "$A/$tag/tcpm.ko"
    cp "$tag-kernel-id" "$A/$tag/build-id"
    cp "$tag-catalog.txt" "$A/$tag/catalog.txt"
    cp "$tag-dither.asm" "$A/$tag/dither.asm"
    cp "$tag-gamma.asm" "$A/$tag/gamma.asm"
    cp out/arch/arm64/boot/Image.gz out/Module.symvers out/.config "$A/$tag/"
    cat "$tag-kernel-id"
    sha256sum "$A/$tag/Image.gz"
}
(cd src && sha256sum -c "$W/base.sha256")
# 1) Verify AB30 reproduces byte-for-byte against live boot-ab30-01.img kernel
(cd src && patch --no-backup-if-mismatch -F0 -p1 < "$W/0001-dpu-linear-ab30.patch")
run_build ab30
echo 'b288453863e3800dae323809c2971d9a3e55c78fdf7bfed949005287cc4769cf  '"$A/ab30/Image.gz" | sha256sum -c -
echo AB30_EXACT
# 2) K1: AB30 + 8-bpc pingpong spatial dither
(cd src && patch --no-backup-if-mismatch -F0 -p1 < "$S/dither-8bpc.patch")
run_build ab30_dither
if cmp -s "$A/ab30/Image.gz" "$A/ab30_dither/Image.gz"; then exit 71; fi
test "$(grep -c '41423330' "$A/ab30_dither/catalog.txt")" = 2
echo K1_DITHER_BUILT
# 3) K2: AB30 + 8-bpc pingpong spatial dither + DSPP GC (GAMMA_LUT 1024)
(cd src && patch --no-backup-if-mismatch -F0 -p1 < "$GC/0001-dpu-mixer-dspp.patch")
(cd src && patch --no-backup-if-mismatch -F0 -p1 < "$GC/0002-dpu-sm8250-gamma.patch")
run_build ab30_dither_gc
if cmp -s "$A/ab30_dither/Image.gz" "$A/ab30_dither_gc/Image.gz"; then exit 72; fi
test "$(grep -c '41423330' "$A/ab30_dither_gc/catalog.txt")" = 2
grep -F 'dpu_setup_dspp_gc>:' "$A/ab30_dither_gc/gamma.asm" | head -1
echo K2_GC_BUILT
sync -f "$A/ab30_dither_gc/Image.gz"
echo KSTACK_DONE
