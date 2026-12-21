"""Pack stacked K1 (AB30+dither) and K2 (AB30+dither+GC) boot_a images with full v2/CRC/module gates."""
from pathlib import Path
import sys, subprocess as sp, tempfile, json, zlib, gzip, hashlib

E = Path('/mnt/e/TB371FC-Repair-1219')
R = E / 'live-1221-01a2965a-r6'
K = R / 'k-stack'
P = E / 'build-01a291a2-r2'
old = E / 'live-01a293b9-r4/role03b'
base = old / 'ROLE03B-a9b5dd84.img'
vmod_dir = Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/ack/vendor-modules')
ack_work = Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/ack')

sys.path.insert(0, str(ack_work))
from tree import read_tree
sys.path.insert(0, str(P))
from boot_read import chk, sha, parse, cpio
from boot_pack import unpack
import elf64 as el
from delivery_check import exported

def h(p): return sha(p.read_bytes())
def require(p, exp): chk(h(p) == exp, f'mismatch {p}: {h(p)} != {exp}')
def bid(tag): return (K / tag / 'build-id').read_text().strip().split()[-1]

def main():
    manifest = json.loads((old / 'manifest.json').read_text(encoding='utf-8-sig'))
    active = json.loads((R / 'gc/live.json').read_text(encoding='utf8'))
    require(base, 'a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7')
    orig = base.read_bytes()
    chk(len(orig) == 31666176, 'base size')
    oldparts = parse(orig)
    require(R / 'ab30/build/control/Image.gz', manifest['kernel'])
    require(K / 'ab30/Image.gz', 'b288453863e3800dae323809c2971d9a3e55c78fdf7bfed949005287cc4769cf')
    chk(sha(oldparts['dtb']) == manifest['dtb'], 'dtb')
    chk(sha(oldparts['ramdisk']) == 'a3f06252f354e53b2bd198c12521c79709c91d9236ac11dc024b96300a03b133', 'ramdisk')
    panel = '/soc@0/display-subsystem@ae00000/dsi@ae94000/panel@0'
    chk(read_tree(oldparts['dtb'])[panel]['compatible'].decode().rstrip('\0').split('\0') == active['panelCompatible'], 'DT panel')
    chk((K / 'rc').read_text().strip() == '0', 'rc')
    log = (K / 'graph.log').read_text()
    for gate in ['AB30_EXACT', 'K1_DITHER_BUILT', 'K2_GC_BUILT', 'KSTACK_DONE']:
        chk(gate in log.splitlines(), f'missing gate {gate}')

    cfg = (K / 'ab30_dither_gc/.config').read_bytes()
    sym = (K / 'ab30_dither_gc/Module.symvers').read_bytes()
    chk(sha(cfg) == active['kernelConfigSHA'] == manifest['config'], 'config')
    chk(sha(sym) == manifest['symvers'], 'symvers')

    raw = gzip.decompress(oldparts['ramdisk'])
    files = {n: x for n, f, x, *_ in cpio(raw)}
    chk(len(files) == 196, 'ramdisk members')
    modules = {Path(k).name: v for k, v in files.items() if k.endswith('.ko')}
    order = files['lib/modules/modules.load'].decode().splitlines()
    chk(len(modules) == 106 and len(order) == 106 and set(order) == set(modules), 'boot modules')
    index = {f: i for i, f in enumerate(order)}
    chk(index['typec.ko'] < index['tcpm.ko'] < index['qcom_pmic_tcpm.ko'], 'tcpm order')
    chk(sha(modules['tcpm.ko']) == manifest['module'], 'tcpm sha')
    vmods = sorted(vmod_dir.glob('*.ko'))
    chk(len(vmods) == 15 and {f.name: h(f) for f in vmods} == active['vendorModules'], 'vendor modules')

    providers = {t[1]: int(t[0], 16) for line in sym.decode().splitlines() if (t := line.split('\t'))[2] == 'vmlinux'}
    needs, info, ids = [], {}, {}
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        for n, x in modules.items():
            (temp / n).write_bytes(x)
        for f in [temp / n for n in order] + vmods:
            secs = el.sections(f); versions = el.versions(secs); mod = el.modinfo(secs); mid = el.bid(secs)
            chk(len(mid) == 40 and versions, f'module {f.name}')
            vermagic = next(j.split('=', 1)[1] for j in mod if j.startswith('vermagic='))
            chk(vermagic.startswith('6.18.65-tb371fc-android16-firststage '), f'vermagic {f.name}')
            exports = exported(f, secs)
            for name, val in exports.items():
                chk(name not in providers, f'dup export {name}')
                providers[name] = val
            needs.extend((f.name, name, val) for name, val in versions.items())
            key = next((i.split('=', 1)[1] for i in mod if i.startswith('name=')), f.stem.replace('-', '_'))
            chk(key not in ids, f'dup mod {key}')
            ids[key] = f.name
            deps = next((j.split('=', 1)[1].split(',') for j in mod if j.startswith('depends=')), [])
            info[f.name] = dict(name=key, sha256=h(f), buildId=mid, depends=[x for x in deps if x], loadIndex=index.get(f.name))
            if key in active['runningModules']:
                chk(mid == active['runningModules'][key], f'running {key}')
        for n, k, v in needs:
            chk(providers.get(k) == v, f'crc {n} {k}')
        chk(len(needs) == 6903, 'crc count')
        for n in order:
            for dep in info[n]['depends']:
                dn = ids.get(dep.replace('-', '_'))
                chk(dn is not None and dn in index and index[dn] < index[n], f'dep order {n}->{dep}')

        opts = unpack(base, temp / 'input')
        for k in ('kernel', 'ramdisk', 'dtb'):
            chk((temp / 'input' / k).read_bytes() == oldparts[k], f'unpack {k}')

        def pack_one(tag, kpath):
            options = list(opts)
            options[options.index('--kernel') + 1] = str(kpath)
            p = temp / (tag + '.img')
            sp.run([sys.executable, '-B', P / 'host/mkbootimg.py', *options, '--output', p], check=True)
            payload = p.read_bytes()
            chk(len(payload) <= 100663296 and len(payload) % 4096 == 0, 'cap/align')
            parts = parse(payload)
            chk(parts['kernel'] == kpath.read_bytes(), 'kernel')
            for key in ('ramdisk', 'dtb', 'second', 'recovery_dtbo'):
                chk(parts[key] == oldparts[key], f'untouched {key}')
            chk(payload[:8] + payload[12:576] + payload[596:4096] == orig[:8] + orig[12:576] + orig[596:4096], 'header')
            unpack(p, temp / tag)
            for k in ('kernel', 'ramdisk', 'dtb'):
                chk((temp / tag / k).read_bytes() == parts[k], f'reunpack {k}')
            return payload

        chk(pack_one('roundtrip', R / 'ab30/build/control/Image.gz') == orig, 'roundtrip != ROLE03B')
        ab30_img = (R / 'ab30-pack/boot-ab30-01.img').read_bytes()
        chk(pack_one('ab30chk', K / 'ab30/Image.gz') == ab30_img, 'ab30 != live AB30')
        print('PASS empty roundtrip == ROLE03B and AB30 == live boot-ab30-01.img')

        for tag, outname in [('ab30_dither', 'boot-ab30-dither-01.img'), ('ab30_dither_gc', 'boot-ab30-dither-gc-01.img')]:
            kp = K / tag / 'Image.gz'
            raw_k = gzip.decompress(kp.read_bytes())
            chk(raw_k[56:60] == b'ARM\x64', 'arm64')
            chk(zlib.decompress(raw_k.split(b'IKCFG_ST', 1)[1], 31) == cfg, 'ikcfg')
            my_bid = bid(tag)
            chk(bytes.fromhex(my_bid) in raw_k, 'bid in Image')
            chk((K / tag / 'tcpm.ko').read_bytes() == modules['tcpm.ko'], 'tcpm')
            chk((K / tag / 'catalog.txt').read_text().count('41423330') == 2, 'ab30 in catalog')
            chk((K / tag / '.config').read_bytes() == cfg and (K / tag / 'Module.symvers').read_bytes() == sym, 'cfg/sym')
            img = pack_one(tag + '1', kp)
            chk(pack_one(tag + '2', kp) == img, 'deterministic')
            out_dir = R / (tag.replace('_', '-') + '-pack')
            out_dir.mkdir(parents=True, exist_ok=True)
            out_img = out_dir / outname
            out_img.write_bytes(img)
            m = dict(
                file=outname, sha256=sha(img), bytes=len(img),
                kernelSHA=h(kp), buildID=my_bid,
                config=sha(cfg), symvers=sha(sym), crcCount=len(needs),
                bootModules=len(modules), vendorModules=len(vmods),
                dtb=sha(oldparts['dtb']), ramdisk=sha(oldparts['ramdisk']),
                moduleOrder=sha(files['lib/modules/modules.load']),
                baseAB30=sha(ab30_img),
                roundTrip=True, duplicatePack=True,
            )
            (out_dir / 'manifest.json').write_text(json.dumps(m, indent=2) + '\n', encoding='utf8')
            print('PACKED', tag, len(img), sha(img), 'buildID=', my_bid)

if __name__ == '__main__':
    main()
