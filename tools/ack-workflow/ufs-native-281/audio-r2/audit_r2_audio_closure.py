#!/usr/bin/env python3
"""Offline audit for TB371FC R2 PAS and downstream Linux audio prerequisites."""
import argparse
import hashlib
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path


def execute(*args):
    return subprocess.check_output(args, text=True).strip()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def pin(path, digest):
    data = path.read_bytes()
    require(sha(data) == digest, f'unexpected SHA-256: {path.name}')
    return data


def boot_dtb(path, digest):
    data = pin(path, digest)
    require(len(data) == 96 * 1024 * 1024 and data[:8] == b'ANDROID!' and
            struct.unpack_from('<II', data, 36) == (4096, 2), 'expected R2 boot-v2')
    align = lambda n: (n + 4095) & ~4095
    k, r, second = [struct.unpack_from('<I', data, p)[0] for p in (8, 16, 24)]
    dt = struct.unpack_from('<I', data, 1648)[0]
    pos = 4096 + align(k) + align(r)
    require(second == 0 and struct.unpack_from('<I', data, 1632)[0] == 0 and
            0 < dt <= len(data) - pos, 'invalid boot DTB position')
    return data[pos:pos+dt]


def table(data):
    magic, total, header, size, count, offset, page, version = struct.unpack_from('>8I', data)
    require(magic == 0xd7b7ab1e and 32 <= header <= offset and
            version <= 1 and size >= 32 and count > 0 and
            offset + size * count <= total <= len(data), 'unexpected Android DT table')
    for i in range(count):
        n, pos, ident, rev, *extra = struct.unpack_from('>8I', data, offset + i * size)
        require(n >= 40 and pos >= offset + size * count and pos + n <= total,
                'DTBO entry outside table')
        yield dict(index=i, id=ident, revision=rev, extra=extra), data[pos:pos+n]


def dt_check(boot, candidate, dtbo, stock):
    baseline = boot_dtb(boot, '36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f')
    test = boot_dtb(candidate, '45cdab603fbf3fbe3cb1633b70751abd7db552216516703a0c65e2bd08466b74')
    entries = list(table(pin(dtbo, 'c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372')))
    adsp = '/soc@0/remoteproc@17300000'
    def status(file):
        return execute('fdtget', str(file), adsp, 'status')
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        rows = []
        for base, label, expected in ((baseline, 'r2', 'disabled'), (test, 'early_pas', 'okay')):
            b = d / f'{label}.dtb'
            b.write_bytes(base)
            require(status(b) == expected, f'{label} base status mismatch')
            for meta, payload in entries:
                entry = d / 'entry.dtbo'
                result = d / 'result.dtb'
                entry.write_bytes(payload)
                proc = subprocess.run(['fdtoverlay', '-i', str(b), '-o', str(result), str(entry)],
                                      text=True, capture_output=True, check=False)
                if proc.returncode:
                    rows.append(dict(meta, image=label, overlay_error=proc.stderr.strip()))
                else:
                    q = status(result)
                    rows.append(dict(meta, image=label, effective_adsp=q, expected=q == expected))
    raw = execute('dtc', '-q', '-I', 'dtb', '-O', 'dts', str(stock))
    start = raw.index('qcom,msm-dai-tdm-pri-rx {')
    stop = raw.index('qcom,msm-dai-tdm-pri-tx {', start)
    cfg = {k: int(v, 16) for k, v in re.findall(r'qcom,msm-cpudai-tdm-([\w-]+) = <(0x[0-9a-f]+)>;', raw[start:stop])}
    require(cfg.get('clk-rate') == 6144000 and cfg.get('group-port-id') == 0x9000,
            'not the archived stock primary TDM RX')
    require(re.search(r'qcom,tdm-max-slots = <0x0?4>;', raw), 'stock max TDM slots missing')
    endpoints = {}
    for n, gpio in ((0x34,115), (0x35,117), (0x36,118), (0x37,116)):
        node = f'/soc/i2c@884000/tfa98xx@{n:x}'
        cells = [int(x, 16) for x in execute('fdtget', '-t', 'x', str(stock), node, 'reset-gpio').split()]
        require(len(cells) == 3 and cells[1] == gpio, 'unexpected stock reset GPIO')
        endpoints[f'0x{n:x}'] = dict(gpio=cells[1], flags=cells[2])
    return dict(entries=rows, stock_tdm_primary_rx=cfg, stock_tdm_max_slots=4,
                stock_amp_endpoints=endpoints, stock_fdt_sha256=sha(stock.read_bytes()))


