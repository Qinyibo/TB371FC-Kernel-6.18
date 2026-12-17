import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


inspector = Path(__file__).parent / 'TB371FC-Kernel-Evolution/scripts/inspect-dtbo.py'
compile(inspector.read_text(), inspector.name, 'exec')


def invoke(*paths):
    return subprocess.run([sys.executable, str(inspector), *map(str, paths)], capture_output=True, text=True)


def minimal_tree(extra):
    structure = struct.pack('>7I', 1, 0, 4, 4, 4, 2, 9) if extra else struct.pack('>4I', 1, 0, 2, 9)
    size = 56 + len(structure)
    return struct.pack('>10I', 0xd00dfeed, size, 56, size, 40, 17, 16, 0, 0, len(structure)) + bytes(16) + structure


first, second = minimal_tree(False), minimal_tree(True)
start = 4 * 32
size = start + len(first) + len(second)
header = struct.pack('>8I', 0xd7b7ab1e, size, 32, 32, 3, 32, 4096, 0)
rows = b''.join(struct.pack('>8I', len(payload), offset, index, index + 1, 0, 0, 0, 0)
                for index, (payload, offset) in enumerate(((first, start), (second, start + len(first)), (first, start))))
fixture = header + rows + first + second + bytes(128)


def mutate(blob, offset, number):
    return blob[:offset] + struct.pack('>I', number) + blob[offset+4:]


with tempfile.TemporaryDirectory() as directory:
    valid = Path(directory) / 'valid.img'
    invalid = Path(directory) / 'invalid.img'
    valid.write_bytes(fixture)
    result = invoke(valid)
    assert result.returncode == 0, result.stderr
    report, = json.loads(result.stdout)
    assert report['file'] == valid.name and report['count'] == 3 and report['size'] == size
    assert report['sha256'] == hashlib.sha256(fixture).hexdigest()
    assert [x['id'] for x in report['entries']] == [0, 1, 2]
    assert [x['revision'] for x in report['entries']] == [1, 2, 3]
    assert [x['sha256'] for x in report['entries']] == [hashlib.sha256(x).hexdigest() for x in (first, second, first)]

    for blob, error in ((mutate(fixture, 28, 1), 'unsupported'), (mutate(fixture, 36, 32), 'overlaps DT table'),
                        (mutate(fixture, 36, size + 4), 'starts past'), (fixture[:size-1], 'past end of input'),
                        (mutate(fixture, start, 0), 'FDT magic'), (mutate(fixture, start + 4, 50000), 'FDT total size'),
                        (mutate(fixture, 32, len(first) + 1), 'overlaps entry')):
        invalid.write_bytes(blob)
        result = invoke(valid, invalid)
        assert result.returncode == 1 and 'Traceback' not in result.stderr, result
        reports = json.loads(result.stdout)
        assert reports[0] == report and error in reports[1]['error'], result


archive = '/mnt/d/TB371FC-release/tb371fc-last-20261116/dtbo.img'
result = invoke(archive)
assert result.returncode == 0, result.stderr
report, = json.loads(result.stdout)
assert report['count'] == 14 and report['page_size'] == 4096 and report['size'] == 4299963
assert report['sha256'] == 'd82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17'
assert all(entry['offset'] + entry['length'] <= report['size'] for entry in report['entries'])
print('PASS: two distinct payloads, reused payload, seven malformed variants and archived 14-entry DTBO')
