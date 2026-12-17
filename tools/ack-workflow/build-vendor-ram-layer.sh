#!/bin/bash
set -euo pipefail
usage()
{
    echo "Usage: $0 STOCK_VENDOR VERIFIED_DIAGNOSTIC_VENDOR OUTPUT_DIR [--native-misc] [--pdb-path-perms]" >&2
}
if (( $# < 3 || $# > 5 )); then
    usage
    exit 2
fi
native_misc=0
pdb_path_perms=0
if (( $# > 3 )); then
    for option in "${@:4}"; do
        case $option in
            --native-misc) (( ! native_misc )) || { usage; exit 2; }; native_misc=1 ;;
            --pdb-path-perms) (( ! pdb_path_perms )) || { usage; exit 2; }; pdb_path_perms=1 ;;
            *) usage; exit 2 ;;
        esac
    done
fi
if (( pdb_path_perms && ! native_misc )); then
    echo "$0: --pdb-path-perms requires --native-misc" >&2
    exit 2
fi
if (( pdb_path_perms )); then
    patch_helper=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)/patch-tb371fc-autoconfig.py
    test -f "$patch_helper" || {
        echo "$0: missing fixture patch helper: $patch_helper" >&2
        exit 1
    }
fi
stock=$(realpath -e -- "$1")
candidate=$(realpath -e -- "$2")
out=$(realpath -e -- "$3")
test ! -e "$out/vendor-overlay.erofs"
printf '%s  %s\n' b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016 "$stock" \
    860d4db8e35ab7a3ef587753916831ab6b552e5a9bf04e07248265d699d5858d "$candidate" | sha256sum -c
w=$(mktemp -d /tmp/tb371fc-vendor-ram.XXXXXX)
cleanup() {
    for dir in vendor vendor layer donor; do
        if mountpoint -q "$w/$dir"; then umount "$w/$dir"; fi
    done
    if [[ $w == /tmp/tb371fc-vendor-ram.* ]]; then rm -rf -- "$w"; fi
}
trap cleanup EXIT
for dir in vendor layer donor stage; do mkdir "$w/$dir"; done
mount -t erofs -o ro,loop "$stock" "$w/vendor"
mount -t erofs -o ro,loop "$candidate" "$w/donor"
mkdir "$w/stage/etc"
python3 -B - "$w/donor" "$w/stage" <<'PY'
import os
from pathlib import Path
import shutil
import sys

source, target = (Path(p) for p in sys.argv[1:])
for relative in (".", "etc"):
    info = (source / relative).stat()
    os.chown(target / relative, info.st_uid, info.st_gid)
    shutil.copystat(source / relative, target / relative)
PY
(cd "$w/donor"; cp -a --parents etc/fstab.qcom etc/fstab.tb371fc etc/ueventd.rc "$w/stage")
if (( native_misc )); then
    python3 -B - "$w/stage/etc/fstab.qcom" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
original = path.read_bytes()
updated, count = re.subn(rb"(?m)^/dev/block/bootdevice/by-name/misc(?=[ \t]+/misc[ \t])",
                         b"/dev/block/by-name/misc", original)
if count != 1:
    raise SystemExit("Expected exactly one legacy /misc record")
path.write_bytes(updated)
PY
    touch -r "$w/donor/etc/fstab.qcom" "$w/stage/etc/fstab.qcom"
fi
if (( pdb_path_perms )); then
    python3 -B "$patch_helper" "$w/donor" "$w/stage"
fi
mkfs.erofs --quiet --preserve-mtime --mount-point=/vendor "$w/vendor-overlay.erofs" "$w/stage"
mount -t erofs -o ro,loop "$w/vendor-overlay.erofs" "$w/layer"
mount -t overlay overlay -o "ro,lowerdir=$w/layer:$w/vendor" "$w/vendor"
findmnt -n -o FSTYPE,OPTIONS --target "$w/vendor"
python3 -B - "$w/vendor" "$w/donor" "$w/stage" "$native_misc" "$pdb_path_perms" <<'PY'
import hashlib
import os
from pathlib import Path
import stat
import sys

def fingerprint(path):
    info = path.lstat()
    values = (info.st_mode, info.st_uid, info.st_gid,
              sorted((key, os.getxattr(path, key, follow_symlinks=False))
                     for key in os.listxattr(path, follow_symlinks=False)))
    if stat.S_ISREG(info.st_mode):
        with path.open("rb") as source:
            return (*values, hashlib.file_digest(source, "sha256").digest())
    if stat.S_ISLNK(info.st_mode):
        return (*values, os.readlink(path))
    return values

def inventory(root):
    return {str(path.relative_to(root)): fingerprint(path)
            for path in (root, *root.rglob("*"))}

mounted, donor = (inventory(Path(p)) for p in sys.argv[1:3])
if sys.argv[4] == "1":
    for name in ("etc/fstab.qcom", "etc/fstab.tb371fc"):
        staged = fingerprint(Path(sys.argv[3]) / name)
        if staged[:-1] != donor[name][:-1]:
            raise SystemExit(f"Metadata changed for {name}")
        donor[name] = staged
if sys.argv[5] == "1":
    name = "bin/tb371fc-autoconfig.sh"
    staged = fingerprint(Path(sys.argv[3]) / name)
    if name not in donor:
        raise SystemExit(f"Donor missing {name}")
    if staged[:-1] != donor[name][:-1]:
        raise SystemExit(f"Metadata changed for {name}")
    donor[name] = staged
if mounted != donor:
    diffs = sorted(k for k in mounted.keys() | donor.keys() if mounted.get(k) != donor.get(k))
    raise SystemExit(f"Overlay differences ({len(diffs)}): {diffs[:12]}")
print(f"Overlay matched {len(donor)} entries (bytes, owner, mode and xattrs)")
PY
read -r first < <(stat -c %i "$w/vendor/etc/fstab.qcom")
test "$first" = "$(stat -c %i "$w/vendor/etc/fstab.tb371fc")"
install -m0644 "$w/vendor-overlay.erofs" "$out"
(cd "$out"; sha256sum vendor-overlay.erofs > SHA256SUMS; wc -c vendor-overlay.erofs; cat SHA256SUMS)
