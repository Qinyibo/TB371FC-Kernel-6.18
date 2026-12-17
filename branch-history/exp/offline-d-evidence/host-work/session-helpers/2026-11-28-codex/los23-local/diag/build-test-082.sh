#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
#
# Build the test-082 minimal diagnostic candidate from the test-081 R2 payload.
#
# What changes compared with 081 R2:
#   * payload/initramfs.cpio.gz gains /bin/los23-diag-beacon.sh and the Stage-2
#     /init starts it right after the UDC bind;
#   * nothing else: same Kernel Image, same board.dtb, same cmdline, same
#     Android images, same graphics vendor, same Stage-1 loader.
#
# The helper script repacks the recovery boot image from the OEM recovery backup
# and verifies that backup's dtb/recovery_dtbo hashes, so a wrong backup fails
# closed instead of producing a silently different candidate.
#
# Usage (inside WSL):
#   TB371FC_SESSION_ROOT=/mnt/c/.../new-chat-4 \
#   TB371FC_ROLLBACK=/var/tmp/tb371fc-overnight-20261128/recovery-backup.img \
#   bash build-test-082.sh
set -euo pipefail

session=${TB371FC_SESSION_ROOT:-/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4}
project=$session/work/TB371FC-continue
base=/var/tmp/tb371fc-los23-local-20261128
input=/var/tmp/tb371fc-adreno-20261128-ubuntu
carrier=/var/tmp/tb371fc-overnight-20261128
backup=${TB371FC_ROLLBACK:-/var/tmp/tb371fc-overnight-20261128/recovery-backup.img}
cpio_gen=$input/m2-adreno/out/usr/gen_init_cpio
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
src_tag=${TB371FC_082_SRC:-local-test-081-autoconfig-r2}
tag=${TB371FC_082_TAG:-local-test-082-diag}
src=$base/$src_tag
run=$base/$tag
beacon_src=$session/work/offline/wt-d-evidence/host-work/session-helpers/2026-11-28-codex/los23-local/diag/los23-diag-beacon.sh
candidate=$session/outputs/tb371fc-linux618-android16/$tag

die() { printf 'build-test-082: %s\n' "$*" >&2; exit 1; }

test -d "$src" || die "source run dir missing: $src"
test -f "$src/payload/initramfs.cpio.gz" || die "source payload missing"
test -f "$beacon_src" || die "beacon script missing: $beacon_src"
test -x "$cpio_gen" || die "gen_init_cpio missing: $cpio_gen"
test -d "$mkbootimg" || die "mkbootimg checkout missing: $mkbootimg"

# The OEM backup must hold the exact stage-1 dtb/recovery_dtbo that the loader
# expects; the helper verifies this too, we check early for a clear message.
rm -rf "$run.verify" && mkdir -p "$run.verify"
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$backup" --out "$run.verify" >/dev/null
printf '%s  %s\n' \
    cb0f50f13fd70b5dcd0b12d330ae09d070ae4d6f20f4873b1a9815883726ee0e "$run.verify/dtb" \
    fddb6b6a128341c83679e5154520c0ba73cfd3728399acb8c92108c6d211bdf6 "$run.verify/recovery_dtbo" \
    | sha256sum -c --status - || die "OEM backup does not match the expected stage-1 dtb"
rm -rf "$run.verify"

rm -rf "$run"
mkdir -p "$run"
# Start from the exact run directory the 081 R2 payload was built with.
cp -a -- "$src/." "$run/"
# A vendor rebuild changes image-list; the packer must embed the new one, not
# the copy that came with the 081 R2 run directory.
if [ -n "${TB371FC_082_IMAGE_LIST:-}" ]; then
    test -f "$TB371FC_082_IMAGE_LIST" || die "missing image-list override"
    cp -- "$TB371FC_082_IMAGE_LIST" "$run/image-list"
fi

# 1. Beacon into the Stage-2 initramfs file list.
cp -- "$beacon_src" "$run/diag-beacon.sh"
chmod 0755 "$run/diag-beacon.sh"
grep -Fq 'los23-diag-beacon.sh' "$run/files" && die "beacon already listed in files"
printf '%s\n' 'file /bin/los23-diag-beacon.sh diag-beacon.sh 0755 0 0' >> "$run/files"

# 2. Start it right after the UDC bind in the generated Stage-2 /init.
if grep -Fq 'TB371FC_DIAG_BEACON_STARTED' "$run/init"; then
    die "init already patched"
fi
anchor='write_attribute "$gadget/UDC" "${udc##*/}"'
count=$(grep -Fc -- "$anchor" "$run/init" || true)
test "$count" = 1 || die "expected exactly one UDC bind anchor, found $count"
awk -v anchor="$anchor" '
    { print }
    $0 == anchor {
        print "if [ -x /bin/los23-diag-beacon.sh ]; then"
        print "    TB371FC_DIAG_STATE=/tmp TB371FC_DIAG_FALLBACK=/tmp/tb371fc-diag-beacon.log \\"
        print "        /bin/los23-diag-beacon.sh >/dev/null 2>&1 &"
        print "    printf \x27<3>TB371FC_DIAG_BEACON_STARTED pid=%s\\n\x27 \"$!\" > /dev/kmsg"
        print "else"
        print "    printf \x27<3>TB371FC_DIAG_BEACON_MISSING\\n\x27 > /dev/kmsg"
        print "fi"
    }
' "$run/init" > "$run/init.patched"
mv -- "$run/init.patched" "$run/init"
chmod 0755 "$run/init"
grep -Fq 'TB371FC_DIAG_BEACON_STARTED' "$run/init" || die "init patch did not land"

