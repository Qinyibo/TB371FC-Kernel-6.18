import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import sys
import time

from concurrent.futures import ThreadPoolExecutor
import serial
from serial.tools import list_ports
from device_helper import (
    ADB, BACKUP, BACKUP_SHA, FASTBOOT, android_ready, await_value, device,
    fastboot_ready, invoke, partitions_verified, runner,
)

RUN = Path(os.environ.get(
    'TB371FC_LOS_RUN',
    Path(__file__).resolve().parents[3] / 'artifacts/2026-11-28/android16-firststage-device01-73193d6',
)).resolve()
CANDIDATE = RUN / os.environ.get('TB371FC_CANDIDATE', 'candidate-test-006')
TRANSPORT = Path(os.environ.get('TB371FC_LOS_TRANSPORT', RUN / 'candidate-test-006' / 'transport-local'))
STAGE1 = 'TB371FC-R108-STAGE1'
STAGE2 = 'TB371FC-LINUX618-DIAG'
READY = re.compile(rb'TB371FC_ANDROID_IMAGE_READY (system|vendor|data) (\d+)')
ACCEPT = re.compile(rb'TB371FC_ANDROID_IMAGE_ACCEPT (system|vendor|data) (\d+)')
CHUNK_READY = re.compile(rb'TB371FC_NATIVE_CHUNK_READY (system|vendor|data) (\d{5}) (\d+) ([1-3]) ([0-9a-f]{64})')
KEYMINT_VINTF = re.compile(rb'Caller\(pid=(\d+),[^)]*\) Found '
                          rb'android[.]hardware[.]security[.]keymint[.]IKeyMintDevice/default')
