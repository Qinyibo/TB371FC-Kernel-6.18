#!/usr/bin/env python3
"""Recover only SHA-256 matches. Does not install or execute donor binaries."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import struct
import subprocess

HERE = Path(__file__).resolve().parent
UNIFIED = HERE.parent / 'aosp17/kernel/unified'


def blob(path):
    return subprocess.check_output(['git', '-C', HERE, 'show', 'HEAD:' + path])


def torch():
    # Recreate the step12 header from the archived overlay, never load the .ko.
    data = blob('tools/bringup-20261207/torch-live-verified/tb371fc_torch.ko')
    start = data.index(bytes.fromhex('d00dfeed'))
    size, = struct.unpack_from('>I', data, start + 4)
    data = data[start:start + size]
    lines = ['static const u8 tb371fc_torch_dtbo[] __aligned(8) = {']
    for i in range(0, size, 12):
        lines.append('    ' + ', '.join(f'0x{b:02x}' for b in data[i:i+12]) + ',')
    lines.extend(['};', f'static const u32 tb371fc_torch_dtbo_len = {size}U;', ''])
    return '\n'.join(lines).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kernel', type=Path, help='01-slate41 applied, before RC3')
    parser.add_argument('dest', type=Path, help='new directory')
    parser.add_argument('--extra', type=Path, help='additional BOARD inputs')
    args = parser.parse_args()
    args.dest.mkdir()
    with tempfile.TemporaryDirectory() as work:
        tfa = Path('sound/soc/codecs/tfa98xx-downstream')
        shutil.copytree(args.kernel / tfa, Path(work) / tfa)
        subprocess.run(['patch', '-s', '-p1', '--batch', '--forward', '--fuzz=0',
                        '-i', HERE / 'patches/06-tfa-guard.patch'], cwd=work, check=True)
        guarded = {f.name: f.read_bytes() for f in (Path(work) / tfa).iterdir() if f.is_file()}
    gaps = []
    for group in ('sources', 'venus'):
        sources = dict(row.split('\t') for row in (HERE / (group+'.tsv')).read_text().splitlines())
        for line in (UNIFIED / (group+'.sha256')).read_text().splitlines():
            pin, path = line.split()
            relative = Path('venus' if group == 'venus' else '') / path
            source = sources.pop(str(relative))
            if source == 'missing':
                if not args.extra or not (args.extra / relative).is_file():
                    gaps.append(f'{pin}  {relative}')
                    continue
                data = (args.extra / relative).read_bytes()
            elif source == 'generated/torch':
                data = torch()
            elif source.startswith('guard/'):
                data = guarded[relative.name]
            elif source.startswith('k/'):
                data = (args.kernel / source[2:]).read_bytes()
            else:
                kind, name = source.split('/', 1)
                data = blob(name)
                if kind == 'crlf':
                    data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
            if hashlib.sha256(data).hexdigest() != pin:
                raise SystemExit(f'hash mismatch: {relative} from {source}')
            dst = args.dest / relative
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
        if sources:
            raise SystemExit(f'unexpected entries: {sources}')
    if gaps:
        print(*gaps, sep='\n')
        raise SystemExit(2)


if __name__ == '__main__':
    main()
