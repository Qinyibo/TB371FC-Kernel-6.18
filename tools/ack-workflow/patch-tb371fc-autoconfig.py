#!/usr/bin/env python3
"""Install the test-257 PDB parent permission fix into the RAM vendor layer.

The donor file is the exact verified diagnostic payload (tb371fc-autoconfig.before.sh,
SHA-256 801a9ec9805333418ae406547a3db8d98152c89bb7fbd2977e65bf71f8103eaf).
The patch only adds a guarded permission step around the existing synthetic PDB
loop; every source anchor must match byte-for-byte and exactly once.

Usage: patch-tb371fc-autoconfig.py DONOR_VENDOR_ROOT STAGE_ROOT
"""

import hashlib
import os
from pathlib import Path
import stat
import sys

PINNED_SHA256 = "801a9ec9805333418ae406547a3db8d98152c89bb7fbd2977e65bf71f8103eaf"
RELATIVE = Path("bin/tb371fc-autoconfig.sh")

TARGET_ANCHOR = b"PDB_TARGET=$PDB_BLOCK/by-name/frp\n"
APPLY_ANCHOR = b"apply_pdb()\n{\n"

REUSE_ANCHOR = (
    b'                        step_ok pdb "already attached -> $existing ($backing)"\n'
    b"                        return\n"
)

FRESH_ANCHOR = (
    b'    ln -sfn "$loop" "$PDB_TARGET" || { step_fail pdb "symlink failed"; return; }\n'
    b'    step_ok pdb "$PDB_TARGET -> $loop ($(stat -c \'%a:%u:%g\' "$loop"))"\n'
)

PATH_PERMS_FUNCTIONS = b"""\
PDB_TARGET=$PDB_BLOCK/by-name/frp

# The isolated RAM fixture exposes a real by-name directory under /dev.
# SystemServer must be able to traverse its two parents, but only after proving
# that this is that fixture.  Never chmod the target symlink: the parents are
# real directories containing only the fixture path.
pdb_only_entry()
{
    _pdb_dir=$1
    _pdb_want=$2
    _pdb_seen=0
    for _pdb_entry in "$_pdb_dir"/* "$_pdb_dir"/.[!.]* "$_pdb_dir"/..?*; do
        if [ ! -e "$_pdb_entry" ] && [ ! -L "$_pdb_entry" ]; then
            continue
        fi
        [ "${_pdb_entry##*/}" = "$_pdb_want" ] || return 1
        _pdb_seen=$((_pdb_seen + 1))
    done
    [ "$_pdb_seen" -eq 1 ]
}

pdb_has_scratch_data()
{
    case "$(cat /sys/class/block/loop6/loop/backing_file 2>/dev/null)" in
        /tb371fc-test-data.img|'/tb371fc-test-data.img (deleted)') return 0 ;;
        *) return 1 ;;
    esac
}

pdb_path_perms()
{
    _pdb_loop=$1
    _pdb_number=${_pdb_loop#/dev/block/loop}
    case "$_pdb_number" in ''|*[!0-9]*) return 1 ;; esac
    [ -b "$_pdb_loop" ] && [ ! -L "$_pdb_loop" ] &&
        [ "$(stat -c '%a:%u:%g' "$_pdb_loop")" = 660:0:1000 ] || return 1
    [ -L "$PDB_TARGET" ] && [ "$(readlink -f "$PDB_TARGET")" = "$_pdb_loop" ] || return 1
    case "$(cat "/sys/class/block/loop$_pdb_number/loop/backing_file" 2>/dev/null)" in
        /data/local/tmp/tb371fc-pdb.*/pdb-test.raw) ;;
        *) return 1 ;;
    esac
    for _pdb_parent in "$PDB_BLOCK" "$PDB_BLOCK/by-name"; do
        [ -d "$_pdb_parent" ] && [ ! -L "$_pdb_parent" ] || return 1
        case "$(stat -c '%a:%u:%g' "$_pdb_parent")" in
            700:0:0|710:0:1000) ;;
            *) return 1 ;;
        esac
    done
    pdb_only_entry "$PDB_BLOCK" by-name && pdb_only_entry "$PDB_BLOCK/by-name" frp || return 1
    chown 0:1000 "$PDB_BLOCK/by-name" "$PDB_BLOCK" &&
        chmod 0710 "$PDB_BLOCK/by-name" "$PDB_BLOCK" || return 1
    [ "$(stat -c '%a:%u:%g' "$PDB_BLOCK")" = 710:0:1000 ] &&
        [ "$(stat -c '%a:%u:%g' "$PDB_BLOCK/by-name")" = 710:0:1000 ]
}
"""