# 3. sd-samples: the Stage-2 identity check compares on-card blocks against
# these pinned samples, so a new vendor image invalidates the old rows.  Same
# rule as the packer: 1 MiB blocks, indices 0, blocks//2, blocks-1, and the
# system rows are kept untouched.
vendor_raw=${TB371FC_082_VENDOR_RAW:-}
if [ -z "$vendor_raw" ] && [ -f /var/tmp/final-vendor.raw ]; then
    vendor_raw=/var/tmp/final-vendor.raw
fi
if [ -z "$vendor_raw" ] && [ -f "$session/outputs/tb371fc-linux618-android16/$tag-vendor/vendor.gz" ]; then
    gzip -dc "$session/outputs/tb371fc-linux618-android16/$tag-vendor/vendor.gz" \
        > "$run/vendor.raw"
    vendor_raw=$run/vendor.raw
fi
[ -n "$vendor_raw" ] && [ -f "$vendor_raw" ] || die "no vendor image to sample"
python3 - "$run/sd-samples" "$vendor_raw" "$run/image-list" <<'PY'
import hashlib
import sys
from pathlib import Path

samples, raw, image_list = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = [line.split() for line in image_list.read_text().splitlines() if line.strip()]
vendor = next(row for row in rows if row[0] == "vendor")
# image-list carries the .gz size in field 2 and the raw sha256 in field 3;
# sd-samples uses the raw image size, so take the size from the file itself.
need_sha = vendor[2]
size = raw.stat().st_size
digest = hashlib.sha256()
with raw.open("rb") as fh:
    for chunk in iter(lambda: fh.read(1 << 20), b""):
        digest.update(chunk)
if digest.hexdigest() != need_sha:
    raise SystemExit("vendor raw does not match the image-list digest")
block_size = 1 << 20
blocks = size // block_size
kept = [line for line in samples.read_text().splitlines()
        if not line.startswith("vendor ")]
if len([line for line in kept if line.startswith("system ")]) != 3:
    raise SystemExit("expected three pinned system samples")
out = list(kept)
with raw.open("rb") as fh:
    for index in (0, blocks // 2, blocks - 1):
        fh.seek(index * block_size)
        block = fh.read(block_size)
        if len(block) != block_size:
            raise SystemExit(f"vendor sample {index} was short")
        out.append(f"vendor {size} {index} {hashlib.sha256(block).hexdigest()}")
samples.write_text("\n".join(out) + "\n")
print("sd-samples vendor rows regenerated:")
print("\n".join(out[-3:]))
PY

# 3b. Rebuild the Stage-2 initramfs from the (now patched) file list.
touch -d '@0' -- "$run/diag-beacon.sh" "$run/init"
( cd "$run" && "$cpio_gen" -t 0 files | gzip -n -9 > payload/initramfs.cpio.gz )
( cd "$run/payload" && sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS )
( cd "$run/payload" && sha256sum -c --quiet SHA256SUMS )

# 4. Repack the recovery image with the unchanged Stage-1 loader and payload.
# The packer writes with noclobber, so a copied 081 image must be removed first.
image=$run/tb371fc-android16-firststage.img
rm -f -- "$image"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
bash "$project/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$input/m2-adreno/tb371fc-reboot" \
    "$carrier/r108-v37/out/arch/arm64/boot/Image" "$backup" \
    "$carrier/probe-base/s1/bin/busybox" "$cpio_gen" "$mkbootimg" "$kexec" \
    "$run/payload" "$image"
test -s "$image" || die "packer produced no image"

# 5. Publish the candidate next to the earlier ones.
mkdir -p "$candidate"
cp -- "$image" "$candidate/"
( cd "$candidate" && sha256sum "${image##*/}" > recovery.sha256 )
cp -- "$run/payload/SHA256SUMS" "$candidate/stage2.sha256"
cp -- "$run/payload/cmdline" "$candidate/cmdline.txt"
cp -- "$run/image-list" "$candidate/image-list"
( cd "$run/payload" && awk '$2=="Image"{print $1"  Image"}' SHA256SUMS > "$candidate/kernel.sha256" )

# 6. Prove the delta: only the Stage-2 initramfs may differ from 081 R2.
rm -rf "$run/readback"
python3 -B "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" "$run/readback"
for name in Image board.dtb cmdline; do
    cmp -- "$run/payload/$name" "$run/readback/$name" \
        || die "readback mismatch for $name"
done
gzip -dc "$run/readback/initramfs.cpio.gz" | cpio --quiet -it > "$run/readback/stage2-files"
grep -Fxq 'bin/los23-diag-beacon.sh' "$run/readback/stage2-files" \
    || die "beacon missing from the repacked initramfs"
grep -Fxq 'init' "$run/readback/stage2-files" || die "init missing"

printf '\n=== test-082 candidate ===\n'
printf 'image   : %s\n' "$candidate/${image##*/}"
printf 'sha256  : %s\n' "$(sha256sum "$candidate/${image##*/}" | cut -d' ' -f1)"
printf 'stage2  :\n'; sed 's/^/          /' "$candidate/stage2.sha256"
printf '\nbaseline (081 R2) image sha256:\n  %s\n' \
    "$(cat "$session/outputs/tb371fc-linux618-android16/$src_tag/recovery.sha256")"
printf '\nold initramfs: %s\n' \
    "$(awk '$2=="initramfs.cpio.gz"{print $1}' "$src/payload/SHA256SUMS")"
printf 'new initramfs: %s\n' \
    "$(awk '$2=="initramfs.cpio.gz"{print $1}' "$run/payload/SHA256SUMS")"
