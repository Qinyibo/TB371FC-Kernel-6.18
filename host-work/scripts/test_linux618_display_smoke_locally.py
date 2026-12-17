import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile


source = Path(sys.argv[1]).read_text()
for mode in ('valid-display', 'delayed-sysfs', 'wrong-stride', 'valid-display-touch', 'two-touch-devices'):
    with tempfile.TemporaryDirectory(prefix=f'display-smoke-{mode}-') as temp:
        fixture = Path(temp)
        fb = fixture / 'sys/class/graphics/fb0'
        fb.mkdir(parents=True)
        (fixture / 'dev').mkdir()
        (fixture / 'dev/fb0').symlink_to('/dev/null')
        attributes = {'name': 'msmdrmfb', 'virtual_size': '2944,1840', 'bits_per_pixel': '32',
                      'stride': '12000' if mode == 'wrong-stride' else '11776'}
        for name, value in attributes.items():
            if mode == 'delayed-sysfs' and name == 'stride':
                (fixture / 'delayed-stride').write_text(value + '\n')
                continue
            (fb / name).write_text(value + '\n')
        if 'touch' in mode:
            (fixture / 'lib/firmware').mkdir(parents=True)
            (fixture / 'dev/input').mkdir()
            event_count = 2 if mode == 'two-touch-devices' else 1
            for i in range(event_count):
                event = f'event{i}'
                info = fixture / 'sys/class/input' / event / 'device'
                info.mkdir(parents=True)
                (info / 'name').write_text('NVTCapacitiveTouchScreen\n')
                (fixture / 'dev/input' / event).symlink_to('/dev/zero')
            (fixture / 'example-event').write_bytes(struct.pack('<qqHHi', 1, 2, 3, 53, 1000))

        busybox = fixture / 'mock-busybox'
        busybox.write_text('''#!/bin/sh
applet=$1
shift
case "$applet" in
    dd) printf '%s\\n' "$*" > "$FIXTURE/paint" ;;
    timeout) cp "$FIXTURE/example-event" "$FIXTURE/dev/tb371fc-touch-sample" ;;
    wc|od) exec "/usr/bin/$applet" "$@" ;;
    sleep) if [ -f "$FIXTURE/delayed-stride" ]; then
               mv "$FIXTURE/delayed-stride" "$FIXTURE/sys/class/graphics/fb0/stride"
           fi ;;
    *) exit 1 ;;
esac
''')
        busybox.chmod(0o755)
        script = fixture / 'smoke.sh'
        redirected = source.replace('/bin/busybox', str(busybox)).replace('> /dev/kmsg', '>> /dev/kmsg')
        script.write_text(re.sub(r'(?<![\w/])/(?:sys|dev|test|lib)(?=/|[\s"\'])',
                                 lambda match: temp + match[0], redirected))
        subprocess.run(['dash', str(script)], check=True, timeout=2, env={**os.environ, 'FIXTURE': temp})
        log = (fixture / 'dev/kmsg').read_text()
        if mode == 'wrong-stride':
            assert not (fixture / 'paint').exists() and 'Unexpected framebuffer' in log
        else:
            assert (fixture / 'paint').exists() and 'color bars sent' in log
        if mode == 'valid-display-touch':
            assert 'Recorded 24 bytes' in log and '0003 0035 03e8 0000' in log
        if mode == 'two-touch-devices':
            assert 'Multiple Novatek touch event nodes' in log
            assert not (fixture / 'dev/tb371fc-touch-sample').exists()
        print(f'PASS {mode}')
