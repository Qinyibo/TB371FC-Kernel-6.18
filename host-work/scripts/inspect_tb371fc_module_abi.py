import collections
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile


def run(*args):
    return subprocess.run(args, capture_output=True, check=True, text=True).stdout


path = sys.argv[1]
exports_file = Path(sys.argv[2]) if len(sys.argv) > 2 else None
image_exports = {}
if exports_file:
    with exports_file.open() as stream:
        for line in stream:
            crc, name, owner, *_ = line.split()
            image_exports[name] = (int(crc, 16), owner)

modules = {}
users = collections.defaultdict(list)
crcs = {}
with tempfile.TemporaryDirectory(prefix='tb371fc-abi-') as scratch:
    extracted_module = Path(scratch) / 'module.ko'
    extracted_versions = Path(scratch) / 'versions'
    load = run('/usr/sbin/debugfs', '-R', 'cat /lib/modules/modules.load', path)
    for name in load.splitlines():
        if not re.fullmatch(r'[A-Za-z0-9_.-]+\.ko', name):
            continue
        extracted_module.unlink(missing_ok=True)
        extracted_versions.unlink(missing_ok=True)
        run('/usr/sbin/debugfs', '-R', f'dump /lib/modules/{name} {extracted_module}', path)
        original = extracted_module.read_bytes()
        if original[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<H', original, 18)[0] != 183:
            raise ValueError(f'{name} is not a little-endian ARM64 ELF object')
        run('/usr/bin/llvm-objcopy-21', '--dump-section', f'__versions={extracted_versions}',
            str(extracted_module), str(Path(scratch) / 'copy.ko'))
        data = extracted_versions.read_bytes()
        if not data or len(data) % 64:
            raise ValueError(f'{name}: invalid __versions section length')
        imported = []
        for crc, sym in struct.iter_unpack('<Q56s', data):
            symbol = sym.split(b'\0', 1)[0].decode('ascii')
            if not re.fullmatch(r'[A-Za-z0-9_.$]+', symbol):
                raise ValueError(f'{name}: invalid module symbol')
            imported.append(symbol)
            users[symbol].append(name)
            crcs.setdefault(symbol, set()).add(crc)
        info = run('/usr/bin/readelf', '-p', '.modinfo', str(extracted_module))
        depends = re.search(r'\bdepends=([^\r\n]*)', info)
        description = re.search(r'\bdescription=([^\r\n]*)', info)
        modules[name] = {'import_count': len(imported),
                         'depends': (depends.group(1).split(',') if depends and depends.group(1) else []),
                         'description': description.group(1) if description else None,
                         'aliases': re.findall(r'\balias=([^\r\n]*)', info)}

result = {'module_count': len(modules), 'modules': modules, 'unique_symbol_count': len(users),
          'conflicting_source_crc_symbols': sorted(k for k, values in crcs.items() if len(values) != 1)}
if exports_file:
    present = users.keys() & image_exports.keys()
    absent = users.keys() - image_exports.keys()
    result.update({'reference_exports': len(image_exports), 'symbol_name_matches': len(present),
                   'symbols_absent_in_reference': len(absent),
                   'absent_vendor_named_examples': sorted(s for s in absent if re.search(r'^(msm|qcom|qtee|qsee|pil|subsys|cnss|wlan|ipa|glink|remoteproc|spcom|mpq|kgsl)_', s))[:40]})
else:
    result['vendor_named_examples'] = sorted(s for s in users if re.search(r'^(msm|qcom|qtee|qsee|pil|subsys|cnss|wlan|ipa|glink|remoteproc|spcom|mpq|kgsl)_', s))[:40]
print(json.dumps(result, indent=2, sort_keys=True))
