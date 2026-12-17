#!/usr/bin/env bash
# Offline-only targeted repair; needs root in Linux/WSL to preserve EROFS/xattrs.
set -euo pipefail
[[ $# == 5 ]] || { echo "usage: build USB_BOOT_281 VENDOR_186 GEN_INIT_CPIO REPO_ROOT OUT"; exit 2; }
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
boot=$(realpath -e "$1"); donor=$(realpath -e "$2"); gen=$(realpath -e "$3"); repo=$(realpath -e "$4"); out=$(realpath -m "$5")
[[ ! -e "$out" ]]
printf '%s  %s\n' ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112 "$boot" | sha256sum -c
printf '%s  %s\n' f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76 "$donor" | sha256sum -c
w=$(mktemp -d /var/tmp/tb371fc-usbr1.XXXXXX)
cleanup(){ for n in check layer vendor; do if mountpoint -q "$w/$n"; then umount "$w/$n"; fi; done; }
trap cleanup EXIT
mkdir "$w"/{check,layer,vendor,stage}
cd "$w"
PYTHONDONTWRITEBYTECODE=1 python3 - "$boot" "$here" <<'PY'
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[2])
from pack_usb_r1 import split
b=Path(sys.argv[1]).read_bytes()
Path("old.gz").write_bytes(split(b)[2])
PY
gzip -dc old.gz | cpio --quiet -i --to-stdout bin/vendor-overlay.erofs > old.erofs
printf '%s  %s\n' 3f439880eb853b4c4be11edab8f947567bcf270c44f09bfecc82a04bff064f61 old.erofs | sha256sum -c
mount -t erofs -o ro,loop "$donor" vendor
mount -t erofs -o ro,loop old.erofs layer
cp -a layer/. stage/
rel=etc/init/hw/init.target.rc
printf '%s  %s\n' 7892bda550b67dfa86e5e740b99fd7174c870600f7d7fb618dfa3d2ea63048b7 "vendor/$rel" | sha256sum -c
[[ ! -e "stage/$rel" ]]
mkdir -p stage/etc/init/hw
chmod --reference=vendor/etc/init stage/etc/init; chown --reference=vendor/etc/init stage/etc/init
chmod --reference=vendor/etc/init/hw stage/etc/init/hw; chown --reference=vendor/etc/init/hw stage/etc/init/hw
for n in etc/init etc/init/hw; do
  if val=$(getfattr --only-values -n security.selinux "vendor/$n" 2>/dev/null | tr -d '\000') && [[ -n "$val" ]]; then
    setfattr -n security.selinux -v "$val" "stage/$n"
  fi
  touch -r "vendor/$n" "stage/$n"
done
cp -a "vendor/$rel" "stage/$rel"
python3 - "stage/$rel" <<'PY'
from pathlib import Path
import sys
f=Path(sys.argv[1]); b=f.read_bytes()
for src in (b'    setprop vendor.usb.controller a600000.dwc3\n',
            b'    setprop vendor.usb.controller ${persist.vendor.usb.controller.default}\n'):
    if b.count(src)!=1: raise ValueError('unexpected vendor action')
    b=b.replace(src,b'    setprop vendor.usb.controller a600000.usb\n',1)
f.write_bytes(b)
PY
touch -r "vendor/$rel" "stage/$rel"
mkfs.erofs --quiet -T 0 -U 6748c537-6540-4451-864c-2a8717ced0e1 --mount-point=/vendor new.erofs stage
mount -t erofs -o ro,loop new.erofs check
cmp "stage/$rel" "check/$rel"
test "$(stat -c '%u:%g %a' "vendor/$rel")" = "$(stat -c '%u:%g %a' "check/$rel")"
cmp <(getfattr --only-values -n security.selinux "vendor/$rel" 2>/dev/null) <(getfattr --only-values -n security.selinux "check/$rel" 2>/dev/null)
for f in bin/tb371fc-autoconfig.sh etc/fstab.qcom etc/fstab.tb371fc etc/ueventd.rc; do cmp "layer/$f" "check/$f"; done
test check/etc/fstab.qcom -ef check/etc/fstab.tb371fc
diff -u "vendor/$rel" "check/$rel" > "$out.target.diff" || [[ $? == 1 ]]
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" old.gz "$gen" new.gz --replace "bin/vendor-overlay.erofs=$w/new.erofs"
for f in init fstab.tb371fc android-init bin/tb371fc-android-guard; do
    gzip -dc old.gz | cpio --quiet -i --to-stdout "$f" > "$w/old-item"
    gzip -dc new.gz | cpio --quiet -i --to-stdout "$f" | cmp - "$w/old-item"
done
gzip -dc new.gz | cpio --quiet -i --to-stdout bin/vendor-overlay.erofs | cmp - new.erofs
python3 -B "$here/pack_usb_r1.py" "$boot" "$w/new.gz" "$out"
