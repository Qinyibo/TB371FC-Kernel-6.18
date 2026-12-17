import hashlib
from pathlib import Path
import struct


out = Path('/var/tmp/tb371fc-evolution-6.18.64/out')
workspace = Path(__file__).parent / 'linux-6.18.64-reference-build'
order = (out / 'modules.order').read_text().splitlines()
expected = {Path(name).with_suffix('.ko') for name in order}
actual = {path.relative_to(out) for path in out.rglob('*.ko')}
assert len(order) == len(expected) == 1418
assert actual == expected

manifest = []
for name in sorted(expected):
    with (out / name).open('rb') as stream:
        header = stream.read(20)
        assert header[:6] == b'\x7fELF\x02\x01', name
        assert struct.unpack_from('<HH', header, 16) == (1, 183), name
        stream.seek(0)
        manifest.append(f'{hashlib.file_digest(stream, "sha256").hexdigest()}  {name}\n')

manifest_file = workspace / 'MODULE-SHA256SUMS'
manifest_file.write_text(''.join(manifest), encoding='utf-8', newline='\n')
print(f'Valid ARM64 relocatable .ko count: {len(manifest)}')
print(f'Module digest list SHA256: {hashlib.sha256(manifest_file.read_bytes()).hexdigest()}')
