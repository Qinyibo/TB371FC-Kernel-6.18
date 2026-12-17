#!/usr/bin/env bash
# Input arguments: golden boot, RC19h physical vendor, slot A board overlay,
# kernel output, platform file_contexts, empty work directory.
set -euo pipefail
src=$(realpath "$(dirname "$0")")
boot=$(realpath "$1")
vendor=$(realpath "$2")
dtbo=$(realpath "$3")
k=$(realpath "$4")
plat=$(realpath "$5")
mkdir "$6"
cd "$6"
sha256sum -c <<SUMS
f99c4cdeb5c897f30a78e9ff73f052070f91d14a7e1b17efad24babeca0a9cdc  $boot
f06f4f3c61c025e851fd5816414cb77965f112780fb96c8cc6547633c5a5471c  $vendor
46facb3023b16bc5d2677ab027fb0f2c3c79f2235f1d8a0a588f0607aa64ebbc  $k/sound/soc/qcom/snd-soc-qcom-sdw.ko
SUMS
unpack_bootimg --boot_img "$boot" --out orig --format=mkbootimg > args
gzip -dc orig/kernel | cmp - "$k/arch/arm64/boot/Image"
mkdir -p rd physical/vendor old stage/vendor check/vendor
(cd rd; gzip -dc ../orig/ramdisk | cpio -idm --quiet --no-absolute-filenames)
cmp "$k/include/config/kernel.release" <(echo 6.18.65-tb371fc-android16-firststage)
cleanup() {
    for m in check/vendor old physical/vendor; do
        if mountpoint -q "$m"; then umount "$m"; fi
    done
}
trap cleanup EXIT
mount -o loop,ro -t erofs "$vendor" physical/vendor
mount -o loop,ro -t erofs rd/bin/vendor-overlay.erofs old
python3 "$src/audit-labels.py" physical/vendor
cmp old/firmware/tfa98xx_QS.cnt physical/vendor/firmware/tfa98xx_QS.cnt
for f in snd-soc-tfa98xx tb371fc_firstcard_listen; do
    modinfo -F vermagic "physical/vendor/lib/modules/$f.ko" | grep -F "$(cat "$k/include/config/kernel.release") "
done
# Keep only unrelated dependencies until the M2 vendor migration.
tar -C old --exclude='./etc/init/init.tb371fc.audio.rc' \
    --exclude='./etc/init/init.tb371fc.video.rc' \
    --exclude='./etc/vintf/manifest/android.hardware.media.c2-v4l2.xml' \
    --exclude='./tb371fc-c2-v4l2' --exclude='./lib/hw/audio.primary.kona.so' \
    --exclude='./lib/modules/tb371fc_firstcard_listen.ko' \
    --exclude='./lib/modules/snd-soc-tfa98xx.ko' --exclude='./firmware/tfa98xx_QS.cnt' \
    --exclude='./etc/tb371fc-boot-media/qs-card.ko' \
    --exclude='./etc/tb371fc-boot-media/qs-tfa.ko' -cf - . | tar -C stage/vendor -xpf -
umount old
python3 "$src/prepare.py"
bash -n rd/init
bash -n stage/vendor/etc/tb371fc-boot-media/start.sh
(cd stage/vendor/etc/tb371fc-boot-media; sha256sum -c SHA256SUMS)
cat "$plat" physical/vendor/etc/selinux/vendor_file_contexts > contexts
python3 "$src/audit-labels.py" stage/vendor contexts > labeling.log
mkfs.erofs -zlz4hc -T 1230768000 --mount-point=/vendor new.erofs stage/vendor > mkfs.log
fsck.erofs new.erofs
mount -o loop,ro -t erofs new.erofs check/vendor
python3 "$src/audit-labels.py" check/vendor
diff -qr --no-dereference stage/vendor check/vendor
install -m 0644 new.erofs rd/bin/vendor-overlay.erofs
install -m 0644 "$k/sound/soc/qcom/snd-soc-qcom-sdw.ko" rd/lib/modules/adsp/
dtc -@ -I dts -O dtb -o capture.dtbo "$src/../../../../patches/tb371fc/audio-qs-a17/tb371fc-wcd938x-capture.dts"
fdtoverlay -i orig/dtb -o audio.dtb capture.dtbo
fdtoverlay -i audio.dtb -o after-abl.dtb "$dtbo"
apr=/soc@0/remoteproc@17300000/glink-edge/apr
test "$(fdtget -tu after-abl.dtb "$apr/service@4/dais/dai@78" reg)" = 120
test "$(fdtget -tu after-abl.dtb "$apr/service@4/dais/dai@6e" reg)" = 110
test "$(fdtget -tu after-abl.dtb "$apr/service@7/dais/dai@1" direction)" = 1
(cd rd; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -o -H newc --reproducible | gzip -n -9 > ../ramdisk)
python3 - <<'PY'
from pathlib import Path
import subprocess, shlex
args = shlex.split(Path('args').read_text())
for name, value in [('--dtb','audio.dtb'),('--ramdisk','ramdisk')]:
    args[args.index(name)+1] = value
subprocess.run(['mkbootimg', *args, '-o','boot-m1.img'],check=True)
PY
unpack_bootimg --boot_img boot-m1.img --out verify --format=mkbootimg > check.args
sed 's@verify/@orig/@g' check.args | cmp - args
cmp orig/kernel verify/kernel
cmp ramdisk verify/ramdisk
cmp audio.dtb verify/dtb
test "$(stat -c %s boot-m1.img)" -le 100663296
stat -c '%s bytes' boot-m1.img
sha256sum boot-m1.img
