#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Collect Android and host evidence without rebooting or flashing the tablet."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time


SNAPSHOT = (
    'cat /proc/uptime; printf "boot_id="; cat /proc/sys/kernel/random/boot_id; '
    'for k in sys.boot_completed init.svc.audioserver init.svc.vendor.audio-hal; '
    'do printf "%s=%s\\n" "$k" "$(getprop "$k")"; done; '
    'for s in activity window media.audio_flinger media.audio_policy; '
    'do service check "$s"; done; '
    'for f in state timeout pretimeout timeleft; do '
    'p=/sys/class/watchdog/watchdog0/$f; '
    'if [ -r "$p" ]; then printf "watchdog_%s=" "$f"; cat "$p" || :; fi; done'
)


def invoke(command, env, timeout=3):
    try:
        result = subprocess.run(command, capture_output=True, env=env, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, 'command timed out'
    data = result.stdout if result.returncode == 0 else result.stdout + result.stderr
    return result.returncode, data.decode('utf-8', errors='replace').strip()


def stamp():
    return {
        'utc': datetime.now(timezone.utc).isoformat(timespec='milliseconds'),
        'host_monotonic_ns': time.monotonic_ns(),
    }


def adb_server_has_device(port, serial):
    # Query the existing smart socket so the collector never starts a
    # competing ADB server that could claim a newly enumerated interface.
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=0.35) as connection:
            connection.sendall(b'000chost:devices')
            with connection.makefile('rb') as reply:
                if reply.read(4) != b'OKAY':
                    return False
                size = int(reply.read(4), 16)
                listing = reply.read(size).decode('utf-8', errors='replace')
    except (OSError, ValueError):
        return False
    return any(line.split() == [serial, 'device'] for line in listing.splitlines())


def save_jsonl(path, record):
    with path.open('a', encoding='utf-8', newline='\n') as stream:
        print(json.dumps(record, ensure_ascii=False), file=stream)


def close_streams(active):
    for proc in active.values():
        if proc.poll() is None:
            proc.terminate()
    for proc in active.values():
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    active.clear()


def windows_usb_state(env, bootloader_id):
    command = [
        'powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
        'Get-PnpDevice -PresentOnly | Where-Object InstanceId -in '
        "'USB\\VID_1D6B&PID_0104\\TB371FC-R108-STAGE1',"
        "'USB\\VID_1D6B&PID_0104\\TB371FC-LINUX618-DIAG',"
        "'USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG',"
        f"'{bootloader_id}' | "
        'Select-Object -ExpandProperty InstanceId',
    ]
    code, output = invoke(command, env, timeout=5)
    return output.splitlines() if code == 0 else None


def stream_commands(watchdog):
    commands = {
        'android-logcat.txt': [
            'logcat', '-b', 'main', '-b', 'system', '-b', 'crash', '-b', 'events',
            '-v', 'threadtime', '-T', '500',
        ],
        'kernel-kmsg.txt': ['shell', 'cat /dev/kmsg'],
    }
    if watchdog:
        name = f'tb371fc-host-{os.getpid()}'
        commands['watchdog-trace.txt'] = ['shell', (
            'set -eu; root=/sys/kernel/tracing; '
            'if [ ! -d "$root/events/watchdog" ]; then mount -t tracefs tracefs "$root"; fi; '
            f'node=$root/instances/{name}; mkdir "$node"; '
            'trap \'echo 0 > "$node/events/watchdog/enable"; rmdir "$node"\' EXIT; '
            'echo 16 > "$node/buffer_size_kb"; echo 1 > "$node/events/watchdog/enable"; '
            'printf "trace_ready uptime="; cat /proc/uptime; cat "$node/trace_pipe"'
        )]
    return commands


def desktop_evidence(adb, out, env):
    code, state = invoke(adb + ['shell', (
        'cat /proc/uptime /proc/sys/kernel/random/boot_id; '
        'getprop sys.boot_completed; pidof system_server surfaceflinger; '
        'timeout 3 dumpsys activity activities | grep -E "topResumedActivity|mResumedActivity"; '
        'for f in status enabled modes; do '
        'cat /sys/class/drm/card0-DSI-1/$f 2>/dev/null || :; done; '
        'getevent -lp'
    )], env, timeout=8)
    (out / 'desktop-state.txt').write_text(state + '\n', encoding='utf-8')
    try:
        image = subprocess.run(adb + ['exec-out', 'screencap', '-p'],
                               capture_output=True, env=env, timeout=8)
    except subprocess.TimeoutExpired:
        return {'state_exit_code': code, 'screenshot': False, 'reason': 'screencap timeout'}
    valid = image.returncode == 0 and image.stdout.startswith(b'\x89PNG\r\n\x1a\n')
    if valid:
        (out / 'desktop.png').write_bytes(image.stdout)
    return {'state_exit_code': code, 'screenshot': valid, 'screencap_exit_code': image.returncode}


def write_manifest(out, cdc_dir):
    sources = [path for path in out.iterdir() if path.is_file()]
    if cdc_dir:
        for name in ('stage1-cdc.log', 'stage2-cdc.log', 'returned-fastboot.json'):
            path = cdc_dir / name
            if path.is_file():
                sources.append(path)
    with (out / 'SHA256SUMS').open('w', encoding='utf-8', newline='\n') as manifest:
        for path in sorted(sources):
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            label = path.name if path.parent == out else str(path.resolve())
            print(f'{digest}  {label}', file=manifest)