def imports(data):
    require(data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', data, 18)[0] == 183,
            'expected little-endian ARM64 module')
    off = struct.unpack_from('<Q', data, 40)[0]
    size, n, i = struct.unpack_from('<HHH', data, 58)
    table = [struct.unpack_from('<IIQQQQIIQQ', data, off + k * size) for k in range(n)]
    names = data[table[i][4]:table[i][4]+table[i][5]]
    sec = {names[x[0]:names.index(0,x[0])].decode(): data[x[4]:x[4]+x[5]] for x in table}
    if '__versions' in sec:
        raw = sec['__versions']
        require(len(raw) % 64 == 0, 'malformed basic modversions')
        return [(raw[i+8:i+64].split(b'\0',1)[0].decode(), struct.unpack_from('<Q',raw,i)[0])
                for i in range(0,len(raw),64)]
    ns = sec['__version_ext_names'].rstrip(b'\0').split(b'\0')
    cs = sec['__version_ext_crcs']
    require(len(cs) == 4*len(ns), 'malformed extended modversions')
    return [(n.decode(), c) for n, (c,) in zip(ns, struct.iter_unpack('<I',cs))]


def abi_check(build, linked, codec):
    lines = [r.split() for r in (build/'Module.symvers').read_text().splitlines() if r.strip()]
    linked_lines = [r.split() for r in linked.read_text().splitlines() if r.strip()]
    require(sorted(x for x in lines if x[2] == 'vmlinux') == sorted(linked_lines),
            'module cache and linked R2 exports differ')
    syms = {name: (int(crc,16), mod) for crc,name,mod,*_ in lines}
    norm = lambda s: s.replace('-', '_')
    idx = {norm(Path(p).stem):build/p for p in (build/'modules.order').read_text().splitlines() if p.endswith('.o') or p.endswith('.ko')}
    idx = {k:(p.with_suffix('.ko') if p.suffix == '.o' else p) for k,p in idx.items()}
    built = {norm(Path(p).stem) for p in (build/'modules.builtin').read_text().splitlines()}
    idx['snd_soc_tfa98xx'] = codec
    roots = ['qcom_q6v5_pas','apr','qcom_pd_mapper','q6core','q6afe','q6afe_clocks','q6afe_dai',
             'q6asm','q6adm','q6routing','q6asm_dai','lpass_gfm_sm8250','pinctrl_sm8250_lpass_lpi',
             'snd_soc_sm8250','snd_soc_tfa98xx']
    ret = {}
    pending = set()
    def visit(name):
        if name in ret:
            return
        require(name not in pending, f'module dependency cycle at {name}')
        pending.add(name)
        if name in built:
            ret[name] = dict(builtin=True)
            pending.remove(name)
            return
        require(name in idx and idx[name].is_file(), f'missing required module: {name}')
        f = idx[name]
        data = f.read_bytes()
        ver = execute('modinfo','-F','vermagic',str(f))
        require(ver.startswith('6.18.65-tb371fc-android16-firststage ') and 'modversions' in ver,
                f'{name} unexpected vermagic: {ver}')
        deps = sorted(set(norm(x) for x in execute('modinfo','-F','depends',str(f)).split(',') if x))
        for dep in deps:
            visit(dep)
        imp = imports(data)
        missing = [sym for sym, crc in imp if syms.get(sym, (-1,''))[0] != crc]
        require(imp and not missing, f'{name}: invalid import CRCs {missing}')
        ret[name] = dict(depends=deps, symbols=len(imp), sha256=sha(data))
        pending.remove(name)
    for name in roots:
        visit(name)
    return dict(modules_in_dependency_order=list(ret), modules=ret,
                imported_symbols=sum(m.get('symbols',0) for m in ret.values()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('boot','candidate','dtbo','stock','build','linked','codec'):
        p.add_argument('--'+arg, required=True, type=Path)
    a = p.parse_args()
    print(json.dumps(dict(fdt=dt_check(a.boot,a.candidate,a.dtbo,a.stock),
                          abi=abi_check(a.build,a.linked,a.codec)), indent=2))


if __name__ == '__main__':
    main()
