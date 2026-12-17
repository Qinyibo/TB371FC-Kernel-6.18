import json
from pathlib import Path
import sys
import time

from serial.tools import list_ports
import serial

run = Path(__file__).resolve().parents[1]
baseline = run.parent / 'tianma-device01-73193d6'
sys.path.insert(0, str(baseline / 'tools'))
from device_helper import FASTBOOT, await_value, fastboot_ready, invoke, runner, device

STAGE1 = 'TB371FC-R108-STAGE1'
STAGE2 = 'TB371FC-LINUX618-DIAG'
PASS = b'TB371FC_ANDROID_FIRSTSTAGE_PASS'
FAIL = b'TB371FC_ANDROID_FIRSTSTAGE_FAIL'
REBOOT = b'TB371FC_ANDROID_REBOOT_BOOTLOADER'


def capture(output):
    deadline = time.monotonic() + 165
    stage1_sent = False
    stage2 = bytearray()
    stage1 = bytearray()
    port = None
    reported = False
    diagnosed_at = None
    try:
        with (output / 'stage1-cdc.log').open('wb') as first, (output / 'stage2-cdc.log').open('wb') as second:
            while time.monotonic() < deadline:
                endpoints = [p for p in list_ports.comports()
                             if p.vid == 0x1d6b and p.pid == 0x0104 and p.serial_number in {STAGE1, STAGE2}]
                if len(endpoints) > 1:
                    raise RuntimeError('Ambiguous TB371FC CDC endpoints')
                if not endpoints:
                    if port is not None:
                        port.close()
                        port = None
                    if REBOOT in stage2 or (diagnosed_at is not None and time.monotonic() - diagnosed_at > 2 and runner.is_fastboot(device)):
                        break
                    time.sleep(0.15)
                    continue
                entry = endpoints[0]
                try:
                    if port is None or port.port != entry.device:
                        if port is not None:
                            port.close()
                        port = serial.Serial(entry.device, 115200, timeout=0.10, write_timeout=2)
                        print(f'Opened {entry.serial_number} {entry.device}', flush=True)
                        if entry.serial_number == STAGE2:
                            diagnosed_at = time.monotonic()
                            deadline = time.monotonic() + 110
                    data = port.read(65536)
                    if entry.serial_number == STAGE1:
                        first.write(data)
                        if not stage1_sent:
                            stage1.extend(data)
                            markers = (b'online CPUs: 0\n', b'6.18 handoff ready: waiting for one host trigger')
                            normalized = stage1.replace(b'\r\n', b'\n')
                            if all(m in normalized for m in markers):
                                port.write(b'TB371FC-LINUX618\n')
                                port.flush()
                                stage1_sent = True
                                print('Triggered Android kernel handoff', flush=True)
                    else:
                        second.write(data)
                        second.flush()
                        stage2.extend(data)
                        if not reported and (PASS in stage2 or FAIL in stage2):
                            reported = True
                            print('Received Android first-stage result', flush=True)
                        if REBOOT in stage2:
                            break
                except (serial.SerialException, OSError):
                    if port is not None:
                        port.close()
                        port = None
                    time.sleep(0.15)
    finally:
        if port is not None:
            port.close()
    return bytes(stage2)


def main():
    candidate = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else run / 'candidate'
    output = run / (sys.argv[1] if len(sys.argv) > 1 else 'test-001')
    output.mkdir(exist_ok=False)
    image = candidate / 'tb371fc-android16-firststage.img'
    digest, name = (candidate / 'recovery.sha256').read_text().split()
    if name != image.name:
        raise ValueError('Unexpected recovery manifest artifact')
    runner.verify_image(image, digest)
    target = await_value(12, fastboot_ready)
    (output / 'preflight.json').write_text(json.dumps({**target, 'candidate_sha256': digest}, indent=2) + '\n')
    flash = invoke(FASTBOOT, 'flash', 'recovery_a', str(image), timeout=40)
    (output / 'flash.log').write_text(flash)
    print(flash, end='', flush=True)
    boot = invoke(FASTBOOT, 'reboot', 'recovery')
    (output / 'reboot-recovery.log').write_text(boot)
    evidence = capture(output)
    target = await_value(45, fastboot_ready)
    (output / 'returned-fastboot.json').write_text(json.dumps(target, indent=2) + '\n')
    expected = (b'TB371FC_ANDROID_STORAGE_RO disks=6', b'TB371FC_ANDROID_LOOP_RO device=loop0',
                b'TB371FC_ANDROID_FIRSTSTAGE_PASS pid=1 root=ext4 ro next=selinux_setup observer=fixture',
                b'TB371FC_ANDROID_ROOT_MOUNT /dev/block/loop0 / ext4 ro,')
    if not all(marker in evidence for marker in expected):
        raise RuntimeError('Android first-stage readonly mount evidence incomplete')
    for line in evidence.splitlines():
        if b'TB371FC_ANDROID_' in line:
            print(line.decode(errors='replace'))
    print('Finished native Android first-stage read-only mount probe and returned to Fastboot.')


if __name__ == '__main__':
    main()