def collect(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, 'ADB_LIBUSB': '1'}
    ports = tuple(dict.fromkeys(args.adb_port))
    fastboot = [args.fastboot, 'devices']
    active = {}
    commands = stream_commands(args.watchdog)
    mode = None
    attached_port = None
    usb = None
    shell_ok = None
    observed_boot = False
    boot_complete = False
    stream_failures = {}
    deadline = time.monotonic() + args.seconds
    bootloader_id = f'USB\\VID_18D1&PID_D00D\\{args.fastboot_serial.upper()}'

    def event(name, **fields):
        record = {**stamp(), 'event': name, **fields}
        save_jsonl(out / 'events.jsonl', record)
        print(json.dumps(record, ensure_ascii=False), flush=True)

    event('capture_started', output=str(out), adb_ports=ports)
    try:
        while time.monotonic() < deadline:
            check_at = stamp()
            candidates = ports if attached_port is None else (
                attached_port, *(port for port in ports if port != attached_port)
            )
            port = next((candidate for candidate in candidates
                         if adb_server_has_device(candidate, args.adb_serial)), None)
            if port is not None:
                state = 'adb'
            elif os.name == 'nt':
                found = windows_usb_state(env, bootloader_id)
                if found != usb:
                    event('usb_changed', matching_interfaces=found)
                    usb = found
                interfaces = [entry.upper() for entry in found or []]
                state = 'fastboot' if bootloader_id in interfaces else 'not_ready'
                observed_boot |= any('VID_1D6B' in entry for entry in interfaces)
            else:
                fastboot_code, listing = invoke(fastboot, env)
                detected = fastboot_code == 0 and any(
                    line.split()[:1] == [args.fastboot_serial] for line in listing.splitlines()
                )
                state = 'fastboot' if detected else 'not_ready'

            if state != mode or port != attached_port:
                event('transport_changed', transport=state, adb_port=port)
                close_streams(active)
                stream_failures.clear()
                shell_ok = None
                mode = state
                attached_port = port
            if state == 'adb':
                observed_boot = True
                adb = [args.adb, '-P', str(port), '-s', args.adb_serial]
                for name, command in commands.items():
                    proc = active.get(name)
                    if proc is not None and proc.poll() is not None:
                        count = stream_failures.get(name, 0) + 1
                        stream_failures[name] = count
                        event('stream_stopped', file=name, exit_code=proc.returncode, attempts=count)
                        del active[name]
                    if name not in active and stream_failures.get(name, 0) < 2:
                        with (out / name).open('ab') as stream:
                            active[name] = subprocess.Popen(
                                adb + command, stdout=stream, stderr=subprocess.STDOUT, env=env,
                            )
                shell_code, snapshot = invoke(adb + ['shell', SNAPSHOT], env, timeout=4)
                save_jsonl(out / 'snapshots.jsonl', {
                    **check_at, 'adb_port': port, 'exit_code': shell_code, 'snapshot': snapshot,
                })
                reachable = shell_code == 0
                if reachable != shell_ok:
                    event('shell_reachable' if reachable else 'shell_unresponsive')
                    shell_ok = reachable
                if not boot_complete and 'sys.boot_completed=1' in snapshot.splitlines():
                    event('android_boot_completed')
                    boot_complete = True
                    if args.capture_desktop:
                        event('desktop_evidence', **desktop_evidence(adb, out, env))
            if state == 'fastboot' and observed_boot and args.stop_on_fastboot:
                event('tablet_returned_to_fastboot', serial=args.fastboot_serial)
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        event('capture_interrupted')
    finally:
        close_streams(active)
        event('capture_finished', transport=mode, boot_completed=boot_complete)
        write_manifest(out, args.cdc_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new directory for this capture')
    parser.add_argument('--adb', default='D:/TB371FC/platform-tools/adb.exe')
    parser.add_argument('--fastboot', default='D:/TB371FC/platform-tools/fastboot.exe')
    parser.add_argument('--adb-port', type=int, action='append',
                        help='an existing local ADB server port, repeatable (default: 5039)')
    parser.add_argument('--adb-serial', default='TB371FC-LINUX618-DIAG')
    parser.add_argument('--fastboot-serial', default='HA1W0JA3')
    parser.add_argument('--seconds', type=int, default=420)
    parser.add_argument('--interval', type=float, default=2)
    parser.add_argument('--watchdog', action='store_true', help='enable a private tracefs instance')
    parser.add_argument('--capture-desktop', action='store_true',
                        help='save a screenshot and runtime display state at boot completion')
    parser.add_argument('--stop-on-fastboot', action='store_true')
    parser.add_argument('--cdc-dir', type=Path, help='existing runner directory with CDC logs')
    args = parser.parse_args()
    args.adb_port = args.adb_port or [5039]
    if any(not 1 <= port <= 65535 for port in args.adb_port):
        parser.error('ADB ports must be in 1..65535')
    if args.seconds <= 0 or args.interval <= 0:
        parser.error('capture duration and polling interval must be positive')
    if not args.fastboot_serial.isascii() or not args.fastboot_serial.isalnum():
        parser.error('the Fastboot serial must be alphanumeric')
    collect(args)


if __name__ == '__main__':
    main()
