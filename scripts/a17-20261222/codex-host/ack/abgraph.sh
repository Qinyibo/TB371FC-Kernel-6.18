#!/bin/sh
set -eu
set -o pipefail
test "$PARENT" != "$(readlink /proc/self/ns/mnt)"
test "$$" -eq 1
mount -t overlay overlay -o "lowerdir=$N,upperdir=$A/upper,workdir=$A/work" "$A/mnt"
M="$A/mnt"
mount -t proc -o nosuid,nodev,noexec proc "$M/proc"
cd "$M/build"
cp "$W/abmake.sh" kmake.sh
T=drivers/usb/typec/tcpm/tcpm.c
cmp "src/$T" "$REF/check/$T"
cmp "src/$DPU/dpu_encoder.c" "$REF/check/$DPU/dpu_encoder.c"
for p in "$L"/role03/000[12]-*.patch "$L"/role03b/0003-*.patch; do
    (cd src && patch --no-backup-if-mismatch -F0 -p1 < "$p")
done
cmp "src/$T" "$REF/tcpm.checked.c"
run_build(){
 tag=$1
 mkdir "$A/$tag"
 echo "PHASE $tag $(date -u +%FT%TZ)"
 env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$M" /bin/sh /build/kmake.sh "$tag" > "$A/$tag/kbuild.log" 2>&1 || {
   rc=$?; tail -21 "$A/$tag/kbuild.log";return "$rc"; }
 tail -7 "$A/$tag/kbuild.log"
 for f in .config Module.symvers modules.order modules.builtin include/config/kernel.release; do cmp "out/$f" "$N/build/out/$f";done
 cmp "src/$T" "$REF/tcpm.checked.c"
 cmp "src/$DPU/dpu_encoder.c" "$REF/check/$DPU/dpu_encoder.c"
 cp "$tag-tcpm.ko" "$A/$tag/tcpm.ko"
 cp "$tag-kernel-id" "$A/$tag/build-id"
 cp "$tag-catalog.txt" "$A/$tag/catalog.txt"
 cp out/arch/arm64/boot/Image.gz out/Module.symvers out/.config "out/$DPU/dpu_hw_dspp.o" "out/$DPU/dpu_crtc.o" "$A/$tag/"
 cat "$tag-kernel-id"
}
control_check(){
 cmp "$A/$1/Image.gz" "$N/build/out/arch/arm64/boot/Image.gz"
 cmp out/arch/arm64/boot/Image "$N/build/out/arch/arm64/boot/Image"
 for f in dpu_crtc dpu_hw_dspp dpu_rm dpu_hw_ctl dpu_hw_catalog dpu_encoder;do cmp "out/$DPU/$f.o" "$N/build/out/$DPU/$f.o";done
 grep '6d796a725c9275a926b50edfbbf6e5ea2dc2e498' "$A/$1/build-id"
}
delta(){
    (cd src && patch --no-backup-if-mismatch -F0 -p1 "$1" < "$W/$2.patch" && sha256sum -c "$W/$3.sha256")
}
(cd src && sha256sum -c "$W/base.sha256")
run_build control
control_check control
echo CONTROL_EXACT
delta -N 0001-dpu-linear-ab30 ab30
run_build ab30
if cmp -s "$A/control/Image.gz" "$A/ab30/Image.gz";then exit 72;fi
cmp "$A/ab30/tcpm.ko" "$A/control/tcpm.ko"
cmp "$A/ab30/dpu_crtc.o" "$A/control/dpu_crtc.o"
echo AB30_BUILT
delta -R 0001-dpu-linear-ab30 base
run_build reverse
control_check reverse
echo REVERSE_EXACT
delta -N 0001-dpu-linear-ab30 ab30
run_build repeat
for f in Image.gz Module.symvers .config dpu_crtc.o tcpm.ko build-id catalog.txt; do cmp "$A/ab30/$f" "$A/repeat/$f";done
echo REPEAT_EXACT
sync -f "$A/ab30/Image.gz"
echo KERNEL_GRAPH_DONE