CDC_WRITE_SIZE = 8 * 1024
NCM_HOST = '192.168.237.1'
NCM_TABLET = ('192.168.237.2', 3716)
NCM_PACED_BYTES_PER_SECOND = 8 * 1024 * 1024
KEYMINT_LINKER = (
    b"echo KEYMINT_LINKER_LIST; "
    b"timeout 5 env LD_LIBRARY_PATH=/vendor/lib64/tb371fc-soft-security /system/bin/linker64 --list "
    b"/vendor/bin/hw/android.hardware.security.keymint-service 2>&1; echo \"KEYMINT_LINKER_RC=$?\"; "
)
CONSOLE_PROBE = (
    b"echo TB371FC_ANDROID_CONSOLE_BEGIN; id; uname -r; "
    b"for p in ro.build.version.sdk ro.boot.slot_suffix sys.boot_completed "
    b"init.svc.watchdogd-gsi init.svc.servicemanager init.svc.adbd init.svc.zygote apexd.status "
    b"sys.usb.config sys.usb.state sys.usb.ffs.ready sys.usb.controller; do "
    b'echo "$p=$(getprop "$p")"; done; '
    b"grep -E '/dev/block/loop| /dev/binderfs ' /proc/self/mountinfo; "
    b"ls -ld /dev/usb-ffs/adb /config/usb_gadget/g1 /dev/qseecom; "
    b"echo TB371FC_ANDROID_CONSOLE_END\n"
)
BOOT_PROBE = (
    b"echo TB371FC_ANDROID_CONSOLE_BEGIN; "
    b"for i in 1 2 3 4 5 6 7 8; do "
    b'complete=$(getprop sys.boot_completed); '
    b'echo "TB371FC_ANDROID_BOOT_STATUS complete=$complete '
    b'zygote=$(getprop init.svc.zygote) surfaceflinger=$(getprop init.svc.surfaceflinger) '
    b'bootanim=$(getprop init.svc.bootanim) adbd=$(getprop init.svc.adbd)"; '
    b'pidof system_server; [ "$complete" = 1 ] && break; sleep 15; done; '
    b"timeout 6 logcat -b all -d -v brief | grep -Ei "
    b"'fatal|boot_progress|systemserver|surfaceflinger|composer|allocator|gralloc|hwservicemanager' | tail -n 100; "
    b"echo TB371FC_ANDROID_CONSOLE_END\n"
)
SECURITY_PROBE = (
    b"echo TB371FC_ANDROID_CONSOLE_BEGIN; id; uname -r; getenforce; "
    b"echo CPUS; cat /sys/devices/system/cpu/online; "
    b"echo WATCHDOG; cat /sys/class/watchdog/watchdog0/state /sys/class/watchdog/watchdog0/timeout; "
    b"for p in ro.build.version.sdk ro.boot.slot_suffix sys.boot_completed apexd.status init.svc.apexd "
    b"init.svc.vendor.keymint-default init.svc.vendor.gatekeeper_nonsecure "
    b"init.svc.keystore2 init.svc.vold init.svc.zygote init.svc.adbd "
    b"init.svc.watchdogd-gsi init.svc.watchdogd init.svc.surfaceflinger "
    b"sys.usb.config sys.usb.state sys.usb.ffs.ready sys.usb.controller; do "
    b'echo "$p=$(getprop "$p")"; done; '
    b'for pid in $(pidof android.hardware.security.keymint-service); do '
    b'echo "KEYMINT_MAPS pid=$pid"; '
    b'grep -E "(libc[+][+]|libcrypto)[.]so$" "/proc/$pid/maps"; done; '
    + KEYMINT_LINKER
    + b"timeout 5 logcat -b all -d | grep -Ei 'keymint|keystore2|gatekeeper|linker|adbd|earlyBootEnded' | tail -n 65; "
    b"for s in android.hardware.security.keymint.IKeyMintDevice/default "
    b"android.hardware.security.keymint.IRemotelyProvisionedComponent/default "
    b"android.hardware.security.secureclock.ISecureClock/default "
    b"android.hardware.security.sharedsecret.ISharedSecret/default "
    b"android.hardware.security.sharedsecret.ISharedSecret/gatekeeper "
    b"android.hardware.gatekeeper.IGatekeeper/default android.security.maintenance; "
    b'do timeout 5 service check "$s"; done; '
    b"ls -ld /dev/usb-ffs/adb /apex/com.android.adbd/bin/adbd; "
    b"ls /sys/class/udc /config/usb_gadget/tb371fc-diag/functions; "
    b"ps -A | grep -E 'watchdogd|system_server|surfaceflinger'; "
    b"if timeout 5 service check android.hardware.security.keymint.IKeyMintDevice/default | grep -q ': found$'; then "
    b'for attempt in 1 2 3 4 5 6 7 8 9 10 11 12; do '
    b'complete=$(getprop sys.boot_completed); '
    b'echo "TB371FC_ANDROID_FRAMEWORK complete=$complete adbd=$(getprop init.svc.adbd) '
    b'zygote=$(getprop init.svc.zygote) surfaceflinger=$(getprop init.svc.surfaceflinger)"; '
    b'[ "$complete" = 1 ] && break; sleep 5; done; fi; '
    b"echo TB371FC_ANDROID_CONSOLE_END\n"
)


def send_over_ncm(path, pace):
    until = time.monotonic() + 45
    while True:
        try:
            peer = socket.create_connection(NCM_TABLET, timeout=2, source_address=(NCM_HOST, 0))
            break
        except OSError as exc:
            if time.monotonic() >= until:
                raise TimeoutError(f'USB NCM connection to {NCM_TABLET[0]} did not become ready') from exc
            time.sleep(0.25)
    with peer, path.open('rb') as source:
        peer.settimeout(30)
        if pace:
            while chunk := source.read(64 * 1024):
                started = time.monotonic()
                peer.sendall(chunk)
                interval = len(chunk) / NCM_PACED_BYTES_PER_SECOND
                time.sleep(max(0, interval - (time.monotonic() - started)))
        else:
            with peer.makefile('wb') as output:
                shutil.copyfileobj(source, output, 256 * 1024)
        peer.shutdown(socket.SHUT_WR)
        print(f'Host sent {path.stat().st_size:,} bytes over USB NCM for {path.name}', flush=True)