APPLY_REPLACEMENT = (
    APPLY_ANCHOR
    + b'    pdb_has_scratch_data || { step_fail pdb "RAM data fixture not found"; return; }\n'
)

REUSE_REPLACEMENT = (
    b'                        pdb_path_perms "$existing" || { step_fail pdb "path perms failed"; return; }\n'
    + REUSE_ANCHOR
)

FRESH_REPLACEMENT = (
    b'    ln -sfn "$loop" "$PDB_TARGET" || { step_fail pdb "symlink failed"; return; }\n'
    b'    pdb_path_perms "$loop" || { step_fail pdb "path perms failed"; return; }\n'
    b'    step_ok pdb "$PDB_TARGET -> $loop ($(stat -c \'%a:%u:%g\' "$loop"))"\n'
)

PATCHES = (
    (TARGET_ANCHOR, PATH_PERMS_FUNCTIONS),
    (APPLY_ANCHOR, APPLY_REPLACEMENT),
    (REUSE_ANCHOR, REUSE_REPLACEMENT),
    (FRESH_ANCHOR, FRESH_REPLACEMENT),
)


def fail(message):
    raise SystemExit(f"patch-tb371fc-autoconfig: {message}")


def patch_bytes(original, label):
    actual = hashlib.sha256(original).hexdigest()
    if actual != PINNED_SHA256:
        fail(f"{label}: SHA-256 {actual} != pinned {PINNED_SHA256}; refusing to patch")
    for number, (anchor, _) in enumerate(PATCHES, 1):
        count = original.count(anchor)
        if count != 1:
            first = anchor.splitlines()[0].decode("utf-8", "backslashreplace")
            fail(f"{label}: source anchor {number} matched {count} times, "
                 f"expected exactly 1 ({first!r}); refusing to patch")
    patched = original
    for anchor, replacement in PATCHES:
        patched = patched.replace(anchor, replacement, 1)
    if patched == original:
        fail(f"{label}: patch produced no change")
    return patched


def copy_xattrs(source, target):
    for name in os.listxattr(source, follow_symlinks=False):
        value = os.getxattr(source, name, follow_symlinks=False)
        try:
            os.setxattr(target, name, value, follow_symlinks=False)
        except OSError as error:
            fail(f"{target}: cannot preserve xattr {name!r}: {error}")


def copy_metadata(source, target, info):
    os.chown(target, info.st_uid, info.st_gid)
    os.chmod(target, stat.S_IMODE(info.st_mode))
    copy_xattrs(source, target)
    os.utime(target, ns=(info.st_atime_ns, info.st_mtime_ns))


def main(argv):
    if len(argv) != 3:
        fail("usage: patch-tb371fc-autoconfig.py DONOR_VENDOR_ROOT STAGE_ROOT")
    donor = Path(argv[1])
    stage = Path(argv[2])
    source = donor / RELATIVE
    destination = stage / RELATIVE

    if stage.is_symlink() or not stage.is_dir():
        fail(f"{stage}: stage root must be a real directory")
    if source.is_symlink() or not source.is_file():
        fail(f"{source}: donor payload must be a regular file")
    original = source.read_bytes()
    patched = patch_bytes(original, str(source))

    donor_bin = donor / "bin"
    stage_bin = stage / "bin"
    if donor_bin.is_symlink() or not donor_bin.is_dir():
        fail(f"{donor_bin}: donor bin must be a real directory")
    if stage_bin.is_symlink() or (stage_bin.exists() and not stage_bin.is_dir()):
        fail(f"{stage_bin}: stage bin is not a real directory")
    if destination.exists() or destination.is_symlink():
        fail(f"{destination}: refusing to overwrite an existing payload")

    stage_bin.mkdir(exist_ok=True)
    with destination.open("xb") as output:
        output.write(patched)

    source_info = source.lstat()
    copy_metadata(source, destination, source_info)
    copy_metadata(donor_bin, stage_bin, donor_bin.lstat())
    print(f"Patched {RELATIVE} (sha256 {hashlib.sha256(patched).hexdigest()})")


if __name__ == "__main__":
    main(sys.argv)
