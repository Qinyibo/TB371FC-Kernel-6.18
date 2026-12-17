#!/usr/bin/env python3
"""Hash an extracted ACK tree independently of tar metadata, without following symlinks."""
import hashlib
import os
import stat
import sys


def tree_hash(root):
    digest = hashlib.sha256()
    count = 0

    def visit(directory, relative):
        nonlocal count
        for entry in sorted(os.scandir(directory), key=lambda item: item.name):
            name = relative + entry.name
            mode = entry.stat(follow_symlinks=False).st_mode
            if stat.S_ISDIR(mode):
                visit(entry.path, name + b'/')
                continue
            if stat.S_ISLNK(mode):
                kind = b'L'
                data = hashlib.sha256(os.readlink(entry.path))
            elif stat.S_ISREG(mode):
                kind = b'X' if mode & stat.S_IXUSR else b'F'
                data = hashlib.sha256()
                with open(entry.path, 'rb') as source:
                    for block in iter(lambda: source.read(1024 * 1024), b''):
                        data.update(block)
            else:
                raise ValueError(f'unsupported file {name!r}')
            digest.update(kind + name + b'\0' + data.digest())
            count += 1
    visit(os.fsencode(root), b'')
    return count, digest.hexdigest()


if __name__ == '__main__':
    print(*tree_hash(sys.argv[1]))
