import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


scripts = Path(sys.argv[1])
for probe, modes in {'adreno': ('one', 'none', 'multiple'), 'pcie': ('one', 'wrong-domain', 'none')}.items():
    source = (scripts / f'tb371fc-linux618-{probe}-probe.sh').read_text()
    for mode in modes:
        with tempfile.TemporaryDirectory(prefix=f'{probe}-{mode}-') as temp:
            root = Path(temp)
            (root / 'dev/dri').mkdir(parents=True)
            (root / 'sys/bus/pci/devices').mkdir(parents=True)
            if probe == 'adreno' and mode in ('one', 'multiple'):
                (root / 'dev/dri/renderD128').symlink_to('/dev/null')
                if mode == 'multiple':
                    (root / 'dev/dri/renderD129').symlink_to('/dev/null')
            if probe == 'pcie' and mode != 'none':
                domain = '0000' if mode == 'one' else '0001'
                entry = root / f'sys/bus/pci/devices/{domain}:01:00.0'
                entry.mkdir(parents=True)
                for name, value in {'vendor': '0x17cb', 'device': '0x1101',
                                    'subsystem_vendor': '0x17aa', 'subsystem_device': '0x0000'}.items():
                    (entry / name).write_text(value + '\n')

            busybox = root / 'mock-busybox'
            busybox.write_text('''#!/bin/sh
applet=$1
shift
case "$applet" in
    sleep) exit 0 ;;
    insmod) exit 0 ;;
    timeout) printf '%s\\n' "$*" > "$FIXTURE/open" ;;
    dmesg) printf 'adreno mock driver event\\npcie mock link event\\n' ;;
    grep|tail) exec "/usr/bin/$applet" "$@" ;;
    *) exit 127 ;;
esac
''')
            busybox.chmod(0o755)
            adjusted = source.replace('/bin/busybox', str(busybox)).replace('> /dev/kmsg', '>> /dev/kmsg')
            entrypoint = root / 'probe.sh'
            entrypoint.write_text(re.sub(r'(?<![\w/])/(?:sys|dev)(?=/|[\s"\'])',
                                         lambda match: temp + match[0], adjusted))
            result = subprocess.run(['dash', str(entrypoint)], timeout=3,
                                    env={**os.environ, 'FIXTURE': temp})
            log = (root / 'dev/kmsg').read_text()
            assert result.returncode == (1 if mode == 'multiple' else 0)
            if probe == 'adreno':
                assert (root / 'open').exists() == (mode == 'one')
                if mode == 'one':
                    assert 'Opened' in log and 'Rendering remains untested' in log
                if mode == 'multiple':
                    assert 'Multiple DRM render nodes' in log
                if mode == 'none':
                    assert 'No DRM render node' in log
            elif mode == 'one':
                assert '0000:01:00.0: 0x17cb:0x1101 subsystem 0x17aa:0x0000' in log
            else:
                assert 'No QCA6390 PCIe endpoint' in log
                assert 'pcie mock link event' in log
            print(f'PASS {probe} {mode}')
