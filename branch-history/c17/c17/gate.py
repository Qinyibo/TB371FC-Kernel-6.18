#!/usr/bin/env python3
"""Check a fresh same-build module set. This does not authorize installation."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def norm(name):
    return name.replace('-', '_')


def check_modules(variant, obj, oot):
    lines = set((obj / '.config').read_text().splitlines())
    expected = {'CONFIG_UHID=y', 'CONFIG_KSU=y', 'CONFIG_KSU_MANUAL_SU=y',
                'CONFIG_SECURITY_SELINUX=y', 'CONFIG_MODVERSIONS=y',
                'CONFIG_ARM64_4K_PAGES=y', 'CONFIG_F2FS_FS=y', 'CONFIG_FS_ENCRYPTION=y',
                'CONFIG_SCSI_UFS_QCOM=y', 'CONFIG_FS_ENCRYPTION_INLINE_CRYPT=y',
                '# CONFIG_SECURITY_SELINUX_BOOTPARAM is not set',
                'CONFIG_DM_DEFAULT_KEY=y', 'CONFIG_BLK_INLINE_ENCRYPTION_FALLBACK=y',
                '# CONFIG_MODULE_FORCE_LOAD is not set'}
    if variant == 'ICE':
        expected.update(('CONFIG_SCSI_UFS_CRYPTO=y', 'CONFIG_QCOM_INLINE_CRYPTO_ENGINE=y'))
    else:
        expected.add('# CONFIG_SCSI_UFS_CRYPTO is not set')
    check(expected <= lines, f'wrong configuration: {sorted(expected - lines)}')
    release = (obj / 'include/config/kernel.release').read_text().strip()
    paths = Path(__file__).with_name('rc3.modules').read_text().splitlines()
    paths.remove('boot/lib/modules/adsp/uhid.ko')
    check(len(paths) == 122 and sum(p.startswith('boot/lib/modules/') for p in paths) == 109
          and sum(p.startswith('vendor/lib/modules/') for p in paths) == 13,
          'unexpected RC3 inventory')
    modules = {norm(Path(dst).stem): dst for dst in paths}
    check(len(modules) == len(paths), 'duplicate install target')
    built = {}
    for tree in (obj, oot):
        for path in tree.rglob('*.ko'):
            name = norm(path.stem)
            if name in modules or name == 'uhid':
                check(name not in built, f'duplicate build: {name}')
                built[name] = path
    check(built.keys() == modules.keys(), f'wrong coverage: {built.keys() ^ modules.keys()}')
    symbols = {}
    for tree in (obj, oot):
        for row in (tree / 'Module.symvers').read_text().splitlines():
            value, symbol, provider, *_ = row.split()
            check(symbol not in symbols, f'duplicate export: {symbol}')
            symbols[symbol] = (int(value, 16), norm(Path(provider).name))
    print('destination\tmodule\tsha256\tbuild_id\timports\tdepends\tvermagic')
    vermagics = set()
    preceding = set()
    for name, dst in modules.items():
        path = built[name]
        check(path.name == Path(dst).name, f'{path}: basename differs from {dst}')
        info = run('modinfo', path)
        def field(label):
            match = re.search(r'^' + label + r':[ \t]*(.*)$', info, re.M)
            check(match, f'{path}: missing {label}')
            return match[1].strip()
        check(norm(field('name')) == name, f'wrong name: {path}')
        magic = field('vermagic')
        vermagics.add(magic)
        check(magic.split()[0] == release and 'modversions' in magic.split(), magic)
        deps = {norm(s) for s in field('depends').split(',') if s}
        check(deps <= preceding, f'{name}: missing or later dependencies {deps - preceding}')
        preceding.add(name)
        build_id = re.search(r'Build ID: ([0-9a-f]+)', run('llvm-readelf', '-n', path))
        check(build_id, f'no build ID: {name}')
        imports = {}
        for line in run('modprobe', '--dump-modversions', path).splitlines():
            crc, symbol = line.split()
            check(symbol in symbols, f'{name}: missing {symbol}')
            value, owner = symbols[symbol]
            check(value and symbol not in imports, f'{name}: zero or duplicate CRC for {symbol}')
            check(int(crc, 16) == value, f'{name}: CRC mismatch for {symbol}')
            check(owner == 'vmlinux' or owner in deps, f'{name}: unexpected provider {owner}')
            imports[symbol] = value
        check('module_layout' in imports, f'{name}: no module_layout')
        strong = {r.split()[-1] for r in run('llvm-nm', '-u', path).splitlines()
                  if r.split()[0] == 'U'}
        check(strong <= imports.keys(), f'{name}: unversioned imports {strong - imports.keys()}')
        print(dst, path, hashlib.sha256(path.read_bytes()).hexdigest(), build_id[1],
              len(imports), ','.join(sorted(deps)), magic, sep='\t')
    check(len(vermagics) == 1, 'mixed vermagic')


if __name__ == '__main__':
    check(sys.argv[1] in ('B1R', 'U1', 'U1D', 'U2', 'ICE'), 'unknown candidate')
    check_modules(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]))
