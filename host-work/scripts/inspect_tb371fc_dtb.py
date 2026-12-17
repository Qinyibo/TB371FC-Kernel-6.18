import collections
import json
from pathlib import Path
import re
import struct
import sys


MAGIC = bytes.fromhex('d00dfeed')
KEY = re.compile(r'nt36532|nt36xxx|novatek|ktz8866|tfa9894|tfa98xx|qca6390|mm8013|wcd938|spinel|tb371fc', re.I)
PANEL = re.compile(r'panel_spinel_(boe|tianma)_nt36532')
PANEL_PROP = re.compile(r'(?:panel-(?:name|width|height|framerate|type)|lane-[0-3]-state|dsc-(?:slice-width|slice-height|slice-per-pkt|bit-per-component|bit-per-pixel|version)|compression-mode|display-topology|(?:h|v)-(?:front-porch|back-porch|pulse-width)|panel-reset-sequence|fps|fps-list|refresh-rate|supported-refresh-rates)$')
PART = re.compile(r'^(?:ktz8866@11|tfa98xx@[34-7]{2}|novatek@0|mitsumi,mm8013@55)$')


def u32(data, off):
    return struct.unpack_from('>I', data, off)[0]


def align4(off):
    return (off + 3) & ~3


def parts(path):
    with path.open('rb') as stream:
        hdr = stream.read(1660)
        if hdr.startswith(b'ANDROID!') and struct.unpack_from('<I', hdr, 40)[0] == 2:
            get = lambda off: struct.unpack_from('<I', hdr, off)[0]
            page = get(36)
            start = page + sum((get(off) + page - 1) // page * page for off in (8, 16, 24, 1632))
            stream.seek(start)
            payload = stream.read(get(1648))
            pos = 0
            while pos + 40 <= len(payload):
                where = payload.find(MAGIC, pos)
                if where == -1:
                    break
                size = u32(payload, where + 4)
                if size < 40 or where + size > len(payload):
                    raise ValueError('Invalid concatenated DTB extent')
                yield {'offset': where, 'size': size}, payload[where:where + size]
                pos = where + size
        elif hdr[:4] == bytes.fromhex('d7b7ab1e'):
            table_size, header_size, entry_size, entries, offset, *_ = struct.unpack_from('>7I', hdr, 4)
            if entry_size < 32 or offset < header_size or offset + entry_size * entries > table_size:
                raise ValueError('Invalid DTBO entry layout')
            for index in range(entries):
                stream.seek(offset + entry_size * index)
                size, start, overlay_id, revision = struct.unpack('>4I', stream.read(16))
                if size < 40 or start + size > table_size:
                    raise ValueError('Invalid DTBO payload extent')
                stream.seek(start)
                yield {'index': index, 'overlay_id': overlay_id, 'revision': revision, 'size': size}, stream.read(size)
        else:
            raise ValueError('Unsupported container')


def strlist(data):
    return [s.decode(errors='replace') for s in data.rstrip(b'\0').split(b'\0') if s]


def parse(blob):
    if blob[:4] != MAGIC:
        raise ValueError('Expected FDT')
    header = struct.unpack_from('>10I', blob)
    _, total, struct_off, strings_off, _, _, _, _, strings_size, struct_size = header
    if total > len(blob) or struct_off + struct_size > total or strings_off + strings_size > total:
        raise ValueError('Invalid FDT bounds')
    stack = []
    root = {}
    matches = set()
    details = {}
    pos = struct_off
    while pos + 4 <= struct_off + struct_size:
        token = u32(blob, pos)
        pos += 4
        if token == 1:
            end = blob.index(0, pos)
            name = blob[pos:end].decode(errors='replace')
            stack.append(name)
            if KEY.search(name):
                matches.add(('node', name))
            pos = align4(end + 1)
        elif token == 2:
            stack.pop()
        elif token == 3:
            length, name_offset = struct.unpack_from('>2I', blob, pos)
            pos += 8
            end = blob.index(0, strings_off + name_offset)
            name = blob[strings_off + name_offset:end].decode()
            data = blob[pos:pos + length]
            pos = align4(pos + length)
            if len(stack) == 1:
                if name in ('model', 'compatible'):
                    root[name] = strlist(data)
                elif name in ('qcom,msm-id', 'qcom,board-id', 'qcom,pmic-id') and length % 4 == 0:
                    root[name] = list(struct.unpack('>' + 'I' * (length // 4), data))
            if stack[1:] == ['aliases'] and name in ('serial0', 'serial1'):
                root[name] = strlist(data)
            if name == 'compatible':
                matches.update(('compatible', value) for value in strlist(data) if KEY.search(value))
            if ((any(PANEL.search(node) for node in stack) and (PANEL_PROP.search(name) or name in ('compatible', 'status')))
                    or (stack and PART.fullmatch(stack[-1]) and name in ('compatible', 'reg', 'status', 'spi-max-frequency'))):
                node = '/'.join(stack)
                if not data:
                    value = True
                elif data[0] and data.endswith(b'\0') and all(x == 0 or 32 <= x < 127 for x in data):
                    value = strlist(data)
                elif length % 4 == 0:
                    value = list(struct.unpack('>' + 'I' * (length // 4), data))
                else:
                    value = {'property_bytes': length}
                details.setdefault(node, {})[name] = value
        elif token == 4:
            continue
        elif token == 9:
            break
        else:
            raise ValueError(f'Unknown FDT token: {token}')
    return root, sorted(matches), details


for arg in sys.argv[1:]:
    source = Path(arg)
    entries = []
    hits = collections.Counter()
    for meta, blob in parts(source):
        root, matches, details = parse(blob)
        hits.update(matches)
        entries.append({**meta, 'root': root, 'matches': matches, 'details': details})
    print(json.dumps({'image': source.name, 'entries': entries, 'hits': [[*pair, n] for pair, n in sorted(hits.items())]}, indent=2))
