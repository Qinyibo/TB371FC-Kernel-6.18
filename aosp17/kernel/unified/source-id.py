#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Content identity of the patched kernel tree, independent of path and mtime."""
import hashlib
import os
from pathlib import Path
import stat
import sys

def tree_id(root):
    digest = hashlib.sha256()
    for directory, dirs, files in os.walk(root, onerror=fail):
        dirs.sort()
        for name in sorted(files + dirs):
            file = Path(directory, name)
            mode = file.lstat().st_mode
            if stat.S_ISDIR(mode):
                continue
            if stat.S_ISLNK(mode):
                target = file.resolve(strict=True)
                if not target.is_relative_to(root):
                    raise ValueError(f"external link: {file}")
                kind, value = b"L", os.fsencode(os.readlink(file))
            elif stat.S_ISREG(mode):
                kind = b"X" if mode & 0o111 else b"F"
                value = hashlib.sha256(file.read_bytes()).digest()
            else:
                raise ValueError(file)
            digest.update(kind + os.fsencode(file.relative_to(root)) + b"\0" + value + b"\0")
    return digest.hexdigest()

def fail(err):
    raise err

if __name__ == "__main__":
    print(tree_id(Path(sys.argv[1]).resolve(strict=True)))
