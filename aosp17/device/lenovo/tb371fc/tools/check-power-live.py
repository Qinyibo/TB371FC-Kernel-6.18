"""Read the running SM8250 speed bin without changing frequency or governor."""
import argparse
import json
import subprocess
from pathlib import Path


def verify(nodes, labels, read):
    groups = {'Cpu0': '0 1 2 3', 'Cpu4': '4 5 6', 'Cpu7': '7'}
    required = {g + 'Min' for g in (*groups, 'Gpu')}
    if len(nodes) != len(required) or {n['Name'] for n in nodes} != required:
        raise ValueError('Expected one floor per policy and GPU')
    for name in (*groups, 'Gpu'):
        gpu = name == 'Gpu'
        base = ('/sys/class/devfreq/3d00000.gpu' if gpu else
                '/sys/devices/system/cpu/cpufreq/policy' + name[-1])
        if not gpu and read('cat', base + '/related_cpus') != groups[name]:
            raise ValueError(f'{base}: unexpected CPU topology')
        table = '/available_frequencies' if gpu else '/scaling_available_frequencies'
        rates = {int(v) for v in read('cat', base + table).split()}
        print(name, 'available', sorted(rates))
        node = next(n for n in nodes if n['Name'] == name + 'Min')
        attr = 'min_freq' if gpu else 'scaling_min_freq'
        path = base + '/' + attr
        if path != node['Path']:
            raise ValueError(f'{path}: unexpected configured path')
        real = read('readlink', '-f', path)
        kind = 'gpu' if gpu else 'cpu'
        context = f'u:object_r:vendor_tb_{kind}_floor:s0'
        if not real.startswith('/sys/devices/') or (
                'genfscon', 'sysfs', real[4:], context) not in labels:
            raise ValueError(f'{real}: missing board genfscon {context}')
        values = list(map(int, node['Values']))
        default = node['DefaultIndex']
        if default != len(values) - 1 or values[default] != 0:
            raise ValueError(f'{path}: bad reset value')
        missing = set(values[:-1]) - rates
        if missing:
            raise ValueError(f'{path}: unsupported frequencies {sorted(missing)}')
        print(real, 'votes', values[:-1], 'current limit', int(read('cat', path)))
        print(read('ls', '-lZ', path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adb', default='adb')
    parser.add_argument('--serial', required=True)
    args = parser.parse_args()

    def read(*command):
        return subprocess.check_output([args.adb, '-s', args.serial, 'shell', *command],
                                       text=True, timeout=10).strip()

    root = Path(__file__).resolve().parents[1]
    nodes = json.loads((root / 'power/powerhint.json').read_text())['Nodes']
    labels = (root / 'sepolicy/vendor/genfs_contexts').read_text()
    boot_id = read('cat', '/proc/sys/kernel/random/boot_id')
    verify(nodes, {tuple(s.split()) for s in labels.splitlines()}, read)
    if read('cat', '/proc/sys/kernel/random/boot_id') != boot_id:
        raise RuntimeError('Device restarted during validation')
    print('PASS: topology, available rates and board genfscon paths only.', boot_id)


if __name__ == '__main__':
    main()
