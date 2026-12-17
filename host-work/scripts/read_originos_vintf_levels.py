import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET


root = Path('/mnt/d/TB371FC/originos-super-32m/relabel-v2')


def fs(image, command):
    return subprocess.run(['/usr/sbin/debugfs', '-R', command, str(image)], text=True,
                          capture_output=True, check=True).stdout


def scan(partition, root_paths):
    image = root / f'{partition}.img'
    files = {}
    for prefix in root_paths:
        listing = fs(image, f'ls -p {prefix}/etc/vintf')
        for line in listing.splitlines():
            fields = line.split('/')
            if len(fields) < 7:
                continue
            name = fields[5]
            if re.fullmatch(r'(?:manifest|compatibility_matrix(?:\.\d+)?)\.xml', name) and name not in files:
                parsed = ET.fromstring(fs(image, f'cat {prefix}/etc/vintf/{name}'))
                counts = {}
                for kernel in parsed.findall('kernel'):
                    key = (kernel.get('version', ''), kernel.get('target-level', ''), kernel.get('level', ''))
                    counts[key] = counts.get(key, 0) + 1
                files[name] = {'file': f'{prefix}/etc/vintf/{name}', 'level': parsed.get('level'),
                               'target_level': parsed.get('target-level'), 'type': parsed.get('type'),
                               'kernel': [(*entry, count) for entry, count in sorted(counts.items())]}
    return files


partitions = {p: scan(p, prefixes) for p, prefixes in {
    'system': ('/system', ''), 'system_ext': ('', '/system_ext'),
    'product': ('', '/product'), 'vendor': ('', '/vendor'), 'odm': ('', '/odm'),
}.items()}
assert 'manifest.xml' in partitions['vendor'] and 'compatibility_matrix.5.xml' in partitions['system']
print(json.dumps(partitions, sort_keys=True, indent=2))
