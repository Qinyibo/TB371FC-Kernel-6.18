#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Collect host-side TB371FC evidence around a possible Android reset.

One command starts three independent host-side collectors so that a hung ADB
cannot blind the others:

  * USB enumeration timeline at sub-second cadence (`pnputil`, ~11 ms/call).
    Android USB (VID 1D6B PID 0104..0107), R108 stage-1 and Fastboot
    (VID 18D1 PID D00D) are classified and recorded separately.
  * CDC-ACM console capture (`console=ttyGS0` on the Android kernel), which
    does not need ADB: the COM port is discovered, reopened when it vanishes
    and followed across a COM number change.
  * ADB kernel (`/dev/kmsg`) and logcat streams, pumped through this process
    and fsynced; per-snapshot anchors carry `/proc/uptime`, `boot_id`, the
    device RTC, the printk level and the watchdog state/timeout/pretimeout.
    Every candidate ADB server port is probed each round, and a device that is
    merely listed is never taken as proof that `adb shell` answers.

Design rules that the 2026-11-30 review asked for, and where they live:

  * `--seconds` / `--post-loss-seconds` are enforced by `Deadline`, checked by
    the main loop; a loss can only *extend* the run, never shorten it.
  * ADB that is not there at start-up is not a loss (`Collector.note_adb`).
  * ADB loss never stops the CDC follower (three threads, one supervisor).
  * A failed `pnputil` call is not an empty device list
    (`Collector.note_usb_failure` keeps the previous state).
  * A failed COM enumeration is not an empty port list
    (`serial_ports` returns None, `CdcState.update` keeps the attachment).
  * pyserial is required for live CDC capture: no timeout-less blocking read.
  * ``--handshake`` makes this one process the only console owner: it reads the
    stage-1 CDC port, waits for both R108 markers and writes the trigger itself,
    so no second process has to compete for the same COM port.

When the tablet disappears the run continues to the extended deadline and
records re-enumeration.  At the end `timebase.json` fits kernel uptime against
host CLOCK_MONOTONIC per `boot_id` and reports, separately, the last log byte,
the ADB loss and the USB disconnect, plus the unlogged window left for the
reset hypothesis.

No device command is issued by this file: it only reads host state and the
read-only ADB/COM channels the runner already authorised.

Usage (canonical; the output directory is positional):

  python los23-evidence-collect.py D:\\capture\\test-079 \\
      --adb D:\\TB371FC\\platform-tools\\adb.exe \\
      --adb-serial TB371FC-LINUX618-DIAG \\
      --console-port COM7 --seconds 600 --post-loss-seconds 60

Offline (no hardware, no pyserial needed):

  python los23-evidence-collect.py --self-test
  python los23-evidence-collect.py OUT --simulate transcript.json