def send(port, name, size, stage_log, pending, pace=False, ncm=False):
    path = TRANSPORT / f'{name}.gz'
    if path.stat().st_size != size:
        raise RuntimeError(f'Size mismatch for {path.name}')
    print(f'Sending {name}, {size:,} bytes', flush=True)
    if ncm:
        with ThreadPoolExecutor(max_workers=1) as pool:
            transfer = pool.submit(send_over_ncm, path, pace)
            while not transfer.done():
                try:
                    chunk = port.read(8192)
                except (serial.SerialException, OSError):
                    break
                if chunk:
                    stage_log.write(chunk)
                    pending.extend(chunk)
            transfer.result()
        return
    sent = 0
    tick = time.monotonic()
    chunk_size = 4096 if pace else CDC_WRITE_SIZE
    with path.open('rb') as source:
        while chunk := source.read(chunk_size):
            try:
                written = port.write(chunk)
            except serial.SerialTimeoutException as exc:
                raise RuntimeError(f"{name}: CDC write timed out after {sent:,} confirmed bytes") from exc
            if written != len(chunk):
                raise RuntimeError(f"{name}: short CDC write at {sent:,} bytes ({written}/{len(chunk)})")
            sent += len(chunk)
            if sent == len(chunk):
                print(f'{name}: first {sent:,} transport bytes written', flush=True)
            if available := port.in_waiting:
                stage_log.write(port.read(available))
            if pace:
                time.sleep(0.001)
            if time.monotonic() - tick >= 20:
                print(f'{name}: {sent:,}/{size:,}', flush=True)
                tick = time.monotonic()
    port.flush()
    print(f'Sent {name}', flush=True)


