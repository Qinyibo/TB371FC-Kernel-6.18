"""Verify vendor overlay payload, ownership, permissions and xattrs."""

import hashlib
import os
from pathlib import Path
import stat
import sys


def inventory(root):
    entries = {}
    for path in (root, *root.rglob("*")):
        info = path.lstat()
        attrs = tuple(sorted((key, os.getxattr(path, key, follow_symlinks=False))
                             for key in os.listxattr(path, follow_symlinks=False)))
        content = None
        if stat.S_ISREG(info.st_mode):
            with path.open("rb") as stream:
                content = hashlib.file_digest(stream, "sha256").hexdigest()
        elif stat.S_ISLNK(info.st_mode):
            content = os.readlink(path)
        entries[path.relative_to(root).as_posix()] = (info.st_mode, info.st_uid, info.st_gid, attrs, content)
    return entries


prior, staged, packed = (inventory(Path(p)) for p in sys.argv[1:])
allowed = {"etc/fstab.qcom", "etc/fstab.tb371fc", "bin/tb371fc-autoconfig.sh"}
if prior.keys() != staged.keys() or staged != packed:
    raise SystemExit("Vendor overlay entries differ")
for name, record in prior.items():
    expected = staged[name]
    if record != expected and (name not in allowed or record[:-1] != expected[:-1]):
        raise SystemExit(f"Unexpected vendor change: {name}")
print(f"Vendor overlay verified: {len(packed)} paths, only fstab and diagnostic fixture contents changed")
