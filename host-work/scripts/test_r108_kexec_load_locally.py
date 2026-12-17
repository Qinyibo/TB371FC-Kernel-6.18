import os
from pathlib import Path
import subprocess
import sys
import tempfile


source = Path(sys.argv[1]).read_text()
for mode in ('load-unload', 'bad-checksum', 'occupied', 'load-fails'):
    with tempfile.TemporaryDirectory(prefix=f'kexec-check-{mode}-') as temp:
        fixture = Path(temp)
        (fixture / 'payload').mkdir()
        (fixture / 'payload/cmdline').write_text('rdinit=/init\n')
        (fixture / 'loaded').write_text('1\n' if mode == 'occupied' else '0\n')
        busybox = fixture / 'mock-busybox'
        busybox.write_text('''#!/bin/sh
case "$1" in
    sha256sum) [ "$MODE" != bad-checksum ] ;;
    sleep) exit 0 ;;
    *) exit 1 ;;
esac
''')
        kexec = fixture / 'mock-kexec'
        kexec.write_text('''#!/bin/sh
printf '%s\\n' "$*" >> "$FIXTURE/actions"
case "$*" in
    '-c -l ./Image --dtb=./board.dtb --initrd=./initramfs.cpio.gz --append=rdinit=/init')
        [ "$MODE" != load-fails ] && printf '1\\n' > "$FIXTURE/loaded" ;;
    '-u') printf '0\\n' > "$FIXTURE/loaded" ;;
    *) exit 1 ;;
esac
''')
        for file in (busybox, kexec):
            file.chmod(0o755)
        replacements = {'/bin/busybox': busybox, '/sys/kernel/kexec_loaded': fixture / 'loaded',
                        '/payload': fixture / 'payload', '/dev/kmsg': fixture / 'log', '/sbin/kexec': kexec}
        script = source.replace('> /dev/kmsg', '>> /dev/kmsg')
        for original, replacement in replacements.items():
            script = script.replace(original, str(replacement))
        entry = fixture / 'loader.sh'
        entry.write_text(script)
        result = subprocess.run(['dash', str(entry)], timeout=2, env={**os.environ, 'FIXTURE': temp, 'MODE': mode})
        log = (fixture / 'log').read_text()
        action_file = fixture / 'actions'
        actions = action_file.read_text().splitlines() if action_file.exists() else []
        if mode == 'load-unload':
            assert result.returncode == 0
            assert len(actions) == 2 and actions[0].startswith('-c -l ') and actions[1] == '-u'
            assert 'kexec_loaded=1' in log and 'kexec_loaded=0 after unload' in log
        else:
            assert result.returncode == 1
            assert len(actions) == (1 if mode == 'load-fails' else 0)
            assert 'kexec_loaded=1' not in log
        print(f'PASS {mode}')