"""

import argparse
import ctypes
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

SNAPSHOT = (
    'cat /proc/uptime; '
    'printf "boot_id="; cat /proc/sys/kernel/random/boot_id; '
    'printf "rtc="; date +%s; '
    'printf "loglevel="; cat /proc/sys/kernel/printk; '
    'for k in sys.boot_completed init.svc.audioserver init.svc.vendor.audio-hal; '
    'do printf "%s=%s\\n" "$k" "$(getprop "$k")"; done; '
    'for s in activity window media.audio_flinger media.audio_policy; '
    'do service check "$s"; done; '
    'for f in state timeout pretimeout timeleft; do '
    'p=/sys/class/watchdog/watchdog0/$f; '
    'if [ -r "$p" ]; then printf "watchdog_%s=" "$f"; cat "$p" || :; fi; done'
)

# Host-visible identities.  Classification order matters: the R108 stage-1
# gadget reuses the generic 1D6B:0104 composite PID.
USB_CLASS_NAMES = ('android_usb', 'r108_stage1', 'fastboot', 'other')
USB_RULES = (
    ('fastboot', re.compile(r'^USB\\VID_18D1&PID_D00D\\', re.IGNORECASE)),
    ('r108_stage1', re.compile(
        r'^USB\\VID_1D6B&PID_010[4567]\\.*(?:R108|STAGE1)', re.IGNORECASE)),
    ('android_usb', re.compile(r'^USB\\VID_1D6B&PID_010[4567]\\', re.IGNORECASE)),
)
USB_IDS = re.compile(
    r'^USB\\VID_(?:1D6B&PID_010[4567]|18D1&PID_D00D)\\', re.IGNORECASE)
# Any USB instance ID token, whatever label or language the tool wraps it in.
USB_TOKEN = re.compile(
    r'USB\\VID_[0-9A-F]{4}&PID_[0-9A-F]{4}\\[^\s"<>]+', re.IGNORECASE)
CONSOLE_VID = 0x1D6B
CONSOLE_PIDS = (0x0104, 0x0105, 0x0106, 0x0107)
CONSOLE_STAGE1_PID = 0x0104

# R108 stage-1 handoff (scripts/tb371fc-r108-source-handoff.sh).  The device
# prints the ready line and then waits up to 70 s for one line on /dev/ttyGS0;
# only TB371FC-LINUX618 is accepted, LF terminated.
HANDSHAKE_TRIGGER = b'TB371FC-LINUX618\n'
HANDSHAKE_READY = '6.18 handoff ready: waiting for one host trigger'
HANDSHAKE_CPU_MARKERS = ('online CPUs: 0', 'online CPUs:0')

TARGET_ADB_SERIAL = 'TB371FC-LINUX618-DIAG'
# Get-CimInstance is the PnP path that worked on this Windows build when
# pnputil output could not be parsed.  The sentinel proves the query ran, and
# the catch arm prints the real error instead of a bare "sample invalid".
PNP_SENTINEL = '__PSE_END__'
PNP_ERROR_SENTINEL = '__PSE_ERROR__'
PNP_SCRIPTS = (
    ('get-pnpdevice',
     '$ErrorActionPreference = "Stop"; '
     'try { Get-PnpDevice -PresentOnly | ForEach-Object { $_.InstanceId }; '
     '"__PSE_END__" } catch { "__PSE_ERROR__ " + $_.Exception.Message }'),
    ('cim',
     '$ErrorActionPreference = "Stop"; '
     'try { Get-CimInstance -ClassName Win32_PnPEntity '
     '-Filter "Present = TRUE" | ForEach-Object { $_.PNPDeviceID }; '
     '"__PSE_END__" } catch { "__PSE_ERROR__ " + $_.Exception.Message }'),
)
LAST_PNP_ERROR = ''

STREAM_COMMANDS = {
    'kernel-kmsg.txt': ['shell', 'cat /dev/kmsg'],
    'android-logcat.txt': [
        'logcat', '-b', 'main', '-b', 'system', '-b', 'crash', '-b', 'events',
        '-v', 'threadtime', '-T', '500',
    ],
}


def stream_commands(buffers=None):
    """ADB stream commands; `buffers` narrows the logcat buffers (test-081)."""
    names = list(buffers or ('main', 'system', 'crash', 'events'))
    command = ['logcat']
    for name in names:
        command += ['-b', name]
    command += ['-v', 'threadtime', '-T', '500']
    return {
        'kernel-kmsg.txt': ['shell', 'cat /dev/kmsg'],
        'android-logcat.txt': command,
    }


def utc_from_ns(ns):
    return datetime.fromtimestamp(ns / 1e9, timezone.utc).isoformat(
        timespec='milliseconds')


def host_tick_ms():
    """GetTickCount64: milliseconds since this Windows boot."""
    try:
        return int(ctypes.windll.kernel32.GetTickCount64())
    except (AttributeError, OSError):
        return None


def jsonl_append(path, record):
    line = json.dumps(record, ensure_ascii=False, sort_keys=False) + '\n'
    with path.open('a', encoding='utf-8', newline='\n') as stream:
        stream.write(line)
        stream.flush()
        os.fsync(stream.fileno())


def classify_usb(instance):
    """Map one PnP instance ID onto android_usb / r108_stage1 / fastboot."""
    if not USB_IDS.match(instance):
        return None
    for name, pattern in USB_RULES:
        if pattern.match(instance):
            return name
    return 'other'


def adb_devices(port, timeout=0.25):
    """Ask the existing ADB server for its device list.

    Returns a list (possibly empty) of ``{'serial', 'state'}`` entries when a
    server answered, and ``None`` when no server is listening on that port.
    Never starts a competing ADB server.
    """
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=timeout) as conn:
            conn.sendall(b'000chost:devices')
            with conn.makefile('rb') as reply:
                if reply.read(4) != b'OKAY':
                    return None
                size_field = reply.read(4)
                size = int(size_field, 16)
                listing = reply.read(size) or b''
    except (OSError, ValueError):
        return None
    devices = []
    for line in listing.decode('utf-8', errors='replace').splitlines():
        parts = line.split()
        if len(parts) >= 2:
            devices.append({'serial': parts[0], 'state': parts[1]})
    return devices


def probe_adb_ports(ports, timeout=0.25):
    """Query *every* candidate ADB server port once.

    Returns ``{port: devices|None}``: a list (possibly empty) when that server
    answered, ``None`` when nothing was listening.  All ports are always
    queried, because a server that answers with an empty list must not hide a
    device that another server on another port knows about.
    """
    return {port: adb_devices(port, timeout) for port in ports}


def online_devices(results):
    """Every online device across all probed ports, as ``(port, device)``."""
    found = []
    for port, devices in (results or {}).items():
        for item in devices or []:
            if item.get('state') == 'device':
                found.append((port, item))
    return found


def select_adb_target(results, wanted):
    """Choose the target device across all probed ports.

    With an explicit ``--adb-serial`` the match must be exact, and it may live
    on any port.  Without one there must be exactly one online device in total;
    two or more is ambiguous and nothing may be attached.  A device that is
    listed is still only a *transport* sighting: whether ``adb shell`` works is
    decided by the snapshot, not here.
    """
    online = online_devices(results)
    if wanted:
        for port, item in online:
            if item['serial'] == wanted:
                return port, item
        return None
    if len(online) == 1:
        return online[0]
    return None


def pnp_inventory(timeout=15):
    """Tablet PnP instance IDs through PowerShell, or None when every query failed.

    Two query variants are tried in order (Get-PnpDevice then Get-CimInstance).
    Each one prints a sentinel on success and the real exception message on
    failure, so an invalid sample can say *why* it was invalid instead of the
    bare "pnp sample invalid" that test-080 produced.  `LAST_PNP_ERROR` keeps
    the last error text for the event line.
    """
    global LAST_PNP_ERROR
    errors = []
    for name, script in PNP_SCRIPTS:
        try:
            result = subprocess.run(
                ['powershell', '-NoProfile', '-NonInteractive', '-Command',
                 script],
                capture_output=True, timeout=timeout,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            errors.append(f'{name}: {error}')
            continue
        text = result.stdout.decode('utf-8', errors='replace')
        stderr = result.stderr.decode('utf-8', errors='replace').strip()
        if PNP_ERROR_SENTINEL in text:
            detail = text.split(PNP_ERROR_SENTINEL, 1)[-1].strip()
            errors.append(f'{name}: {detail[:160]}')
            continue
        if result.returncode != 0 or PNP_SENTINEL not in text:
            errors.append(f'{name}: exit {result.returncode} '
                          f'{stderr[:120]}'.strip())
            continue
        ids = []
        for line in text.splitlines():
            line = line.strip()
            if USB_IDS.match(line):
                ids.append(line)
        LAST_PNP_ERROR = ''
        return sorted(set(ids))
    LAST_PNP_ERROR = '; '.join(errors)[:300]
    return None


def pnputil_inventory():
    """Connected tablet PnP instance IDs, or None when the sample is invalid.

    ``None`` means "this sample tells us nothing": the process failed, timed
    out, returned non-zero, or produced no output at all.  It must never be
    turned into an empty device list.

    The parser does not depend on the ``Instance ID`` label: test-080 saw every
    sample rejected because the label is localised on that Windows install.
    Any ``USB\\VID_xxxx&PID_xxxx\\instance`` token anywhere in the output counts.
    """
    try:
        result = subprocess.run(
            ['pnputil', '/enum-devices', '/connected'],
            capture_output=True, timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    text = result.stdout.decode('utf-8', errors='replace')
    if not text.strip():
        return None
    # Every enumerated device carries an instance ID containing a backslash.
    # Localised labels change the prefix, not the instance ID.
    if not any('\\' in line for line in text.splitlines()):
        return None
    ids = {token for token in USB_TOKEN.findall(text) if USB_IDS.match(token)}
    return sorted(ids)


def pyserial_module():
    try:
        import serial
    except ImportError:
        return None
    return serial


def pyserial_available():
    return pyserial_module() is not None


def enumerate_com_ports():
    """Every tablet CDC port as ``{'device', 'vid', 'pid'}``, or None.

    None means the enumeration itself failed, which is different from "no port
    is present"; see `serial_ports`.
    """
    serial = pyserial_module()
    if serial is not None:
        try:
            from serial.tools import list_ports
            entries = []
            for port in list_ports.comports():
                if port.vid == CONSOLE_VID and port.pid in CONSOLE_PIDS:
                    entries.append({'device': port.device, 'vid': port.vid,
                                    'pid': port.pid})
            return sorted(entries, key=lambda item: item['device'])
        except Exception:  # pyserial raises vendor-specific errors
            pass  # fall through to the registry view
    try:
        import winreg
    except ImportError:
        return None
    found = []
    for vidpid, pid in (('VID_1D6B&PID_0104', 0x0104),
                        ('VID_1D6B&PID_0106', 0x0106)):
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                rf'SYSTEM\CurrentControlSet\Enum\USB\{vidpid}')
        except FileNotFoundError:
            continue  # that USB identity is simply not present
        except OSError:
            return None  # registry not readable: enumeration failed
        try:
            for index in range(64):
                try:
                    serial_name = winreg.EnumKey(key, index)
                except OSError:
                    break
                try:
                    with winreg.OpenKey(
                            key, serial_name + r'\Device Parameters') as params:
                        name = winreg.QueryValueEx(params, 'PortName')[0]
                except OSError:
                    continue
                found.append({'device': name, 'vid': CONSOLE_VID, 'pid': pid})
        finally:
            try:
                winreg.CloseKey(key)
            except OSError:
                pass
    return sorted(found, key=lambda item: item['device'])


def serial_ports():
    """Tablet COM ports: a valid list, a valid empty list, or None.

    Three states, because they mean different things to the CDC follower:

    * ``['COM7']`` - enumeration worked, the tablet console port is there;
    * ``[]``       - enumeration worked, no tablet console port is present;
    * ``None``     - enumeration failed, so this sample says nothing at all.

    ``None`` must never be treated as an empty list: that would detach a
    perfectly healthy COM port and log a fake console_detached.
    """
    entries = enumerate_com_ports()
    if entries is None:
        return None
    return sorted({entry['device'] for entry in entries})


def stage1_ports():
    """Stage-1 console ports (1D6B:0104); same three states as `serial_ports`."""
    entries = enumerate_com_ports()
    if entries is None:
        return None
    return sorted({entry['device'] for entry in entries
                   if entry['pid'] == CONSOLE_STAGE1_PID})


def open_console(name):
    """Open a CDC-ACM COM port through pyserial, with read and write timeouts.

    pyserial is required: a raw handle has no read timeout and would block a
    capture thread forever on a silent port.  The handle is opened read/write
    because ``--handshake`` writes one trigger line; without that option nothing
    is ever written.  ``--simulate`` and ``--self-test`` never reach this
    function.
    """
    serial = pyserial_module()
    if serial is None:
        raise RuntimeError('pyserial is required for CDC capture')
    try:
        return serial.Serial(name, 115200, timeout=0.2, write_timeout=1.0)
    except Exception as error:  # SerialException, permission errors
        raise OSError(str(error)) from error


def parse_snapshot(text):
    parsed = {}
    lines = [line for line in text.replace('\r', '').splitlines() if line]
    if lines and '=' not in lines[0]:
        fields = lines[0].split()
        if len(fields) >= 2:
            try:
                parsed['uptime'] = float(fields[0])
                parsed['idle'] = float(fields[1])
            except ValueError:
                pass
    for line in lines:
        name, sep, value = line.partition('=')
        if not sep:
            continue
        name = name.strip()
        if name in ('watchdog_state', 'boot_id', 'rtc', 'loglevel') or \
                name.startswith('watchdog_') or name.startswith('sys.') or \
                name.startswith('init.') or name.startswith('Service '):
            parsed[name] = value.strip()
    for line in lines:
        if not line.startswith('Service '):
            continue
        name, sep, value = line.partition(': ')
        if sep:
            parsed[name.strip()] = value.strip()
    return parsed


class Deadline:
    """Capture budget: a planned length that losses may extend, never shorten."""

    def __init__(self, start_ns, seconds, post_loss_seconds, extend_seconds=0.0):
        self.start_ns = start_ns
        self.plan_ns = start_ns + int(round(seconds * 1e9))
        self.end_ns = self.plan_ns
        self.post_loss_seconds = post_loss_seconds
        self.extend_seconds = extend_seconds
        self.extensions = []

    def reached(self, now_ns):
        return now_ns >= self.end_ns

    def remaining_s(self, now_ns):
        return max(0.0, (self.end_ns - now_ns) / 1e9)

    @property
    def extended(self):
        return self.end_ns > self.plan_ns

    def extend_for_loss(self, now_ns, kind):
        """Keep collecting for --post-loss-seconds after a loss.

        Returns True only when the hard stop actually moved later.  An early
        loss therefore never cuts a long planned capture short.
        """
        if self.post_loss_seconds <= 0:
            return False
        limit = now_ns + int(round(self.post_loss_seconds * 1e9))
        if limit <= self.end_ns:
            return False
        self.extensions.append({
            'kind': kind,
            'at_ns': now_ns,
            'previous_end_ns': self.end_ns,
            'new_end_ns': limit,
        })
        self.end_ns = limit
        return True

    def extend_by(self, now_ns, seconds, kind='device_still_running'):
        """Move the stop later by `seconds` while the device is still running."""
        if seconds <= 0:
            return False
        limit = now_ns + int(round(seconds * 1e9))
        if limit <= self.end_ns:
            return False
        self.extensions.append({
            'kind': kind,
            'at_ns': now_ns,
            'previous_end_ns': self.end_ns,
            'new_end_ns': limit,
        })
        self.end_ns = limit
        return True

    def reason(self):
        kinds = {item['kind'] for item in self.extensions}
        if kinds & {'usb_disconnect', 'adb_loss', 'adb_channel_unusable'}:
            return 'post_loss_elapsed'
        if kinds:
            return 'extended_duration_elapsed'
        return 'duration_elapsed'


class Handshake:
    """Send the R108 stage-1 trigger from inside the console reader.

    The trigger is written by the process that is already reading the CDC port,
    so the console is never opened twice and the capture has no gap.  Both
    markers must be in the stream before anything is written, and the trigger is
    written at most once.  With ``--handshake`` off this class does nothing.
    """

    def __init__(self, collector, timeout_s):
        self.collector = collector
        self.timeout_s = timeout_s
        self.enabled = bool(getattr(collector.args, 'handshake', False))
        override = getattr(collector.args, 'handshake_cpu_marker', None)
        self.cpu_markers = ((override,) if override else HANDSHAKE_CPU_MARKERS)
        self.armed_ns = None
        self.port = None
        self.buffer = bytearray()
        self.sent = False
        self.timed_out = False
        self.failed = False
        self.cpu_marker = None
        self.cpu_ns = None
        self.ready_seen = False
        self.ready_ns = None

    @property
    def pending(self):
        return self.enabled and not self.sent and not self.timed_out

    def arm(self, now_ns, port=None):
        """Start the handshake window; only the first call has an effect."""
        if not self.enabled or self.armed_ns is not None or self.sent:
            return False
        self.armed_ns = now_ns
        self.port = port
        self.collector.event(
            'handshake_armed', port=port, timeout_s=self.timeout_s,
            trigger=HANDSHAKE_TRIGGER.decode().rstrip('\n'),
            deadline_utc=utc_from_ns(self.collector.wall_from_mono(
                now_ns + int(round(self.timeout_s * 1e9)))))
        return True

    def tick(self, now_ns):
        """Report a timeout once the window has passed without a write."""
        if not self.pending or self.armed_ns is None:
            return
        if now_ns - self.armed_ns < int(round(self.timeout_s * 1e9)):
            return
        self.timed_out = True
        missing = []
        if self.cpu_marker is None:
            missing.append('cpu')
        if not self.ready_seen:
            missing.append('ready')
        self.collector.event(
            'handshake_timeout', port=self.port,
            waited_s=round((now_ns - self.armed_ns) / 1e9, 3),
            timeout_s=self.timeout_s, missing=missing,
            cpu_marker=self.cpu_marker, ready_seen=self.ready_seen,
            note='trigger not sent; capture continues')

    def consider(self, data, now_ns):
        """Feed console bytes; return the trigger payload exactly once."""
        if not self.enabled:
            return None
        self.tick(now_ns)
        if not self.pending:
            return None
        if data:
            self.buffer.extend(data)
            if len(self.buffer) > 65536:
                del self.buffer[:-65536]
        text = self.buffer.decode('utf-8', errors='replace')
        if self.cpu_marker is None:
            for marker in self.cpu_markers:
                if marker in text:
                    self.cpu_marker = marker
                    self.cpu_ns = now_ns
                    self.collector.event('handshake_marker_seen',
                                         marker='cpu', text=marker)
                    break
        if not self.ready_seen and HANDSHAKE_READY in text:
            self.ready_seen = True
            self.ready_ns = now_ns
            self.collector.event('handshake_marker_seen', marker='ready',
                                 text=HANDSHAKE_READY)
        if self.armed_ns is not None and self.ready_seen:
            # 实测：'online CPUs: 0' 会在 stage1 早期就出现一次，单凭它会让触发串
            # 提前约 5 秒发出。改为：ready 之后再等 handshake_delay 秒（默认 6）。
            delay = float(getattr(self.collector.args, 'handshake_delay', 6.0) or 0.0)
            if (now_ns - self.ready_ns) / 1e9 >= delay:
                return HANDSHAKE_TRIGGER
        return None

    def mark_sent(self, now_ns, port=None):
        self.sent = True
        self.collector.event(
            'handshake_sent', port=port or self.port,
            trigger=HANDSHAKE_TRIGGER.decode().rstrip('\n'),
            bytes=len(HANDSHAKE_TRIGGER),
            after_arm_s=(round((now_ns - self.armed_ns) / 1e9, 3)
                         if self.armed_ns is not None else None),
            cpu_marker_before_ready=bool(
                self.cpu_ns is not None and self.ready_ns is not None
                and self.cpu_ns <= self.ready_ns))

    def mark_failed(self, error):
        # One attempt only: a failed write must not turn into a retry loop.
        self.sent = True
        self.failed = True
        self.collector.event('handshake_write_failed', port=self.port,
                             error=str(error)[:200])

    def finalize(self, now_ns):
        if not self.enabled or self.sent or self.timed_out:
            return
        if self.armed_ns is None:
            self.timed_out = True
            self.collector.event(
                'handshake_never_armed',
                note='no stage-1 CDC port (1D6B:0104) was opened; '
                     'trigger not sent')
            return
        self.tick(now_ns)
        if not self.timed_out:
            self.timed_out = True
            self.collector.event(
                'handshake_incomplete', port=self.port,
                waited_s=round((now_ns - self.armed_ns) / 1e9, 3),
                cpu_marker=self.cpu_marker, ready_seen=self.ready_seen,
                note='capture ended before the handshake completed')


class CdcState:
    """Which COM port we believe we are reading; shared by live and replay.

    The attach/detach decisions live here so the offline regression tests drive
    exactly the same code the live follower uses.
    """

    def __init__(self, collector, preferred=None):
        self.collector = collector
        self.preferred = preferred
        self.port = None
        self.opened_mono = None
        self.attachments = 0

    def update(self, ports, now=None, preferred=None):
        now = self.collector.now_ns() if now is None else now
        if ports is None:
            # Enumeration failed.  That is not evidence that the port went
            # away, so keep the current attachment and say so.
            self.collector.event_once(
                f'console_enum_failed:{self.port}', 'console_enum_failed',
                port=self.port,
                note='COM enumeration failed; console state kept unchanged')
            return None, None
        ports = list(dict.fromkeys(str(port) for port in ports))
        self.collector.com_ports = list(ports)
        detached = None
        if self.port is not None and self.port not in ports:
            detached = self.port
            self.collector.event(
                'console_detached', port=self.port, reason='port_vanished',
                attached_for_s=(round((now - self.opened_mono) / 1e9, 3)
                                if self.opened_mono is not None else None))
            self.port = None
            self.opened_mono = None
        attached = None
        if self.port is None and ports:
            chosen = None
            for candidate in (self.preferred, preferred):
                if candidate and candidate in ports:
                    chosen = candidate
                    break
            if chosen is None:
                chosen = ports[0]
            reason = ('pinned' if chosen == self.preferred else
                      'handshake_stage1' if chosen == preferred else 'discovered')
            attached = chosen
            self.port = chosen
            self.opened_mono = now
            self.attachments += 1
            self.collector.console_port = chosen
            self.collector.event(
                'console_attached', port=chosen, reason=reason,
                candidates=ports, attachments=self.attachments,
                rebound_from=detached)
        return attached, detached


class Stream:
    """One read-only ADB stream written to disk by this process."""

    def __init__(self, name, command, path, fsync_seconds, log):
        self.name = name
        self.command = command
        self.path = path
        self.fsync_seconds = fsync_seconds
        self.log = log
        self.proc = None
        self.thread = None
        self.handle = None
        self.bytes = 0
        self.chunks = 0
        self.last_write_ns = None
        self.started_ns = None
        self.restarts = 0
        self.closed_ns = None

    def start(self, argv, env):
        self.handle = self.path.open('ab')
        self.proc = subprocess.Popen(
            argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        self.started_ns = time.monotonic_ns()
        self.thread = threading.Thread(target=self._pump, name=self.name, daemon=True)
        self.thread.start()
        self.log.event('stream_started', file=self.name, pid=self.proc.pid)

    def _pump(self):
        fd = self.proc.stdout
        last_fsync = 0.0
        try:
            while True:
                chunk = fd.read(65536)
                if not chunk:
                    break
                try:
                    self.handle.write(chunk)
                    self.handle.flush()
                except (OSError, ValueError):
                    break
                self.bytes += len(chunk)
                self.chunks += 1
                self.last_write_ns = time.monotonic_ns()
                now = time.monotonic()
                if now - last_fsync >= self.fsync_seconds:
                    try:
                        os.fsync(self.handle.fileno())
                    except (OSError, ValueError):
                        pass
                    last_fsync = now
        finally:
            try:
                self.handle.flush()
                os.fsync(self.handle.fileno())
                self.handle.close()
            except (OSError, ValueError):
                pass

    def stop(self, why):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        if self.thread is not None:
            self.thread.join(timeout=3)
        self.closed_ns = time.monotonic_ns()
        self.log.event('stream_stopped', file=self.name, reason=why,
                       bytes=self.bytes, chunks=self.chunks,
                       restarts=self.restarts,
                       last_write_utc=(
                           self.log.stamp(self.last_write_ns).get('utc')
                           if self.last_write_ns else None))


class Collector:
    """Shared state machine, used by both the live run and the replay."""

    def __init__(self, out, args, now_ns, simulated=False):
        self.out = out
        self.args = args
        self.now_ns = now_ns
        self.simulated = simulated
        self.lock = threading.Lock()
        # host CLOCK_MONOTONIC has no epoch: anchor it to the wall clock once.
        self.mono_anchor_ns = now_ns()
        self.wall_anchor_ns = time.time_ns()
        self.start_ns = self.mono_anchor_ns
        self.deadline = Deadline(self.start_ns, args.seconds,
                                 args.post_loss_seconds,
                                 getattr(args, 'extend_seconds', 0.0))
        self.stop = threading.Event()
        self.once_events = set()
        self.crashes = []

        # USB
        self.usb_key = None
        self.usb_present = False
        self.usb_classes = {name: [] for name in USB_CLASS_NAMES}
        self.usb_last_present_mono = None
        self.usb_absent_mono = None
        self.usb_reappeared_mono = None
        self.usb_samples = 0
        self.usb_valid_samples = 0
        self.usb_sample_failures = 0
        self.usb_changes = 0
        self.usb_backend = None
        self.usb_stale = False
        self.usb_stale_since_mono = None

        # ADB
        self.adb_seen = False
        self.adb_ever_seen = False
        self.adb_online = False
        self.adb_visible_logged = False
        self.adb_first_seen_mono = None
        self.adb_last_seen_mono = None
        self.adb_lost_mono = None
        self.adb_lost_cause = None
        self.adb_lost_count = 0
        self.adb_gap = None
        # Transport visibility and shell success are counted separately: a
        # listed device says nothing about whether adb shell answers.
        self.adb_probes = 0
        self.adb_transport_visible_polls = 0
        self.adb_transport_absent_polls = 0
        self.adb_ok_snapshots = 0
        self.adb_snapshot_failures = 0
        self.adb_consecutive_failures = 0
        self.adb_stalls = 0
        self.adb_ports_probed = []
        self.adb_locked_port = None
        self.adb_unusable_logged = False

        # CDC console
        self.console_bytes = 0
        self.console_chunks = 0
        self.console_last_ns = None
        self.console_port = None
        self.console_reopens = 0
        # Updated by the CDC follower only: the USB sampler must not wait on
        # COM enumeration to take a sample.
        self.com_ports = []

        # kernel log stream
        self.kmsg_last_ns = None
        self.kmsg_lines = 0
        self.kmsg_bytes = 0
        self.last_snapshot_mono = None
        # Filled in by LiveRun.close(): bytes actually delivered per ADB stream.
        self.stream_stats = {}

        self.snapshots = []
        self.boot_marks = []
        self.finish_ns = None
        self.finish_reason = None
        self.handshake = Handshake(
            self, getattr(args, 'handshake_timeout', 60.0))

    # -- clock ----------------------------------------------------------
    def wall_from_mono(self, mono_ns):
        """Map a CLOCK_MONOTONIC reading onto the host wall clock."""
        return self.wall_anchor_ns + (mono_ns - self.mono_anchor_ns)

    def stamp(self, mono_ns=None):
        mono = self.now_ns() if mono_ns is None else mono_ns
        return {"utc": utc_from_ns(self.wall_from_mono(mono)),
                "host_monotonic_ns": mono}

    # -- liveness / progress ---------------------------------------------
    def device_alive(self, now_ns, quiet_s=10.0):
        """Is the tablet still doing something?  Used to auto-extend a run."""
        if self.usb_present or self.adb_online:
            return True
        limit = int(round(quiet_s * 1e9))
        for point in (self.console_last_ns, self.kmsg_last_ns,
                      self.last_snapshot_mono, self.adb_last_seen_mono,
                      self.usb_last_present_mono):
            if point is not None and now_ns - point <= limit:
                return True
        return False

    def channel_counters(self):
        """Per-channel proof that data actually arrived, not just a live thread."""
        adb_streams = dict(self.stream_stats)
        logcat_bytes = sum(item.get('bytes', 0) for item in adb_streams.values()
                           if item.get('name') == 'android-logcat.txt')
        elapsed = max(1e-9, (self.now_ns() - self.start_ns) / 1e9)
        return {
            'elapsed_s': round(elapsed, 1),
            'usb': {
                'samples': self.usb_samples,
                'valid_samples': self.usb_valid_samples,
                'failed_samples': self.usb_sample_failures,
                'changes': self.usb_changes,
                'backend': self.usb_backend,
                'stale': self.usb_stale,
                'present': self.usb_present,
                'last_present_utc': (
                    utc_from_ns(self.wall_from_mono(self.usb_last_present_mono))
                    if self.usb_last_present_mono is not None else None),
            },
            'adb': {
                'snapshot_ok': self.adb_ok_snapshots,
                'snapshot_fail': self.adb_snapshot_failures,
                'consecutive_failures': self.adb_consecutive_failures,
                'kmsg_bytes': self.kmsg_bytes,
                'kmsg_lines': self.kmsg_lines,
                'logcat_bytes': logcat_bytes,
                'kmsg_bytes_per_s': round(self.kmsg_bytes / elapsed, 1),
                'logcat_bytes_per_s': round(logcat_bytes / elapsed, 1),
                'streams': adb_streams,
                'last_snapshot_utc': (
                    utc_from_ns(self.wall_from_mono(self.last_snapshot_mono))
                    if self.last_snapshot_mono is not None else None),
            },
            'cdc': {
                'bytes': self.console_bytes,
                'chunks': self.console_chunks,
                'bytes_per_s': round(self.console_bytes / elapsed, 1),
                'port': self.console_port,
                'reopens': self.console_reopens,
                'last_utc': (
                    utc_from_ns(self.wall_from_mono(self.console_last_ns))
                    if self.console_last_ns is not None else None),
            },
        }

    def progress(self):
        """Heartbeat so a silent run is distinguishable from a dead one."""
        self.event('progress', **self.channel_counters())

    # -- records ---------------------------------------------------------
    def event(self, name, **fields):
        record = {**self.stamp(), 'event': name}
        record.update(fields)
        if self.simulated:
            record['simulated'] = True
        try:
            jsonl_append(self.out / 'events.jsonl', record)
        except OSError as error:
            # Losing one event line must not take a collector thread down.
            print(f'warning: cannot append event {name}: {error}',
                  file=sys.stderr, flush=True)

    def event_once(self, key, name, **fields):
        if key in self.once_events:
            return
        self.once_events.add(key)
        self.event(name, **fields)

    # -- USB -------------------------------------------------------------
    def note_usb(self, ids, ports, backend=None):
        """Apply one *valid* host USB inventory sample."""
        now = self.now_ns()
        ids = sorted(dict.fromkeys(str(item) for item in ids))
        classes = {name: [] for name in USB_CLASS_NAMES}
        for instance in ids:
            classes[classify_usb(instance) or 'other'].append(instance)
        self.usb_samples += 1
        self.usb_valid_samples += 1
        if backend:
            self.usb_backend = backend
        if self.usb_stale:
            self.event('usb_sample_recovered',
                       failed_samples=self.usb_sample_failures,
                       backend=backend,
                       stale_for_s=round(
                           (now - self.usb_stale_since_mono) / 1e9, 3)
                       if self.usb_stale_since_mono is not None else None)
            self.usb_stale = False
            self.usb_stale_since_mono = None
        jsonl_append(self.out / 'usb-timeline.jsonl', {
            **self.stamp(now),
            'matching_interfaces': ids,
            'classes': {name: value for name, value in classes.items() if value},
            'com_ports': list(ports),
            'backend': backend or self.usb_backend,
            'sample_failed': False,
            **({'simulated': True} if self.simulated else {}),
        })
        if ids:
            self.usb_last_present_mono = now
        key = tuple(ids)
        if key == self.usb_key:
            return
        present_classes = {name: value for name, value in classes.items() if value}
        previous_classes = self.usb_classes
        was_present = self.usb_present
        self.usb_key = key
        self.usb_present = bool(ids)
        self.usb_classes = classes
        self.usb_changes += 1
        self.event('usb_changed', matching_interfaces=ids,
                   com_ports=list(ports), present_classes=present_classes)
        for name in USB_CLASS_NAMES:
            if previous_classes[name] != classes[name]:
                self.event('usb_class_changed', usb_class=name,
                           present=bool(classes[name]),
                           matching_interfaces=classes[name],
                           previous=previous_classes[name])
        if self.usb_present:
            if not was_present:
                self.event('usb_present', present_classes=present_classes)
                if self.usb_absent_mono is not None:
                    self.usb_reappeared_mono = now
                    self.event('usb_reappeared',
                               present_classes=present_classes,
                               absent_for_s=round(
                                   (now - self.usb_absent_mono) / 1e9, 3))
        elif was_present:
            self.event('usb_absent', reason='valid_sample_without_matching_interface',
                       previous_classes={name: value
                                         for name, value in previous_classes.items()
                                         if value})
            if self.usb_absent_mono is None:
                self.usb_absent_mono = now
            self.arm_post_loss(now, 'usb_disconnect')

    def note_usb_failure(self, error):
        """A pnputil call failed: keep the previous state, say so, change nothing."""
        now = self.now_ns()
        self.usb_sample_failures += 1
        message = str(error)[:200]
        if not self.usb_stale:
            self.usb_stale = True
            self.usb_stale_since_mono = now
            self.event('usb_sample_failed', error=message,
                       note='sample invalid; USB state deliberately unchanged')
        elif self.usb_sample_failures % 50 == 0:
            self.event('usb_sample_failed', error=message,
                       failed_samples=self.usb_sample_failures)
        jsonl_append(self.out / 'usb-timeline.jsonl', {
            **self.stamp(now),
            'matching_interfaces': None,
            'sample_failed': True,
            'error': message,
            **({'simulated': True} if self.simulated else {}),
        })

    # -- ADB -------------------------------------------------------------
    def note_adb_probe(self, results, target):
        """Record one multi-port probe and the target chosen across all ports."""
        ports = sorted(results)
        self.adb_probes += 1
        self.adb_ports_probed = ports
        online = online_devices(results)
        serials = [item['serial'] for _, item in online]
        if online:
            self.adb_transport_visible_polls += 1
        else:
            self.adb_transport_absent_polls += 1
        if target is not None:
            port, item = target
            self.adb_unusable_logged = False
            self.note_adb([item], port, ports_probed=ports,
                          serials_seen=serials)
            return
        answered = [port for port in ports if results[port] is not None]
        if online and self.args.adb_serial:
            # Another device is listed but ours is not on any port: the target
            # really is gone.
            self.event_once(
                'adb_serial_not_found', 'adb_serial_not_found',
                wanted=self.args.adb_serial, serials=serials,
                ports_probed=ports,
                note='the requested serial is not on any probed port')
            self.note_adb([], answered[0] if answered else None,
                          ports_probed=ports, serials_seen=serials)
            return
        if online:
            # More than one device and no --adb-serial: the transport is there,
            # but we must not guess which device is the tablet.  This is a
            # channel we cannot use, not a device that went away.
            if not self.adb_unusable_logged:
                self.adb_unusable_logged = True
                self.event('adb_device_ambiguous', ports_probed=ports,
                           serials=serials, wanted=self.args.adb_serial,
                           note='more than one online device without '
                                '--adb-serial; nothing is attached')
                self.event('adb_channel_unusable', cause='target_ambiguous',
                           ports_probed=ports, serials=serials)
                self.arm_post_loss(self.now_ns(), 'adb_channel_unusable')
            return
        if answered:
            self.note_adb([], answered[0], ports_probed=ports,
                          serials_seen=serials)
        else:
            self.note_adb(None, None, ports_probed=ports, serials_seen=serials)

    def note_adb(self, devices, port=None, ports_probed=None, serials_seen=None):
        """Record ADB transport visibility.

        `devices` is a list of ``{'serial', 'state'}`` (possibly empty) when an
        ADB server answered, or None when no server is listening.  Absence
        before the first sighting is *not* a loss: the tablet may simply not
        have reached Android yet.

        A visible transport only proves that the device is listed.  It must not
        touch the snapshot failure counter: that counter is reset by a snapshot
        that actually completed (see `note_snapshot`).
        """
        now = self.now_ns()
        if devices is None:
            self.event_once(f'adb_server_unreachable:{port}',
                            'adb_server_unreachable', adb_port=port,
                            ports_probed=ports_probed,
                            note='no local ADB server on this port')
        online = [item for item in (devices or [])
                  if item.get('state') == 'device']
        if online:
            self.adb_online = True
            self.adb_seen = True
            self.adb_ever_seen = True
            self.adb_last_seen_mono = now
            if self.adb_first_seen_mono is None:
                self.adb_first_seen_mono = now
            serials = [item['serial'] for item in online]
            if port is not None and port != self.adb_locked_port:
                self.adb_locked_port = port
                self.event('adb_port_locked', adb_port=port, serials=serials,
                           ports_probed=ports_probed,
                           note='serial locked; this port is used from now on')
            if self.adb_lost_cause in ('device_absent', 'server_unreachable'):
                self.event('adb_recovered', cause='device_visible',
                           adb_port=port, serials=serials,
                           ports_probed=ports_probed)
                self.adb_lost_cause = None
            elif not self.adb_visible_logged:
                self.adb_visible_logged = True
                self.event('adb_devices_visible', adb_port=port,
                           serials=serials, ports_probed=ports_probed,
                           serials_seen=serials_seen)
            return
        # No online device.  Before the first sighting this is expected.
        if not self.adb_ever_seen:
            self.adb_online = False
            self.event_once('adb_not_yet_visible', 'adb_not_yet_visible',
                            adb_port=port, devices=devices,
                            ports_probed=ports_probed,
                            note='no device before the first sighting is not a loss')
            return
        self.adb_online = False
        if self.adb_lost_cause is None:
            self.event('adb_devices_gone', adb_port=port, devices=devices,
                       ports_probed=ports_probed, serials_seen=serials_seen)
            self.mark_adb_lost('device_absent' if devices is not None
                               else 'server_unreachable')

    def mark_adb_lost(self, cause):
        now = self.now_ns()
        self.adb_seen = False
        self.adb_lost_count += 1
        if self.adb_lost_cause is None:
            self.adb_lost_cause = cause
            self.adb_lost_mono = now
        last_seen = self.adb_last_seen_mono
        self.event('adb_lost', cause=cause, lost_count=self.adb_lost_count,
                   last_seen_utc=(utc_from_ns(self.wall_from_mono(last_seen))
                                  if last_seen is not None else None),
                   detect_latency_s=(round((now - last_seen) / 1e9, 3)
                                     if last_seen is not None else None),
                   note='CDC and USB collectors keep running')
        self.arm_post_loss(now, 'adb_loss')

    def note_snapshot(self, record):
        with self.lock:
            self.snapshots.append(record)
        self.last_snapshot_mono = record['host_monotonic_ns']
        ok = record.get('exit_code') == 0
        if ok:
            # Only a snapshot that actually completed clears the failure
            # counter; a listed transport does not.
            self.adb_ok_snapshots += 1
            self.adb_consecutive_failures = 0
            self.adb_gap = None
            parsed = record.get('parsed') or {}
            self._remember_boot(parsed.get('boot_id'), record['host_monotonic_ns'])
            if self.adb_lost_cause == 'snapshot_stall':
                self.event('adb_recovered', cause='snapshot_ok',
                           after_failures=self.adb_snapshot_failures)
                self.adb_lost_cause = None
        else:
            self.adb_snapshot_failures += 1
            self.adb_consecutive_failures += 1
            if self.adb_gap is None:
                self.adb_gap = self.now_ns()
                self.event('snapshot_failing', exit_code=record.get('exit_code'),
                           adb_port=record.get('adb_port'),
                           consecutive=self.adb_consecutive_failures)
            if self.adb_seen and self.adb_lost_cause is None and \
                    self.adb_consecutive_failures >= self.args.adb_stall_snapshots:
                self.adb_stalls += 1
                self.event('adb_snapshot_stalled',
                           consecutive=self.adb_consecutive_failures,
                           exit_code=record.get('exit_code'),
                           adb_port=record.get('adb_port'),
                           note='transport listed but adb shell does not answer')
                self.mark_adb_lost('snapshot_stall')
        jsonl_append(self.out / 'snapshots.jsonl', record)

    def _remember_boot(self, boot_id, mono_ns):
        if not boot_id:
            return
        for mark in self.boot_marks:
            if mark['boot_id'] == boot_id:
                return
        self.boot_marks.append({'boot_id': boot_id, 'first_mono_ns': mono_ns})

    # -- CDC / kernel log ------------------------------------------------
    def note_console(self, data, now=None, port=None):
        now = self.now_ns() if now is None else now
        path = self.out / 'console-cdc.txt'
        with path.open('ab') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        self.console_bytes += len(data)
        self.console_chunks += 1
        self.console_last_ns = now
        jsonl_append(self.out / 'console-chunks.jsonl', {
            **self.stamp(now),
            'port': port or self.console_port,
            'bytes': len(data),
            **({'simulated': True} if self.simulated else {}),
        })

    def note_kmsg(self, data, now=None):
        now = self.now_ns() if now is None else now
        with (self.out / 'kernel-kmsg.txt').open('ab') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        self.kmsg_last_ns = now
        self.kmsg_lines += data.count(b'\n')
        self.kmsg_bytes += len(data)

    def note_handshake_write(self, payload):
        """Record the exact bytes written to the stage-1 console."""
        with (self.out / 'handshake-writes.txt').open('ab') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())

    # -- post-loss -------------------------------------------------------
    def arm_post_loss(self, now_ns, kind):
        extended = self.deadline.extend_for_loss(now_ns, kind)
        self.event('post_loss_window_armed', kind=kind,
                   post_loss_seconds=self.args.post_loss_seconds,
                   extended=extended,
                   new_stop_utc=utc_from_ns(
                       self.wall_from_mono(self.deadline.end_ns)))
        if extended:
            self.event('post_loss_window_extended', kind=kind,
                       previous_stop_utc=utc_from_ns(
                           self.wall_from_mono(self.deadline.extensions[-1]
                                               ['previous_end_ns'])),
                       new_stop_utc=utc_from_ns(
                           self.wall_from_mono(self.deadline.end_ns)))

    # -- timebase --------------------------------------------------------
    def _boot_groups(self):
        order = []
        groups = {}
        for record in self.snapshots:
            if record.get('exit_code') != 0:
                continue
            parsed = record.get('parsed') or {}
            if 'uptime' not in parsed:
                continue
            boot = parsed.get('boot_id') or 'unknown'
            if boot not in groups:
                groups[boot] = []
                order.append(boot)
            groups[boot].append(
                (record['host_monotonic_ns'] / 1e9,
                 self._as_float(parsed['uptime']),
                 self._as_float(parsed.get('rtc'))))
        return order, groups

    @staticmethod
    def _as_float(value):
        """The snapshot parser keeps some fields as text (`date +%s` output,
        for one).  The timebase maths needs numbers, so normalise here instead
        of assuming the parser already produced a float."""
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _fit(rows):
        n = len(rows)
        if n < 2:
            return {'samples': n, 'slope': None, 'intercept': None,
                    'residual_max_s': None}
        sx = sum(row[0] for row in rows)
        sy = sum(row[1] for row in rows)
        sxx = sum(row[0] * row[0] for row in rows)
        sxy = sum(row[0] * row[1] for row in rows)
        denominator = n * sxx - sx * sx
        if not denominator:
            return {'samples': n, 'slope': None, 'intercept': None,
                    'residual_max_s': None}
        slope = (n * sxy - sx * sy) / denominator
        intercept = (sy - slope * sx) / n
        residual = max(abs(row[1] - (intercept + slope * row[0]))
                       for row in rows)
        return {'samples': n, 'slope': slope, 'intercept': intercept,
                'residual_max_s': residual}

    def _boot_for(self, mono_ns, boots_by_id, marks=None):
        if mono_ns is None:
            return None, None
        marks = self.boot_marks if marks is None else marks
        if not marks:
            return None, None
        chosen = None
        for mark in marks:
            if mark['first_mono_ns'] <= mono_ns:
                chosen = mark
            else:
                break
        if chosen is None:
            chosen = marks[0]
        return chosen['boot_id'], boots_by_id.get(chosen['boot_id'])

    def _anchor(self, mono_ns, source, boots_by_id, marks=None, **extra):
        if mono_ns is None:
            return None
        entry = {
            'utc': utc_from_ns(self.wall_from_mono(mono_ns)),
            'host_monotonic_ns': mono_ns,
            'source': source,
        }
        boot_id, boot = self._boot_for(mono_ns, boots_by_id, marks)
        if boot_id:
            entry['boot_id'] = boot_id
        if boot and boot.get('slope'):
            entry['kernel_uptime_s'] = round(
                boot['intercept'] + boot['slope'] * (mono_ns / 1e9), 3)
            entry['extrapolation_s'] = round(
                max(0.0, mono_ns / 1e9 - boot['last_mono_s']), 3)
            entry['fit_residual_max_s'] = boot.get('residual_max_s')
        entry.update(extra)
        return entry

    def timebase(self):
        order, groups = self._boot_groups()
        boots = []
        for boot in order:
            rows = groups[boot]
            fitted = self._fit(rows)
            rtc_offsets = [row[2] - row[0] for row in rows if row[2] is not None]
            entry = {
                'boot_id': boot,
                'samples': fitted['samples'],
                'slope': fitted['slope'],
                'intercept': fitted['intercept'],
                'residual_max_s': fitted['residual_max_s'],
                'first_utc': utc_from_ns(self.wall_from_mono(rows[0][0] * 1e9)),
                'last_utc': utc_from_ns(self.wall_from_mono(rows[-1][0] * 1e9)),
                'first_mono_s': rows[0][0],
                'last_mono_s': rows[-1][0],
                'first_uptime': rows[0][1],
                'last_uptime': rows[-1][1],
                'rtc_minus_host_s_median':
                    sorted(rtc_offsets)[len(rtc_offsets) // 2] if rtc_offsets else None,
            }
            boots.append(entry)
        boots_by_id = {entry['boot_id']: entry for entry in boots}
        marks = sorted(
            ({'boot_id': entry['boot_id'],
              'first_mono_ns': entry['first_mono_s'] * 1e9}
             for entry in boots if entry.get('samples')),
            key=lambda item: item['first_mono_ns'])
        fitted = [entry for entry in boots if entry.get('slope')]
        active = max(fitted, key=lambda item: item['last_mono_s']) if fitted else None
        if active is None and boots:
            active = boots[0]

        def anchor(mono_ns, source, **extra):
            return self._anchor(mono_ns, source, boots_by_id, marks, **extra)

        timeline = {
            'capture_started': anchor(self.start_ns, 'collector_start'),
            'kernel_log_last_output': anchor(
                self.kmsg_last_ns, 'adb:/dev/kmsg'),
            'console_last_output': anchor(
                self.console_last_ns, 'host:cdc', port=self.console_port),
            'adb_last_seen': anchor(
                self.adb_last_seen_mono, 'host:adb_server'),
            'adb_lost': anchor(
                self.adb_lost_mono, 'host:adb_server',
                cause=self.adb_lost_cause,
                note='first ADB loss after the device had been seen'),
            'usb_last_present': anchor(
                self.usb_last_present_mono, 'host:pnputil'),
            'usb_disconnect_detected': anchor(
                self.usb_absent_mono, 'host:pnputil',
                sample_period_s=self.args.usb_interval,
                note='first valid USB sample with no matching interface'),
            'usb_reappeared': anchor(
                self.usb_reappeared_mono, 'host:pnputil'),
            'capture_finished': anchor(
                self.finish_ns or self.now_ns(), 'collector_stop',
                reason=self.finish_reason),
        }
        candidates = []
        for key, channel in (('kernel_log_last_output', 'kernel-kmsg'),
                             ('console_last_output', 'cdc')):
            entry = timeline[key]
            if entry:
                candidates.append((entry['host_monotonic_ns'], channel, entry))
        if candidates:
            _, channel, entry = max(candidates, key=lambda item: item[0])
            timeline['log_last_output'] = dict(entry, channel=channel)
        else:
            timeline['log_last_output'] = None

        # Each derived uptime uses the fit of the boot the event belongs to: a
        # re-enumerated device is another kernel, and its uptime is not
        # comparable with the previous boot's.
        derived = {}
        if active:
            derived['last_snapshot_uptime_s'] = active['last_uptime']
            derived['last_snapshot_boot_id'] = active['boot_id']
            if active.get('residual_max_s') is not None:
                derived['fit_residual_max_s'] = active['residual_max_s']
        for timeline_key, name in (
                ('kernel_log_last_output', 'last_kmsg'),
                ('console_last_output', 'console_last'),
                ('adb_lost', 'adb_lost'),
                ('usb_disconnect_detected', 'usb_absence_detected')):
            entry = timeline.get(timeline_key) or {}
            derived[f'{name}_uptime_s'] = entry.get('kernel_uptime_s')
            derived[f'{name}_boot_id'] = entry.get('boot_id')
        if self.adb_lost_cause:
            derived['adb_lost_cause'] = self.adb_lost_cause

        usb_entry = timeline.get('usb_disconnect_detected') or {}
        usb_uptime = usb_entry.get('kernel_uptime_s')
        usb_boot = usb_entry.get('boot_id')
        adb_entry = timeline.get('adb_lost') or {}
        adb_uptime = adb_entry.get('kernel_uptime_s')
        adb_boot = adb_entry.get('boot_id')
        evidence = []
        for timeline_key in ('kernel_log_last_output', 'console_last_output'):
            entry = timeline.get(timeline_key) or {}
            if entry.get('kernel_uptime_s') is not None and \
                    entry.get('boot_id') == usb_boot:
                evidence.append(entry['kernel_uptime_s'])
        usb_boot_entry = boots_by_id.get(usb_boot)
        if usb_boot_entry and usb_boot_entry.get('last_uptime') is not None:
            # last snapshot of the boot that was running when USB went away
            evidence.append(usb_boot_entry['last_uptime'])
        if usb_uptime is not None and evidence:
            derived['last_evidence_uptime_s'] = max(evidence)
            derived['last_evidence_boot_id'] = usb_boot
            derived['unlogged_window_s'] = round(usb_uptime - max(evidence), 3)
            derived['log_outlived_usb_detection'] = max(evidence) > usb_uptime
        if adb_uptime is not None and usb_uptime is not None and \
                adb_boot == usb_boot:
            derived['adb_loss_to_usb_disconnect_s'] = round(
                usb_uptime - adb_uptime, 3)
        elif adb_uptime is not None and usb_uptime is not None:
            derived['adb_loss_to_usb_disconnect_s'] = None
            derived['cross_boot_note'] = (
                'ADB loss and USB disconnect belong to different kernel boots; '
                'their uptimes are not comparable, compare host_monotonic_ns')

        return {
            'boots': boots,
            'active_boot': active,
            'timeline': timeline,
            'derived': derived,
            'host': {**self.stamp(), 'host_tick_ms': host_tick_ms()},
            'batch': {
                'usb_samples': self.usb_samples,
                'usb_sample_failures': self.usb_sample_failures,
                'usb_classes_present': {name: value for name, value
                                        in self.usb_classes.items() if value},
                'channels': self.channel_counters(),
                'adb_ok_snapshots': self.adb_ok_snapshots,
                'adb_lost_count': self.adb_lost_count,
                'adb_counters': {
                    'probes': self.adb_probes,
                    'transport_visible_polls': self.adb_transport_visible_polls,
                    'transport_absent_polls': self.adb_transport_absent_polls,
                    'snapshot_ok': self.adb_ok_snapshots,
                    'snapshot_fail': self.adb_snapshot_failures,
                    'snapshot_failure_streak': self.adb_consecutive_failures,
                    'stall_events': self.adb_stalls,
                    'lost_count': self.adb_lost_count,
                    'last_ports_probed': self.adb_ports_probed,
                },
                'handshake': {
                    'enabled': self.handshake.enabled,
                    'armed': self.handshake.armed_ns is not None,
                    'sent': self.handshake.sent,
                    'timed_out': self.handshake.timed_out,
                    'write_failed': self.handshake.failed,
                    'port': self.handshake.port,
                    'cpu_marker': self.handshake.cpu_marker,
                    'ready_seen': self.handshake.ready_seen,
                },
                'console_bytes': self.console_bytes,
                'console_port': self.console_port,
                'console_reopens': self.console_reopens,
                'kmsg_lines': self.kmsg_lines,
                'deadline': {
                    'planned_s': self.args.seconds,
                    'post_loss_seconds': self.args.post_loss_seconds,
                    'extend_seconds': self.deadline.extend_seconds,
                    'end_utc': utc_from_ns(self.wall_from_mono(
                        self.deadline.end_ns)),
                    'extended': self.deadline.extended,
                    'extensions': self.deadline.extensions,
                },
                'collector_crashes': self.crashes,
            },
            'timebase_note': (
                'kernel uptime is /proc/uptime (CLOCK_BOOTTIME, includes suspend); '
                'host_monotonic_ns is CLOCK_MONOTONIC (QPC). Fit per kernel boot_id; '
                'timeline entries carry extrapolation_s, the distance beyond the last '
                'snapshot, so the linear extrapolation error stays visible. A slope far '
                'from 1.0 or a large residual means clock drift or a suspend between '
                'anchors.'),
        }

    def finish(self, reason):
        self.finish_ns = self.now_ns()
        self.finish_reason = reason
        self.handshake.finalize(self.finish_ns)
        self.event('capture_finished', reason=reason,
                   console_bytes=self.console_bytes,
                   kmsg_lines=self.kmsg_lines,
                   usb_present=self.usb_present,
                   adb_online=self.adb_online,
                   deadline_extended=self.deadline.extended)
        timebase = self.timebase()
        (self.out / 'timebase.json').write_text(
            json.dumps(timebase, indent=2) + '\n', encoding='utf-8')
        write_manifest(self.out)
        summary = {
            'log_last_output': (timebase['timeline']['log_last_output'] or {}).get('utc'),
            'adb_lost': (timebase['timeline']['adb_lost'] or {}).get('utc'),
            'usb_disconnect_detected': (
                timebase['timeline']['usb_disconnect_detected'] or {}).get('utc'),
        }
        print(json.dumps(summary, indent=2), flush=True)
        print(json.dumps(timebase.get('derived', {}), indent=2), flush=True)
        return timebase


class LiveRun:
    """Real collectors: USB sampler, ADB worker and CDC follower, three threads."""

    def __init__(self, collector, args):
        self.collector = collector
        self.args = args
        self.stop = collector.stop
        self.env = {**os.environ, 'ADB_LIBUSB': '1'}
        self.streams = {}
        self.attached_port = None
        self.attached_serial = None
        self.cdc = CdcState(collector, args.console_port)
        self.cdc_handle = None
        self.threads = []

    def start(self):
        for name, body in (('usb', self.usb_loop),
                           ('adb', self._adb_loop),
                           ('cdc', self._console_loop)):
            thread = threading.Thread(target=self._guarded, args=(name, body),
                                      name=f'los23-{name}', daemon=True)
            thread.start()
            self.threads.append(thread)

    def _guarded(self, name, body):
        try:
            body()
        except Exception as error:  # one collector dying must not stop the others
            self.collector.crashes.append({'channel': name, 'error': repr(error)})
            self.collector.event('collector_crashed', channel=name,
                                 error=repr(error))

    # -- USB -------------------------------------------------------------
    def usb_loop(self):
        backend = 'pnp' if self.args.usb_backend == 'pnp' else 'pnputil'
        failures = 0
        while not self.stop.is_set():
            started = time.monotonic()
            ids = None
            if backend == 'pnputil':
                ids = pnputil_inventory()
                if ids is None and self.args.usb_backend == 'auto':
                    failures += 1
                    if failures >= self.args.usb_backend_switch:
                        backend = 'pnp'
                        self.collector.event(
                            'usb_backend_switched', from_backend='pnputil',
                            to_backend='pnp', failed_samples=failures,
                            note='pnputil samples were invalid; using '
                                 'Get-CimInstance from now on')
                        ids = pnp_inventory()
                elif ids is not None:
                    failures = 0
            else:
                ids = pnp_inventory()
            if ids is None:
                detail = LAST_PNP_ERROR if backend == 'pnp' else ''
                self.collector.note_usb_failure(
                    f'{backend} sample invalid' + (f': {detail}' if detail else ''))
            else:
                self.collector.note_usb(ids, self.collector.com_ports,
                                        backend=backend)
            interval = self.args.usb_interval
            if backend == 'pnp':
                interval = max(interval, self.args.usb_pnp_interval)
            elapsed = time.monotonic() - started
            self.stop.wait(max(0.0, interval - elapsed))

    def stream_stats(self):
        return {
            name: {'name': name, 'bytes': stream.bytes,
                   'chunks': stream.chunks,
                   'last_write_utc': (
                       utc_from_ns(self.collector.wall_from_mono(
                           stream.last_write_ns))
                       if stream.last_write_ns else None)}
            for name, stream in self.streams.items()
        }

    # -- ADB -------------------------------------------------------------
    def _port_order(self):
        ordered = []
        if self.attached_port:
            ordered.append(self.attached_port)
        for port in self.args.adb_ports:
            if port not in ordered:
                ordered.append(port)
        return ordered

    def _adb_loop(self):
        while not self.stop.is_set():
            # Every port is probed on every round: a server that answers with
            # an empty list must not hide the device another server knows.
            results = probe_adb_ports(self._port_order())
            target = select_adb_target(results, self.args.adb_serial)
            self.collector.note_adb_probe(results, target)
            if target is None:
                self._detach('no_adb_target')
            else:
                used_port, selected = target
                if selected['serial'] != self.attached_serial or \
                        used_port != self.attached_port:
                    self._detach('adb_transport_changed')
                    self.attached_port = used_port
                    self.attached_serial = selected['serial']
                    self.collector.event('adb_attached', adb_port=used_port,
                                         serial=selected['serial'])
                    self._start_streams()
                self._snapshot(used_port, selected['serial'])
            self.stop.wait(self.args.adb_interval)

    def _start_streams(self):
        adb = [self.args.adb, '-P', str(self.attached_port),
               '-s', self.attached_serial]
        for name, command in stream_commands(self.args.logcat_buffers).items():
            stream = Stream(name, command, self.collector.out / name,
                            self.args.fsync_seconds, self.collector)
            try:
                stream.start(adb + command, self.env)
            except OSError as error:
                self.collector.event('stream_start_failed', file=name,
                                     error=str(error))
                continue
            self.streams[name] = stream

    def _detach(self, why):
        if not self.streams and self.attached_serial is None:
            return
        for stream in list(self.streams.values()):
            stream.stop(why)
        self.streams.clear()
        self.attached_serial = None
        self.attached_port = None
        self.collector.event('adb_detached', reason=why)

    def _snapshot(self, port, serial):
        adb = [self.args.adb, '-P', str(port), '-s', serial]
        check_ns = self.collector.now_ns()
        try:
            result = subprocess.run(
                adb + ['shell', SNAPSHOT], capture_output=True,
                env=self.env, timeout=self.args.adb_timeout)
            code = result.returncode
            text = (result.stdout + result.stderr).decode(
                'utf-8', errors='replace').strip()
        except subprocess.TimeoutExpired:
            code, text = 124, 'command timed out'
        except OSError as error:
            code, text = 125, f'invocation failed: {error}'
        record = {
            **self.collector.stamp(check_ns),
            'adb_port': port,
            'adb_serial': serial,
            'exit_code': code,
            'snapshot': text,
            'parsed': parse_snapshot(text) if code == 0 else {},
        }
        self.collector.note_snapshot(record)

    # -- CDC -------------------------------------------------------------
    def _console_loop(self):
        while not self.stop.is_set():
            try:
                self._console_step()
            except Exception as error:
                self.collector.event('console_loop_error', error=repr(error))
                self._close_console()
                self.stop.wait(0.5)

    def _close_console(self):
        if self.cdc_handle is None:
            return
        try:
            self.cdc_handle.close()
        except (OSError, ValueError):
            pass
        self.cdc_handle = None
        self.collector.console_reopens += 1

    def _console_step(self):
        entries = enumerate_com_ports()
        if entries is None:
            ports = None
            stage1 = set()
        else:
            ports = sorted({entry['device'] for entry in entries})
            stage1 = {entry['device'] for entry in entries
                      if entry['pid'] == CONSOLE_STAGE1_PID}
        preferred = None
        if self.collector.handshake.pending and stage1:
            preferred = sorted(stage1)[0]
        self.cdc.update(ports, preferred=preferred)
        if self.cdc.port is None:
            self.collector.handshake.tick(self.collector.now_ns())
            self.stop.wait(0.25)
            return
        if self.cdc_handle is None:
            try:
                self.cdc_handle = open_console(self.cdc.port)
            except (OSError, RuntimeError) as error:
                self.collector.event_once(
                    f'console_open_failed:{self.cdc.port}', 'console_open_failed',
                    port=self.cdc.port, error=str(error))
                self.stop.wait(0.5)
                return
            self.collector.event('console_opened', port=self.cdc.port)
        if self.collector.handshake.pending and self.cdc.port in stage1:
            if self.collector.handshake.arm(self.collector.now_ns(),
                                            port=self.cdc.port):
                # The markers may already be in the buffer from before arming.
                self._handshake_scan(b'')
        misses = 0
        last_probe = time.monotonic()
        while not self.stop.is_set():
            chunk = self.cdc_handle.read(4096)
            if chunk:
                misses = 0
                self.collector.note_console(chunk, port=self.cdc.port)
                self._handshake_scan(chunk)
                continue
            if time.monotonic() - last_probe < self.args.console_probe:
                continue
            last_probe = time.monotonic()
            self.collector.handshake.tick(self.collector.now_ns())
            if self.cdc_handle.is_open is False:
                misses += 1
            else:
                current = serial_ports()
                if current is None:
                    # Enumeration failed: not evidence that the port went away.
                    misses = 0
                elif self.cdc.port not in current:
                    misses += 1
                else:
                    misses = 0
            if misses >= 2:
                break
        self._close_console()

    def _handshake_scan(self, chunk):
        """Feed console bytes to the handshake and write the trigger once."""
        handshake = self.collector.handshake
        if not handshake.enabled or not handshake.pending:
            return
        payload = handshake.consider(chunk, self.collector.now_ns())
        if payload is None:
            return
        try:
            self.cdc_handle.write(payload)
            self.cdc_handle.flush()
        except (OSError, ValueError) as error:
            handshake.mark_failed(error)
            return
        self.collector.note_handshake_write(payload)
        handshake.mark_sent(self.collector.now_ns(), port=self.cdc.port)

    # -- lifecycle -------------------------------------------------------
    def close(self, reason):
        self.stop.set()
        # Snapshot the delivered bytes before the streams are torn down.
        self.collector.stream_stats = self.stream_stats()
        self._detach(reason)
        self._close_console()
        for thread in self.threads:
            thread.join(timeout=5)
        self.collector.event('collectors_joined', reason=reason)


def write_manifest(out):
    lines = []
    for path in sorted(out.iterdir()):
        if not path.is_file() or path.name == 'SHA256SUMS':
            continue
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        lines.append(f'{digest}  {path.name}')
    (out / 'SHA256SUMS').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def simulated_devices(step, wanted=None):
    if not step.get('adb'):
        return []
    serial = step.get('adb_serial') or wanted or 'SIM-ADB'
    return [{'serial': serial, 'state': 'device'}]


def replay(collector, transcript, advance=None, speed=None):
    """Drive the shared state machine from a transcript, without any hardware.

    Returns the stop reason, using the same `Deadline` the live run uses, so the
    size of `--seconds` / `--post-loss-seconds` is testable on real 076 data.
    """
    steps = transcript.get('steps') or []
    cdc = CdcState(collector, collector.args.console_port)
    if collector.handshake.enabled:
        collector.handshake.arm(collector.now_ns(),
                                port=collector.args.console_port)
    previous = 0.0
    reason = 'transcript_ended'
    for step in steps:
        t = float(step.get('t', previous))
        delay = t - previous
        previous = t
        # Would the live run already have stopped before this step?  Then stop
        # exactly at the deadline instead of applying a later sample, unless the
        # tablet is still running and --extend-seconds asks us to continue.
        target_ns = collector.mono_anchor_ns + int(round(t * 1e9))
        while collector.deadline.reached(target_ns):
            if advance is not None:
                advance((collector.deadline.end_ns
                         - collector.mono_anchor_ns) / 1e9)
            now = collector.now_ns()
            if collector.deadline.extend_seconds > 0 and \
                    collector.device_alive(now):
                previous = collector.deadline.end_ns
                collector.deadline.extend_by(
                    now, collector.deadline.extend_seconds,
                    'device_still_running')
                collector.event(
                    'capture_extended', kind='device_still_running',
                    extension_s=collector.deadline.extend_seconds,
                    previous_stop_utc=utc_from_ns(
                        collector.wall_from_mono(previous)),
                    new_stop_utc=utc_from_ns(
                        collector.wall_from_mono(collector.deadline.end_ns)),
                    note='tablet still running; continuing')
                continue
            return collector.deadline.reason()
        if advance is not None:
            advance(t)
        elif delay > 0 and speed:
            time.sleep(delay / speed)
        collector.handshake.tick(collector.now_ns())
        com_ports = [str(port) for port in step.get('com', [])]
        cdc.update(com_ports)
        if step.get('usb_failed'):
            collector.note_usb_failure(step.get('usb_error',
                                                'simulated pnputil failure'))
        else:
            collector.note_usb([str(item) for item in step.get('usb', [])],
                               collector.com_ports)
        if 'adb' in step:
            collector.note_adb(simulated_devices(step, collector.args.adb_serial),
                               5037)
        if step.get('uptime') is not None and step.get('adb') and \
                not step.get('snapshot_fail'):
            parsed = {'uptime': float(step['uptime'])}
            for key in ('boot_id', 'rtc', 'loglevel'):
                if step.get(key) is not None:
                    parsed[key] = step[key]
            collector.note_snapshot({
                **collector.stamp(),
                'adb_port': 5037,
                'exit_code': 0,
                'snapshot': f"{step['uptime']} 0.00",
                'parsed': parsed,
            })
        elif step.get('snapshot_fail') or (
                step.get('uptime') is not None and not step.get('adb')):
            collector.note_snapshot({
                **collector.stamp(),
                'adb_port': 5037,
                'exit_code': 124,
                'snapshot': 'command timed out',
                'parsed': {},
            })
        if step.get('kmsg'):
            collector.note_kmsg(step['kmsg'].encode())
        if step.get('console'):
            data = step['console'].encode()
            collector.note_console(data, port=cdc.port)
            payload = collector.handshake.consider(data, collector.now_ns())
            if payload is not None:
                collector.note_handshake_write(payload)
                collector.handshake.mark_sent(collector.now_ns(), port=cdc.port)
        collector.handshake.tick(collector.now_ns())
        if collector.deadline.reached(collector.now_ns()):
            reason = collector.deadline.reason()
            break
    return reason


def run_transcript(transcript, args, out):
    """Replay a transcript through the collector and write the usual outputs."""
    out.mkdir(parents=True, exist_ok=False)
    base = time.monotonic_ns()
    state = {'t': 0.0}

    def clock():
        return base + int(state['t'] * 1e9)

    collector = Collector(out, args, clock, simulated=True)
    if transcript.get('t0_utc'):
        collector.mono_anchor_ns = base
        collector.wall_anchor_ns = int(
            datetime.fromisoformat(transcript['t0_utc']).timestamp() * 1e9)
    collector.event('capture_started', output=str(out), mode='simulate',
                    transcript=transcript.get('name'))
    reason = replay(collector, transcript,
                    advance=lambda value: state.__setitem__('t', value))
    return collector, collector.finish(reason)


def selftest(args):
    """Replay the committed test-076 transcript and assert the invariants."""
    source = Path(__file__).with_name('los23-evidence-076-pretimeout-replay.json')
    if not source.is_file():
        print(f'missing replay transcript: {source}', file=sys.stderr)
        return 2
    out = Path.cwd() / f'evidence-selftest-{os.getpid()}'
    transcript = json.loads(source.read_text(encoding='utf-8'))
    collector, timebase = run_transcript(transcript, args, out)
    events = [json.loads(line) for line in
              (out / 'events.jsonl').read_text(encoding='utf-8').splitlines()]
    names = [record['event'] for record in events]
    derived = timebase['derived']
    timeline = timebase['timeline']
    problems = []
    for required in ('usb_changed', 'usb_absent', 'usb_reappeared',
                     'adb_lost', 'post_loss_window_armed', 'capture_finished'):
        if required not in names:
            problems.append(f'missing event {required}')
    if 'adb_not_yet_visible' in names:
        problems.append('ADB absence before the first sighting was treated as a loss')
    mono = [record['host_monotonic_ns'] for record in events]
    if mono != sorted(mono):
        problems.append('event timestamps are not monotonic')
    if not timeline.get('log_last_output'):
        problems.append('timebase has no log_last_output')
    if not timeline.get('adb_lost'):
        problems.append('timebase has no adb_lost')
    if not timeline.get('usb_disconnect_detected'):
        problems.append('timebase has no usb_disconnect_detected')
    if not (253.0 < derived.get('adb_lost_uptime_s', 0) < 255.0):
        problems.append(f"adb_lost_uptime_s off: {derived.get('adb_lost_uptime_s')}")
    if not (287.5 < derived.get('usb_absence_detected_uptime_s', 0) < 289.5):
        problems.append('usb_absence_detected_uptime_s off: '
                        f"{derived.get('usb_absence_detected_uptime_s')}")
    if not (34.0 < derived.get('unlogged_window_s', 0) < 35.0):
        problems.append(f"unlogged_window_s off: {derived.get('unlogged_window_s')}")
    if collector.console_bytes != 0:
        problems.append('076 replay must not invent console bytes')
    print(f'selftest output: {out}')
    if problems:
        print('SELFTEST FAILED')
        for problem in problems:
            print(f'  - {problem}')
        return 1
    print('SELFTEST PASSED (076 replay: ADB loss 253.7 s, USB gone 288.2 s, '
          'unlogged window 34.5 s, no invented console bytes)')
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output', nargs='?', type=Path,
                        help='new directory for this capture (positional)')
    parser.add_argument('--out', dest='out_alias', type=Path, metavar='DIR',
                        help='accepted for old notes; the positional output wins '
                             'and giving both with different values is an error')
    parser.add_argument('--adb', default='D:/TB371FC/platform-tools/adb.exe',
                        help='adb executable (never started as a server)')
    parser.add_argument('--adb-port', type=int, action='append',
                        dest='adb_ports_opt', metavar='PORT',
                        help='existing local ADB server port, repeatable '
                             '(default: 5037 5038 5039)')
    parser.add_argument('--adb-ports', dest='adb_ports_list', metavar='LIST',
                        help='comma or space separated alias of repeated '
                             '--adb-port')
    parser.add_argument('--adb-serial', '--serial', dest='adb_serial',
                        metavar='SERIAL', default=TARGET_ADB_SERIAL,
                        help='adb -s selector; locked to %r by default '
                             '(use --adb-serial-auto for "the only device")'
                             % TARGET_ADB_SERIAL)
    parser.add_argument('--adb-serial-auto', action='store_true',
                        help='do not lock a serial: use the only online device '
                             'and attach nothing when several are listed')
    parser.add_argument('--console-port', '--cdc-com', dest='console_port',
                        metavar='COM', default=None,
                        help='pin the CDC console COM port (default: autodetect)')
    parser.add_argument('--seconds', '--duration-sec', dest='seconds', type=float,
                        metavar='SEC', default=3600.0,
                        help='planned capture duration (default: 3600)')
    parser.add_argument('--post-loss-seconds', type=float, metavar='SEC',
                        default=120.0,
                        help='keep collecting this long after a loss; only ever '
                             'extends the run (default: 120, enough to cover '
                             'R108 re-enumeration and Fastboot)')
    parser.add_argument('--extend-seconds', type=float, metavar='SEC', default=0.0,
                        help='when the deadline is reached and the tablet is '
                             'still running, continue in chunks of this many '
                             'seconds (default: 0 = stop at the deadline)')
    parser.add_argument('--progress-seconds', type=float, metavar='SEC',
                        default=30.0,
                        help='write a progress heartbeat with per-channel byte '
                             'counters this often (default: 30)')
    parser.add_argument('--usb-interval', dest='usb_interval', type=float,
                        metavar='SEC', default=None,
                        help='USB sampling period in seconds (default: 0.2)')
    parser.add_argument('--usb-poll-ms', dest='usb_poll_ms', type=float,
                        metavar='MS', help='alias of --usb-interval, in ms')
    parser.add_argument('--usb-backend', choices=('auto', 'pnputil', 'pnp'),
                        default='auto',
                        help='USB inventory source: auto = pnputil then '
                             'Get-CimInstance, pnputil = only pnputil, pnp = only '
                             'Get-CimInstance (default: auto)')
    parser.add_argument('--usb-backend-switch', type=int, metavar='N', default=3,
                        help='invalid pnputil samples before switching to '
                             'Get-CimInstance (default: 3)')
    parser.add_argument('--usb-pnp-interval', type=float, metavar='SEC',
                        default=0.5,
                        help='USB sampling period while on the Get-CimInstance '
                             'backend (default: 0.5)')
    parser.add_argument('--adb-interval', type=float, metavar='SEC', default=1.0,
                        help='ADB poll/snapshot period (default: 1.0)')
    parser.add_argument('--adb-timeout', type=float, metavar='SEC', default=3.0,
                        help='per-snapshot timeout (default: 3.0)')
    parser.add_argument('--adb-stall-snapshots', type=int, metavar='N', default=3,
                        help='consecutive failed snapshots that declare the ADB '
                             'channel lost (default: 3)')
    parser.add_argument('--logcat-buffers', metavar='LIST',
                        default='main,system,crash,events',
                        help='comma separated logcat buffers to stream '
                             '(default: main,system,crash,events; drop buffers '
                             'to cut device-side log volume)')
    parser.add_argument('--fsync-seconds', type=float, metavar='SEC', default=0.5,
                        help='fsync period for streamed logs (default: 0.5)')
    parser.add_argument('--console-probe', type=float, metavar='SEC', default=1.0,
                        help='how often an open COM port is re-checked '
                             '(default: 1.0)')
    parser.add_argument('--handshake', action='store_true',
                        help='write the R108 stage-1 trigger TB371FC-LINUX618 once '
                             'both handoff markers appear on the stage-1 CDC '
                             'console (1D6B:0104)')
    parser.add_argument('--handshake-timeout', type=float, metavar='SEC',
                        default=60.0,
                        help='stop waiting for the handshake markers after this '
                             'long (default: 60); the capture continues and the '
                             'exit code becomes 3')
    parser.add_argument('--handshake-cpu-marker', metavar='TEXT', default=None,
                        help='override the CPU marker the handshake waits for '
                             '(default: online CPUs: 0)')
    parser.add_argument('--self-test', action='store_true',
                        help='replay the committed 076 transcript and verify it')
    parser.add_argument('--simulate', type=Path, metavar='TRANSCRIPT',
                        help='replay a transcript file instead of touching hardware')
    return parser


def normalize(parser, args):
    if args.output is not None and args.out_alias is not None and \
            args.output.resolve() != args.out_alias.resolve():
        parser.error('give the output directory once: positional or --out, not both')
    if args.output is None:
        args.output = args.out_alias
    if args.usb_interval is not None and args.usb_poll_ms is not None:
        parser.error('use either --usb-interval or --usb-poll-ms, not both')
    if args.usb_poll_ms is not None:
        args.usb_interval = args.usb_poll_ms / 1000.0
    if args.usb_interval is None:
        args.usb_interval = 0.2
    ports = list(args.adb_ports_opt or [])
    for chunk in (args.adb_ports_list or '').replace(',', ' ').split():
        try:
            ports.append(int(chunk))
        except ValueError:
            parser.error(f'invalid ADB port: {chunk!r}')
    args.adb_ports = ports or [5037, 5038, 5039]
    if any(not 1 <= port <= 65535 for port in args.adb_ports):
        parser.error('ADB ports must be in 1..65535')
    if args.seconds <= 0:
        parser.error('--seconds must be positive')
    if args.post_loss_seconds < 0:
        parser.error('--post-loss-seconds must not be negative')
    if args.usb_interval <= 0 or args.adb_interval <= 0 or args.adb_timeout <= 0:
        parser.error('sampling intervals and timeouts must be positive')
    if args.usb_pnp_interval <= 0:
        parser.error('--usb-pnp-interval must be positive')
    if args.usb_backend_switch < 1:
        parser.error('--usb-backend-switch must be at least 1')
    if args.extend_seconds < 0:
        parser.error('--extend-seconds must not be negative')
    if args.progress_seconds <= 0:
        parser.error('--progress-seconds must be positive')
    if args.adb_serial_auto:
        if args.adb_serial not in (None, TARGET_ADB_SERIAL):
            parser.error('use either --adb-serial or --adb-serial-auto')
        args.adb_serial = None
    if args.console_probe <= 0:
        parser.error('--console-probe must be positive')
    if args.handshake_timeout <= 0:
        parser.error('--handshake-timeout must be positive')
    if args.adb_stall_snapshots < 1:
        parser.error('--adb-stall-snapshots must be at least 1')
    buffers = [item.strip() for item in
               args.logcat_buffers.replace(';', ',').split(',') if item.strip()]
    if not buffers:
        parser.error('--logcat-buffers must name at least one buffer')
    args.logcat_buffers = buffers
    if args.self_test and args.output is not None:
        parser.error('--self-test writes its own output directory')
    if args.self_test and args.simulate is not None:
        parser.error('choose --self-test or --simulate')
    if not args.self_test and args.simulate is None and args.output is None:
        parser.error('output directory is required unless --self-test is used')
    return args


def main(argv=None):
    parser = build_parser()
    args = normalize(parser, parser.parse_args(argv))

    if args.self_test:
        return selftest(args)

    if args.simulate is not None:
        out = args.output.resolve()
        transcript = json.loads(args.simulate.read_text(encoding='utf-8'))
        collector, timebase = run_transcript(transcript, args, out)
        print(f'simulated capture: {out} ({collector.finish_reason})',
              flush=True)
        return exit_code(collector)

    if not pyserial_available():
        parser.error('pyserial is required for live CDC capture: '
                     'python -m pip install pyserial '
                     '(--simulate and --self-test do not need it)')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    collector = Collector(out, args, time.monotonic_ns)
    collector.event('capture_started', output=str(out),
                    adb_ports=args.adb_ports,
                    adb_serial=args.adb_serial,
                    console_port=args.console_port,
                    usb_interval=args.usb_interval,
                    seconds=args.seconds,
                    post_loss_seconds=args.post_loss_seconds)

    run = LiveRun(collector, args)
    run.start()
    collector.event('capture_plan', planned_s=args.seconds,
                    post_loss_seconds=args.post_loss_seconds,
                    extend_seconds=args.extend_seconds,
                    progress_seconds=args.progress_seconds,
                    note='the run only stops at the deadline (extended while the '
                         'tablet is still alive) or on Ctrl-C')
    reason = 'interrupted'
    last_progress = collector.now_ns()
    try:
        while True:
            now = collector.now_ns()
            if collector.deadline.reached(now):
                if collector.deadline.extend_seconds > 0 and \
                        collector.device_alive(now):
                    previous = collector.deadline.end_ns
                    collector.deadline.extend_by(
                        now, collector.deadline.extend_seconds,
                        'device_still_running')
                    collector.event(
                        'capture_extended', kind='device_still_running',
                        extension_s=collector.deadline.extend_seconds,
                        previous_stop_utc=utc_from_ns(
                            collector.wall_from_mono(previous)),
                        new_stop_utc=utc_from_ns(
                            collector.wall_from_mono(collector.deadline.end_ns)),
                        note='tablet still running; continuing')
                    continue
                reason = collector.deadline.reason()
                break
            if now - last_progress >= int(round(args.progress_seconds * 1e9)):
                last_progress = now
                collector.progress()
            collector.stop.wait(min(0.2, collector.deadline.remaining_s(now)))
    except KeyboardInterrupt:
        reason = 'interrupted'
    finally:
        run.close(reason)
        collector.finish(reason)
    return exit_code(collector)


def exit_code(collector):
    """0 when the capture ran, 3 when --handshake was asked for but not sent.

    A missing handshake does not invalidate the capture: the device falls back
    to bootloader on its own, and the CDC/ADB/USB evidence is still written.
    The exit code only makes the failure impossible to miss in a script.
    """
    handshake = collector.handshake
    if handshake.enabled and not handshake.sent:
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