def capture(output, resume=False, console_probe=None, pace=False, ncm=False):
    stage1 = bytearray()
    pending = bytearray()
    sent = set()
    requested = {}
    chunk_attempts = set()
    announced = {}
    triggered = False
    stage1_endpoint = None
    saw_stage2 = False
    port = None
    deadline = time.monotonic() + 180
    probe_after = None
    probes_sent = 0
    probe_started = False
    early_linker_sent = False
    transport_failure = None
    try:
        with (output / 'stage1-cdc.log').open('ab', buffering=0) as first, (output / 'stage2-cdc.log').open('ab', buffering=0) as second:
            while time.monotonic() < deadline:
                endpoints = [item for item in list_ports.comports()
                             if item.device and item.vid == 0x1d6b
                             and item.pid in ({0x0104, 0x0105, 0x0106} if ncm else {0x0104})
                             and item.serial_number in {STAGE1, STAGE2, None, ''}]
                if len(endpoints) > 1:
                    raise RuntimeError('Ambiguous CDC endpoints')
                if not endpoints:
                    if port:
                        port.close()
                        port = None
                    if triggered and runner.is_fastboot(device):
                        break
                    time.sleep(0.2)
                    continue
                entry = endpoints[0]
                first_stage = entry.pid == 0x0104 and (
                    entry.serial_number == STAGE1 or
                    (not entry.serial_number and (not triggered or entry.device == stage1_endpoint))
                )
                if port is None or port.port != entry.device:
                    if port:
                        port.close()
                    try:
                        port = serial.Serial(entry.device, 115200, timeout=0.1, write_timeout=10, xonxoff=False)
                    except (serial.SerialException, OSError):
                        port = None
                        time.sleep(0.2)
                        continue
                    print(f'Opened {entry.serial_number} {entry.device}', flush=True)
                    if not first_stage and not saw_stage2:
                        saw_stage2 = True
                        triggered = True
                        deadline = time.monotonic() + 1200
                        if resume:
                            size = (TRANSPORT / 'system.gz').stat().st_size
                            requested['system'] = size
                            port.write(f'{size}\n'.encode('ascii'))
                            port.flush()
                try:
                    chunk = port.read(65536)
                except (serial.SerialException, OSError):
                    port.close()
                    port = None
                    time.sleep(0.15)
                    continue
                if first_stage:
                    first.write(chunk)
                    stage1.extend(chunk.replace(b'\r\n', b'\n'))
                    if b'online CPUs: 0\n' in stage1 and b'6.18 handoff ready: waiting for one host trigger' in stage1:
                        if not triggered:
                            port.write(b'TB371FC-LINUX618\n')
                            stage1_endpoint = entry.device
                            triggered = True
                        else:
                            port.write(b'TB371FC-FASTBOOT\n')
                        port.flush()
                        stage1.clear()
                    continue
                second.write(chunk)
                if (console_probe and not probe_started and probe_after is not None
                        and probes_sent < 3 and time.monotonic() >= probe_after):
                    port.write(b'\nstty -echo\n' + console_probe)
                    port.flush()
                    probes_sent += 1
                    probe_after = time.monotonic() + 12
                pending.extend(chunk)
                while b'\n' in pending:
                    raw, _, pending = pending.partition(b'\n')
                    if b'TB371FC_ANDROID_' in raw or b'TB371FC_NATIVE_' in raw or b'TB371FC-LINUX618-DIAG:' in raw:
                        print(raw.decode(errors='replace'), flush=True)
                    if b'TB371FC_ANDROID_REBOOT_BOOTLOADER' in raw:
                        return False
                    if transport_failure is not None:
                        continue
                    if block := CHUNK_READY.search(raw):
                        image, sequence, size, attempt, digest = (item.decode() for item in block.groups())
                        request = (image, sequence, attempt)
                        if request in chunk_attempts:
                            continue
                        if not ncm or not 0 < int(size) <= 8 * 1024 * 1024:
                            raise RuntimeError('Unexpected NCM chunk request')
                        chunk_attempts.add(request)
                        key = f'chunks/{image}.{sequence}'
                        with (TRANSPORT / f'{key}.gz').open('rb') as source:
                            if hashlib.file_digest(source, 'sha256').hexdigest() != digest:
                                raise RuntimeError(f'Host chunk checksum mismatch: {key}')
                        try:
                            send(port, key, int(size), second, pending, pace, ncm=True)
                        except OSError as exc:
                            print(f'{key} attempt {attempt}: {exc}. Waiting for board retry', flush=True)
                        continue
                    if console_probe and probe_after is None and any(mark in raw for mark in (
                        b'TB371FC_NATIVE_WATCHDOG_RELEASED', b'TB371FC_NATIVE_WATCHDOG_RETAINED',
                        b'TB371FC_NATIVE_WATCHDOG_KERNEL',
                    )):
                        probe_after = time.monotonic() + (55 if console_probe == SECURITY_PROBE else 25)
                    if probes_sent and raw.strip().endswith(b'TB371FC_ANDROID_CONSOLE_BEGIN'):
                        probe_started = True
                    if probes_sent and raw.strip() == b'TB371FC_ANDROID_CONSOLE_END':
                        port.write(b'reboot bootloader\n')
                        port.flush()
                        return True
                    if console_probe == SECURITY_PROBE and not early_linker_sent:
                        if keymint := KEYMINT_VINTF.search(raw):
                            pid = keymint[1]
                            port.write(b'\necho TB371FC_ANDROID_EARLY_KEYMINT; '
                                       b'grep -E "(libc[+][+]|libcrypto)[.]so$" /proc/' + pid
                                       + b'/maps; ' + KEYMINT_LINKER + b'\n')
                            port.flush()
                            early_linker_sent = True
                    if match := READY.search(raw):
                        name, advertised_size = match[1].decode(), int(match[2])
                        if name in announced:
                            if announced[name] != advertised_size:
                                raise RuntimeError(f'Conflicting image request for {name}')
                            continue
                        announced[name] = advertised_size
                        if name in requested:
                            continue
                        size = (TRANSPORT / f'{name}.gz').stat().st_size
                        requested[name] = size
                        port.write(f'{size}\n'.encode('ascii'))
                        port.flush()
                    if match := ACCEPT.search(raw):
                        name, size = match[1].decode(), int(match[2])
                        if requested.get(name) != size:
                            raise RuntimeError(f'Unexpected acceptance of {name} with {size} bytes')
                        if name in sent:
                            continue
                        try:
                            send(port, name, size, second, pending, pace, ncm)
                        except (TimeoutError, ConnectionError) as exc:
                            if not ncm:
                                raise
                            transport_failure = f'{name}: {type(exc).__name__}: {exc}'
                            (output / 'transport-error.txt').write_text(transport_failure + '\n')
                            print(f'NCM transfer failed. Capturing CDC until recovery: {transport_failure}',
                                  flush=True)
                            probe_after = None
                            continue
                        sent.add(name)
    finally:
        if port:
            port.close()


