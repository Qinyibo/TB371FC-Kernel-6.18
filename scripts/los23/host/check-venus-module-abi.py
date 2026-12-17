"""Recover unchanged media exports from a known-good ramdisk and audit candidate imports.

Staging directory layout:
  original/lib/modules/venus/  extracted modules from the current boot image
  original/vendor/             original TB371FC peripheral modules
  new/                         candidate modules and base.Module.symvers
"""

import argparse
import pathlib
import struct
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("mode", choices=("repair", "verify"))
parser.add_argument("stage", type=pathlib.Path, help="directory containing original/ and new/")
args = parser.parse_args()
root = args.stage
providers = ('videodev', 'v4l2-mem2mem', 'videobuf2-common', 'videobuf2-memops', 'videobuf2-v4l2', 'mc')
media = ('venus-core', 'venus-dec', 'videobuf2-dma-contig')

class Module:
    def __init__(self, path):
        self.data = path.read_bytes()
        self.path = path
        head = struct.unpack_from('<16sHHIQQQIHHHHHH', self.data)
        assert head[0][:6] == b'\x7fELF\x02\x01' and head[1:3] == (1, 183), path
        self.headers = [
            struct.unpack_from('<IIQQQQIIQQ', self.data, head[6]+head[11]*i)
            for i in range(head[12])
        ]
        strings = self.section(head[13])
        self.names = {self.string(strings,h[0]): i for i,h in enumerate(self.headers)}

    def section(self, i):
        header = self.headers[i]
        return memoryview(self.data)[header[4]:header[4]+header[5]]

    @staticmethod
    def string(data, off):
        return bytes(data[off:]).split(b'\0', 1)[0].decode()

    def info(self, field):
        return next(x for x in self.section(self.names['.modinfo']).tobytes().split(b'\0')
                    if x.startswith(field.encode()+b'='))

    def imports(self):
        data = self.section(self.names['__versions'])
        return {self.string(name,0): crc for crc,name in struct.iter_unpack('<Q56s', data)}

    def exports(self):
        h = self.headers[self.names['.symtab']]
        assert h[9] == 24
        strings = self.section(h[6])
        result = {}
        for off, _, _, idx, value, _ in struct.iter_unpack('<IBBHQQ', self.section(self.names['.symtab'])):
            if not off:
                continue
            if bytes(strings[off:off+6]) == b'__crc_':
                name = self.string(strings, off+6)
                assert self.names['__kcrctab'] == idx, (self.path, name, idx)
                result[name] = struct.unpack_from('<I', self.section(idx), value)[0]
        return result

def base_symbols(path):
    result = {}
    for line in path.read_text().splitlines():
        cols = line.split('\t')
        result[cols[1]] = int(cols[0],16), pathlib.PurePosixPath(cols[2]).name
    return result

firststage = root/'original/lib/modules/venus'
reference = {name: Module(firststage/(name+'.ko')) for name in providers + media}
exports = {n: mod.exports() for n,mod in reference.items()}
if args.mode == 'repair':
    changed = 0
    result = []
    for line in (root/'new/base.Module.symvers').read_text().splitlines():
        cols = line.split('\t')
        module = pathlib.PurePosixPath(cols[2]).name
        if module in providers and cols[1] in exports[module]:
            gold = f'0x{exports[module][cols[1]]:08x}'
            if int(cols[0],16) != int(gold,16):
                changed += 1
                cols[0]=gold
        result.append('\t'.join(cols))
    (root/'new/providers.Module.symvers').write_text('\n'.join(result)+'\n')
    print('Provider exports restored before modpost:', changed)
    for sym in ('v4l2_device_register','v4l2_device_unregister_subdev','video_ioctl2'):
        print(sym, hex(exports['videodev'][sym]))
    sys.exit()

known = base_symbols(root/'new/providers.Module.symvers')
new = {p.stem: Module(p) for p in (root/'new').glob('*.ko')}
for module in media:
    exports[module] = new[module].exports()
for name, mod in sorted(new.items()):
    original = reference.get(name) or Module(root/'original/vendor'/(name+'.ko'))
    assert mod.info('vermagic') == original.info('vermagic'), name
    for sym, crc in mod.imports().items():
        prov = known.get(sym, (None,None))[1]
        expected = exports.get(prov,{}).get(sym, known.get(sym,(None,None))[0])
        assert expected == crc and crc, (name, sym, prov, crc, expected)
    print(name, 'validated imports', len(mod.imports()))
for path in (root/'original').rglob('*.ko'):
    if path.stem in new:
        continue
    mod=Module(path)
    if '__versions' not in mod.names:
        continue
    for sym, crc in mod.imports().items():
        provider = known.get(sym, (None,None))[1]
        if provider in media:
            expected = exports[provider].get(sym)
            assert expected == crc, (path, sym, provider, crc, expected)
print('All retained module consumers of new media exports match')
