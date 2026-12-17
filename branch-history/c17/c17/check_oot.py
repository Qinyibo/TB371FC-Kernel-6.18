#!/usr/bin/env python3
"""Account for partial BOARD recovery without making up missing inputs."""
from pathlib import Path
import hashlib
import re
import shutil
import subprocess
import sys

unified = Path(__file__).resolve().parents[1] / 'aosp17/kernel/unified'


def pins(name):
    for line in (unified / (name + '.sha256')).read_text().splitlines():
        digest, path = line.split()
        yield Path(path), digest


def verify(path, digest):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest


def main(board, dst):
    shutil.copytree(unified / 'oot', dst)
    for name, digest in pins('sources'):
        if (board / name).exists():
            if not verify(board / name, digest):
                raise SystemExit(f'bad input: {name}')
            shutil.copyfile(board / name, dst / name)
    for number in ('0002', '0004', '0010'):
        data = next(unified.glob(number + '-*.patch')).read_bytes()
        for hunk in re.split(br'(?m)(?=^--- a/)', data):
            if not hunk.startswith(b'--- a/'):
                continue
            path = Path(hunk.splitlines()[0].split()[1][2:].decode())
            if (dst / path).is_file():
                subprocess.run(['patch', '-s', '-p1', '--batch', '--forward',
                                '--fuzz=0', '--no-backup-if-mismatch'],
                               cwd=dst, input=hunk, check=True)
    failed = 0
    for name, digest in pins('oot'):
        ok = verify(dst / name, digest)
        print('OK' if ok else 'MISSING_OR_DIFFERENT', name)
        failed += not ok
    return 2 if failed else 0


if __name__ == '__main__':
    sys.exit(main(*map(Path, sys.argv[1:])))
