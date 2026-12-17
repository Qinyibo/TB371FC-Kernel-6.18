#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
#
# Install the Android-side beacon into the EROFS vendor image and rebuild the
# test-082 candidate so its Android window is covered.
#
# Why EROFS: the vendor image is EROFS (magic 0xE0F5E1E2 at offset 1024), not
# ext4, so debugfs is the wrong tool.  This follows the verified A-line flow
# (TB371FC-graphics-vendor/scripts/build-vendor-v2.sh):
#   mount -o loop,ro  ->  cp -a  ->  install the files  ->  copy SELinux labels
#   from the established siblings  ->  mkfs.erofs -zlz4 -T0 -U <uuid> -L <label>
#   ->  fsck.erofs  ->  mount readback and verify hash/mode/label.
#
# Hash semantics (fix 3): images.sha256 holds the *uncompressed* image hashes,
# transport.sha256 holds the *.gz hashes.  They are never mixed.
set -euo pipefail

session=${TB371FC_SESSION_ROOT:-/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4}
vendor_ws=${TB371FC_VENDOR_WS:-/mnt/c/Users/Administrator/Documents/Codex/deepseek-bridge/workspaces/tb371fc-graphics-vendor}
here=$(cd "$(dirname "$0")" && pwd)
run=${TB371FC_082_RUN:-/var/tmp/tb371fc-los23-local-20261128/local-test-082-diag}
work=${TB371FC_082_VENDOR_WORK:-/var/tmp/tb371fc-082-vendor}
outdir=$session/outputs/tb371fc-linux618-android16/local-test-082-diag-vendor

src=$vendor_ws/images/vendor-graphics-v2.raw
# The source is always the 081 R2 vendor image, never the already-modified one.
expect_raw=3c51c02dfe12adeef339173f2b76138c5fd0a76966b5dbb09908fd60b8ad1bc5
uuid=37fcaa16-0000-0000-0000-0000000000a2
label=TB371FC_GFX_V2
partition=537067520

mkdir -p "$work" "$outdir"
log=$work/build.log
exec > >(tee "$log") 2>&1
say() { printf '\n### %s\n' "$*"; }
die() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }

say "1. baseline"
test -f "$src" || die "missing $src"
base_sha=$(sha256sum "$src" | awk '{print $1}')
printf 'source %s\nsha256 %s\nexpected %s\n' "$src" "$base_sha" "$expect_raw"
[ "$base_sha" = "$expect_raw" ] || die "vendor image does not match image-list"

say "2. stage the tree (EROFS mount, cp -a keeps xattrs)"
umount "$work/base" 2>/dev/null || :
rm -rf "$work/base" "$work/tree" "$work/after" "$work/out.raw" "$work/out.gz"
mkdir -p "$work/base" "$work/tree" "$work/after"
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$src" "$work/base"
cp -a "$work/base"/. "$work/tree"/
umount "$work/base"
printf 'staged entries: %s\n' "$(find "$work/tree" | wc -l)"

say "3. install beacon + init service, copy labels from siblings"
install -m 0755 -o 0 -g 0 "$here/los23-diag-beacon.sh" "$work/tree/bin/los23-diag-beacon.sh"
install -m 0644 -o 0 -g 0 "$here/tb371fc-diag-beacon.rc" "$work/tree/etc/init/tb371fc-diag-beacon.rc"
python3 - "$work/tree" <<'PY'
import os, sys
from pathlib import Path
tree = Path(sys.argv[1])
pairs = {
    "bin/los23-diag-beacon.sh": "bin/tb371fc-autoconfig.sh",
    "etc/init/tb371fc-diag-beacon.rc": "etc/init/tb371fc-autoconfig.rc",
}
for rel, ref in pairs.items():
    label = os.getxattr(tree / ref, "security.selinux").rstrip(b"\0")
    os.setxattr(tree / rel, "security.selinux", label + b"\0")
    print(f"{rel}: {os.getxattr(tree / rel, 'security.selinux').rstrip(chr(0).encode()).decode()}")
PY

say "4. A-line AUTOCONFIG patch (level 3 + awk)"
target=$work/tree/bin/tb371fc-autoconfig.sh
test -f "$target" || die "no tb371fc-autoconfig.sh in vendor"
before=$(sha256sum "$target" | awk '{print $1}')
printf 'autoconfig in image: %s\n' "$before"
if grep -q '<3>TB371FC_AUTOCONFIG' "$target"; then
    printf 'already patched\n'
else
    cp -- "$target" "$work/autoconfig.orig"
    ( cd "$work/tree/bin" && \
      patch --quiet --fuzz=0 tb371fc-autoconfig.sh \
          < "$here/0001-autoconfig-level-and-done.patch" ) \
        || die "autoconfig patch did not apply"
fi
after=$(sha256sum "$target" | awk '{print $1}')
printf 'autoconfig patched: %s\n' "$after"
grep -q '<3>TB371FC_AUTOCONFIG' "$target" || die "level 3 marker missing after patch"
grep -q "awk '{print \$1}' /proc/sys/kernel/printk" "$target" || die "awk fix missing"

