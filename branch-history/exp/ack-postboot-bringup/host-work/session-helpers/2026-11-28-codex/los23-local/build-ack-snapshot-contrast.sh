#!/usr/bin/env bash
set -euo pipefail

repo=${1:?pass the WSL path to the project checkout}
run=${2:?pass a fresh output path on WSL ext4}
backup=${3:?pass the verified same-device recovery backup path}
variant=${4:-atomic-skip}
case $variant in atomic-skip|queue-skip|command-trace) ;; *) exit 2 ;; esac
baseline=/var/tmp/tb371fc-los23-local-20261128/local-test-149-boot-completed
build=/var/tmp/ack-61865-build
src=$build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
out=$build/out
clang=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
carrier=/var/tmp/tb371fc-overnight-20261128
asset=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno
mkboot=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
test "$(id -u)" -eq 0
test "$(stat -c %s "$backup")" -eq 104857600
printf '%s  %s\n' 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7 "$backup" | sha256sum -c -
test ! -e "$run"
mkdir "$run"
mkdir "$run/"{src-upper,src-work,out-upper,out-work,payload}
(cd "$baseline/payload"; sha256sum -c SHA256SUMS)
cp -a "$baseline/payload/." "$run/payload/"
cmp "$out/arch/arm64/boot/Image" "$run/payload/Image"
cp "$out/Module.symvers" "$run/Module.symvers.baseline"
cp "$out/.config" "$run/kernel.config"

unshare --mount --propagation private bash -s -- "$run" "$src" "$out" "$clang" "$variant" <<'BUILD'
set -euo pipefail
run=$1 src=$2 out=$3 clang=$4 variant=$5
mount -t overlay overlay -o "lowerdir=$src,upperdir=$run/src-upper,workdir=$run/src-work" "$src"
mount -t overlay overlay -o "lowerdir=$out,upperdir=$run/out-upper,workdir=$run/out-work" "$out"
file=drivers/gpu/drm/msm/disp/msm_disp_snapshot_util.c
marker='TB371FC_SNAP step=atomic-skipped'
if [ "$variant" != atomic-skip ]; then
    file=drivers/gpu/drm/msm/disp/msm_disp_snapshot.c
    marker='TB371FC_SNAP queue-skipped caller='
fi
target=$src/$file
cp "$target" "$run/snapshot-source.baseline"
python3 - "$target" "$variant" <<'PY'
from pathlib import Path
import sys

target = Path(sys.argv[1])
original = target.read_text()
if sys.argv[2] == 'atomic-skip':
    before = '\tpr_err("TB371FC_SNAP step=atomic\\n");\n\tmsm_disp_capture_atomic_state(disp_state);'
    after = '''\tpr_err("TB371FC_SNAP step=atomic-skipped\\n");
\tktime_get_real_ts64(&disp_state->time);'''
    definition = 'static void msm_disp_capture_atomic_state('
    if original.count(definition) != 1:
        raise SystemExit('Unexpected baseline atomic state helper')
    original = original.replace(definition, 'static void __maybe_unused msm_disp_capture_atomic_state(')
else:
    before = '\tkthread_queue_work(kms->dump_worker, &kms->dump_work);'
    after = '''\tif (of_machine_is_compatible("lenovo,tb371fc")) {
\t\tpr_err("TB371FC_SNAP queue-skipped caller=%pS\\n", (void *)_RET_IP_);
\t\treturn;
\t}
''' + before
    anchor = '#include '
    original = original.replace(anchor, '#include <linux/of.h>\n' + anchor, 1)
if original.count(before) != 1:
    raise SystemExit('Unexpected baseline snapshot implementation')
target.write_text(original.replace(before, after, 1))
PY
diff -u --label "a/$file" --label "b/$file" \
    "$run/snapshot-source.baseline" "$target" > "$run/snapshot-contrast.patch" || test "$?" -eq 1
if [ "$variant" = command-trace ]; then
    file=drivers/gpu/drm/msm/dsi/dsi_host.c
    target=$src/$file
    cp "$target" "$run/dsi-source.baseline"
    python3 - "$target" <<'PY'
from pathlib import Path
import sys

target = Path(sys.argv[1])
source = target.read_text()
anchor = '\t/* TB371FC 121: silenced DMATX pre */'
if source.count(anchor) != 1:
    raise SystemExit('Unexpected baseline DSI transmit helper')
trace = '''\tif (len == 4 && msg->tx_len && msg->tx_buf)
\t\tpr_err("TB371FC_DCS host=%d type=%#x opcode=%#x tx_len=%zu pid=%d comm=%s\\n",
\t\t       msm_host->id, msg->type, ((const u8 *)msg->tx_buf)[0],
\t\t       msg->tx_len, current->pid, current->comm);
'''
target.write_text(source.replace(anchor, trace, 1))
PY
    diff -u --label "a/$file" --label "b/$file" \
        "$run/dsi-source.baseline" "$target" > "$run/dsi-command-trace.patch" || test "$?" -eq 1
    marker=TB371FC_DCS
fi
export PATH="$clang:$PATH"
make -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j4 Image \
    drivers/mmc/host/sdhci-msm.ko \
    drivers/gpu/drm/panel/panel-novatek-nt36523.ko \
    drivers/video/backlight/tb371fc-ktz8866.ko 2>&1 | tee "$run/build.log"
cmp "$out/.config" "$run/kernel.config"
cmp "$out/Module.symvers" "$run/Module.symvers.baseline"
cp "$out/arch/arm64/boot/Image" "$run/payload/Image"
cp "$out/Module.symvers" "$run/Module.symvers"
strings "$run/payload/Image" | grep -F "$marker" > "$run/image-marker.txt"
gzip -dc "$run/payload/initramfs.cpio.gz" | cpio --to-stdout -i bin/sdhci-msm.ko > "$run/sdhci-msm.ko"
gzip -dc "$run/payload/initramfs.cpio.gz" | cpio --to-stdout -i bin/panel-novatek-nt36523.ko > "$run/panel-novatek-nt36523.ko"
gzip -dc "$run/payload/initramfs.cpio.gz" | cpio --to-stdout -i bin/tb371fc-ktz8866.ko > "$run/tb371fc-ktz8866.ko"
for module in "$out/"{drivers/mmc/host/sdhci-msm,drivers/gpu/drm/panel/panel-novatek-nt36523,drivers/video/backlight/tb371fc-ktz8866}.ko; do
    test -s "$run/${module##*/}"
    diff -u <(/sbin/modprobe --show-modversions "$run/${module##*/}" | LC_ALL=C sort) \
        <(/sbin/modprobe --show-modversions "$module" | LC_ALL=C sort)
    test "$(/sbin/modinfo -F vermagic "$run/${module##*/}")" = "$(/sbin/modinfo -F vermagic "$module")"
done
(cd "$run"; sha256sum -- ./*.ko > modules.sha256)
BUILD

cmp "$out/arch/arm64/boot/Image" "$baseline/payload/Image"
(cd "$run/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkboot"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$run/tb371fc-android16-firststage.img
bash "$repo/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$asset/tb371fc-reboot" "$carrier/r108-v37/out/arch/arm64/boot/Image" \
    "$backup" "$carrier/probe-base/s1/bin/busybox" "$asset/out/usr/gen_init_cpio" \
    "$mkboot" /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot "$run/payload" "$image"
python3 "$repo/scripts/extract-tb371fc-qemu-inputs.py" "$image" "$run/readback"
for path in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "$run/payload/$path" "$run/readback/$path"
done
test "$(stat -c %s "$image")" -lt 104857600
sha256sum "$image" | tee "$run/recovery.sha256"