def main():
    compressed = {name: digest for digest, name in (
        line.split() for line in (TRANSPORT / 'transport.sha256').read_text().splitlines()
    )}
    images = {name: digest for digest, name in (
        line.split() for line in (CANDIDATE / 'images.sha256').read_text().splitlines()
    )}
    ncm = '--ncm' in sys.argv[2:]
    image_names = ('system', 'vendor', 'data')
    if '--nbd' in sys.argv[2:]:
        if not ncm:
            raise RuntimeError('--nbd requires the dedicated Stage-2 NCM endpoint')
        rows = [line.split() for line in (CANDIDATE / 'image-list').read_text().splitlines()]
        if len(rows) != 1 or rows[0][0] != 'data' or rows[0][2] != images['data.raw']:
            raise RuntimeError('--nbd requires a candidate that only transfers data to RAM')
        image_names = ('data',)
    for image_name in image_names:
        name = f'{image_name}.gz'
        payload = TRANSPORT / name
        with payload.open('rb') as source:
            actual = hashlib.file_digest(source, 'sha256').hexdigest()
        if actual != compressed[name]:
            raise RuntimeError(f'Compressed image checksum mismatch for {name}')
        # Different gzip encodings can carry the same audited raw image.
        with gzip.open(payload, 'rb') as source:
            actual = hashlib.file_digest(source, 'sha256').hexdigest()
        if actual != images[f'{image_name}.raw']:
            raise RuntimeError(f'Decompressed image checksum mismatch for {name}')
    output = RUN / sys.argv[1]
    output.mkdir()
    digest, name = (CANDIDATE / 'recovery.sha256').read_text().split()
    image = CANDIDATE / name
    runner.verify_image(image, digest)
    console_probe = None
    if '--security-probe' in sys.argv[2:]:
        console_probe = SECURITY_PROBE
    elif '--boot-probe' in sys.argv[2:]:
        console_probe = BOOT_PROBE
    elif '--console-probe' in sys.argv[2:]:
        console_probe = CONSOLE_PROBE
    if '--attach' in sys.argv[2:]:
        if not ncm:
            raise RuntimeError('--attach requires the dedicated Stage-2 NCM endpoint')
        console_complete = capture(output, resume=True, console_probe=console_probe, ncm=True)
        result = await_value(75, fastboot_ready)
        (output / 'returned-fastboot.json').write_text(json.dumps(result, indent=2) + '\n')
        if (output / 'transport-error.txt').is_file():
            raise RuntimeError((output / 'transport-error.txt').read_text().strip())
        if console_probe and not console_complete:
            raise RuntimeError('Returned to Fastboot without completing the Android console probe')
        return
    if '--reuse' not in sys.argv[2:]:
        runner.verify_image(BACKUP, BACKUP_SHA, exact_size=True)
        if android_ready():
            readback = partitions_verified()
            (output / 'original-recovery-readback.txt').write_text('\n'.join(readback) + '\n')
            invoke(ADB, 'reboot', 'bootloader')
    target = await_value(30, fastboot_ready)
    size = int(invoke(FASTBOOT, 'getvar', 'partition-size:recovery_a').split('0x')[1].split()[0], 16)
    if image.stat().st_size > size:
        raise RuntimeError('Recovery image exceeds the confirmed partition size')
    (output / 'preflight.json').write_text(json.dumps({**target, 'candidate_sha256': digest, 'partition_bytes': size}, indent=2) + '\n')
    if '--reuse' not in sys.argv[2:]:
        flash = runner.write_recovery(device, image, digest)
        (output / 'flash.log').write_text(flash)
        print(flash, end='', flush=True)
    boot = invoke(FASTBOOT, 'reboot', 'recovery')
    (output / 'reboot-recovery.log').write_text(boot)
    console_complete = capture(output, console_probe=console_probe, pace='--pace' in sys.argv[2:],
                               ncm=ncm)
    result = await_value(75, fastboot_ready)
    (output / 'returned-fastboot.json').write_text(json.dumps(result, indent=2) + '\n')
    if (output / 'transport-error.txt').is_file():
        raise RuntimeError((output / 'transport-error.txt').read_text().strip())
    if console_probe and not console_complete:
        raise RuntimeError('Returned to Fastboot without completing the Android console probe')


if __name__ == '__main__':
    main()