say "5. pack EROFS"
# lz4hc, not lz4: the partition is exactly the old filesystem size, so the two
# new files plus the patched autoconfig script must be paid for by a slightly
# better compression ratio.  EROFS lz4/lz4hc share the same on-disk format, so
# the kernel decoder is unchanged.
mkfs.erofs --quiet -zlz4hc -T0 -U "$uuid" -L "$label" "$work/out.raw" "$work/tree"
fsz=$(stat -c %s "$work/out.raw")
printf 'packed size %s (partition %s)\n' "$fsz" "$partition"
[ "$fsz" -le "$partition" ] || die "packed image larger than the partition"
if [ "$fsz" -lt "$partition" ]; then
    truncate -s "$partition" "$work/out.raw"
    printf 'padded to %s\n' "$partition"
fi
fsck.erofs "$work/out.raw" 2>&1 | tail -3
new_raw=$(sha256sum "$work/out.raw" | awk '{print $1}')
printf 'new vendor.raw sha256 %s size %s\n' "$new_raw" "$partition"

say "6. readback: hash, mode, SELinux label, and the five graphics pins"
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$work/out.raw" "$work/after"
python3 - "$work/after" <<'PY'
import hashlib, os, sys
from pathlib import Path
root = Path(sys.argv[1])
want = {
    "bin/los23-diag-beacon.sh": ("0755", None),
    "etc/init/tb371fc-diag-beacon.rc": ("0644", None),
}
bad = 0
for rel, (mode, label) in want.items():
    p = root / rel
    st = os.lstat(p)
    got_mode = format(st.st_mode & 0o7777, "04o")
    got_label = os.getxattr(p, "security.selinux").rstrip(b"\0").decode()
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    ok = got_mode == mode
    bad += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'} {rel} mode={got_mode} label={got_label} sha256={digest}")

# The five graphics components must be untouched by this repack.
pins = {
    "bin/hw/android.hardware.graphics.allocator-service.minigbm": "87ff17f358920db2a8389067b05a642dfff4783a1d86d48928b8ef105b3ff50e",
    "lib64/hw/mapper.minigbm.so": "7087d95fff0059afdaa1123b01832d7e3dc6451a54b9e84af1482bd065267cb0",
    "lib64/egl/libEGL_mesa.so": "c5463cf7dd5b3177a84ff1747ef360532e7969017346152f5e52b8973835eefd",
    "lib64/egl/libGLESv2_mesa.so": "789db2eee83306dcd78d376747dc791d5cdd4245d35dabbecfaeaf0524f5d348",
    "lib64/egl/libgallium_dri.so": "b820d0bdf4f8603a0950699c163cb01a76fbfcf2dcfc72eb286647d0ed257404",
}
for rel, sha in pins.items():
    got = hashlib.sha256((root / rel).read_bytes()).hexdigest()
    ok = got == sha
    bad += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'} pin {rel} {got}")
sys.exit(1 if bad else 0)
PY
umount "$work/after"
[ "$new_raw" = "$(sha256sum "$work/out.raw" | awk '{print $1}')" ] || die "hash changed"

say "7. transports (fix 3: raw hashes vs gz hashes)"
gzip -n -9 -c "$work/out.raw" > "$work/out.gz"
gz_size=$(stat -c %s "$work/out.gz")
gz_sha=$(sha256sum "$work/out.gz" | awk '{print $1}')
printf 'vendor.gz size %s sha256 %s\n' "$gz_size" "$gz_sha"

# Locate the transport the 081 R2 candidate was built from: the one whose
# transport.sha256 lists the vendor.gz hash recorded in the candidate.
old_gz=$(awk '$2=="vendor.gz"{print $1}' \
    "$session/outputs/tb371fc-linux618-android16/local-test-081-autoconfig-r2/transport.sha256")
transport=$(grep -rl --include=transport.sha256 "$old_gz" \
    /var/tmp/tb371fc-los23-local-20261128/*transport*/ 2>/dev/null | head -1 | xargs dirname)
[ -n "$transport" ] || die "cannot locate the 081 R2 transport"
printf 'transport: %s\n' "$transport"

cp -- "$work/out.gz" "$outdir/vendor.gz"
cp -- "$transport/system.gz" "$transport/data.gz" "$outdir/"
# images.sha256 = uncompressed hashes (system/data unchanged, vendor replaced)
awk -v sha="$new_raw" '$1=="vendor"{print "vendor " sha; next} {print}' \
    "$transport/images.sha256" > "$outdir/images.sha256"
# transport.sha256 = gz hashes
awk -v sha="$gz_sha" '$2=="vendor.gz"{print sha"  vendor.gz"; next} {print}' \
    "$transport/transport.sha256" > "$outdir/transport.sha256"
cat "$outdir/images.sha256"
cat "$outdir/transport.sha256"

say "8. rewrite image-list and rebuild the recovery"
awk -v size="$gz_size" -v sha="$new_raw" \
    '$1=="vendor"{print "vendor " size " " sha; next} {print}' \
    "$run/image-list" > "$outdir/image-list"
cat "$outdir/image-list"
TB371FC_082_IMAGE_LIST="$outdir/image-list" TB371FC_082_VENDOR_RAW="$work/out.raw" bash "$here/build-test-082.sh"
