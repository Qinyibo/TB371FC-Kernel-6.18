#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Offline regression tests for los23-evidence-collect.py (D-P1).

No hardware is touched: every scenario is either a synthetic transcript or the
committed test-076 replay.  Each run is a real subprocess invocation of the
collector with ``--simulate``, so the CLI, the argparse names, the deadline
logic and the timebase writer are all exercised end to end.

Run from the los23-local directory:

  python -m unittest discover -s tests -v
  python tests/test_evidence_collect.py -v
"""

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parent
SCRIPT = LOCAL / 'los23-evidence-collect.py'
REPLAY_076 = LOCAL / 'los23-evidence-076-pretimeout-replay.json'
TRANSCRIPTS = HERE / 'transcripts'
TARGET_SERIAL = 'TB371FC-LINUX618-DIAG'


def load_module():
    spec = importlib.util.spec_from_file_location(
        'los23_evidence_collect', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_jsonl(path):
    return [json.loads(line) for line in
            path.read_text(encoding='utf-8').splitlines() if line.strip()]


class Capture:
    """Output of one simulated collector run."""

    def __init__(self, out):
        self.out = out
        self.events = read_jsonl(out / 'events.jsonl')
        self.names = [record['event'] for record in self.events]
        self.timebase = json.loads(
            (out / 'timebase.json').read_text(encoding='utf-8'))
        self.timeline = self.timebase['timeline']
        self.derived = self.timebase['derived']
        self.batch = self.timebase['batch']
        self.boots = self.timebase['boots']
        self.console = (out / 'console-cdc.txt').read_bytes() \
            if (out / 'console-cdc.txt').exists() else b''
        self.chunks = read_jsonl(out / 'console-chunks.jsonl') \
            if (out / 'console-chunks.jsonl').exists() else []
        self.usb = read_jsonl(out / 'usb-timeline.jsonl') \
            if (out / 'usb-timeline.jsonl').exists() else []
        self.handshake_writes = (out / 'handshake-writes.txt').read_bytes() \
            if (out / 'handshake-writes.txt').exists() else b''

    def count(self, name):
        return self.names.count(name)

    def first(self, name):
        for record in self.events:
            if record['event'] == name:
                return record
        return None

    def all(self, name):
        return [record for record in self.events if record['event'] == name]

    def finished_utc(self):
        return self.first('capture_finished')['utc']

    def reason(self):
        return self.first('capture_finished')['reason']

    def expected_utc(self, seconds):
        """UTC of `seconds` after the transcript t0."""
        transcript = json.loads(self.source.read_text(encoding='utf-8'))
        base = datetime.fromisoformat(transcript['t0_utc'])
        return (base + timedelta(seconds=seconds)).isoformat(
            timespec='milliseconds')


class CollectorCase(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='los23-d-test-'))
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def simulate(self, transcript, *extra, name='capture', expect_rc=0):
        path = TRANSCRIPTS / transcript if isinstance(transcript, str) else transcript
        out = self.tmp / f'{name}-{len(list(self.tmp.iterdir()))}'
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(out), '--simulate', str(path),
             *[str(item) for item in extra]],
            capture_output=True, text=True, timeout=180)
        self.assertEqual(
            result.returncode, expect_rc,
            f'collector exited {result.returncode}, expected {expect_rc}\n'
            f'stdout:\n{result.stdout}\nstderr:\n{result.stderr}')
        capture = Capture(out)
        capture.source = path
        self.assertEqual(capture.batch['collector_crashes'], [],
                         'a collector thread crashed')
        mono = [record['host_monotonic_ns'] for record in capture.events]
        self.assertEqual(mono, sorted(mono), 'event timestamps are not monotonic')
        self.assertTrue((out / 'SHA256SUMS').is_file(), 'manifest missing')
        return capture

    # -- 1 ---------------------------------------------------------------
    def test_adb_late_appearance_is_not_a_loss(self):
        """Review item 4: ADB missing at start, present from 70 s on."""
        capture = self.simulate('t01-adb-late.json', '--seconds', 90,
                                '--post-loss-seconds', 30)
        self.assertEqual(capture.count('adb_lost'), 0,
                         'start-up ADB absence was reported as a device loss')
        self.assertEqual(capture.count('post_loss_window_armed'), 0,
                         'start-up ADB absence armed the post-loss window')
        self.assertEqual(capture.count('adb_not_yet_visible'), 1)
        visible = capture.first('adb_devices_visible')
        self.assertIsNotNone(visible)
        self.assertEqual(visible['utc'], capture.expected_utc(70.0))
        self.assertEqual(capture.reason(), 'duration_elapsed')
        self.assertEqual(capture.finished_utc(), capture.expected_utc(90.0))
        self.assertFalse(capture.batch['deadline']['extended'])
        self.assertIsNone(capture.derived['adb_lost_uptime_s'])
        self.assertIsNone(capture.derived['usb_absence_detected_uptime_s'])
        self.assertEqual(len(capture.boots), 1)
        self.assertEqual(capture.boots[0]['samples'], 3,
                         'a snapshot after the deadline was captured')

    # -- 2 ---------------------------------------------------------------
    def test_adb_loss_keeps_cdc_running(self):
        """Review item 5: CDC keeps producing bytes after ADB dies."""
        capture = self.simulate('t02-adb-loss-cdc-continues.json',
                                '--seconds', 300, '--post-loss-seconds', 60)
        lost = capture.first('adb_lost')
        self.assertIsNotNone(lost)
        self.assertEqual(lost['cause'], 'device_absent')
        self.assertEqual(lost['utc'], capture.expected_utc(254.0))
        self.assertIn(b'wdt_bark irq=132', capture.console)
        self.assertIn(b'late byte after the planned deadline', capture.console)
        self.assertEqual(capture.count('console_attached'), 1)
        self.assertEqual(capture.count('console_detached'), 0,
                         'CDC was detached together with ADB')
        after = [chunk for chunk in capture.chunks
                 if chunk['host_monotonic_ns'] > lost['host_monotonic_ns']]
        self.assertGreaterEqual(len(after), 4,
                                'no CDC chunks after the ADB loss')
        self.assertTrue(capture.batch['deadline']['extended'])
        self.assertEqual(capture.reason(), 'post_loss_elapsed')
        self.assertEqual(capture.finished_utc(), capture.expected_utc(314.0))
        self.assertAlmostEqual(capture.derived['adb_lost_uptime_s'], 354.0, 1)
        self.assertIsNone(capture.derived['usb_absence_detected_uptime_s'],
                          'CDC output must not be reported as a USB disconnect')

    # -- 3 ---------------------------------------------------------------
    def test_cdc_port_vanishes_without_adb_loss(self):
        """Review item 8: the COM port disappears while ADB is healthy."""
        capture = self.simulate('t03-cdc-gone-288.json', '--seconds', 300,
                                '--post-loss-seconds', 60)
        detached = capture.first('console_detached')
        self.assertIsNotNone(detached)
        self.assertEqual(detached['port'], 'COM7')
        self.assertEqual(detached['reason'], 'port_vanished')
        self.assertEqual(detached['utc'], capture.expected_utc(288.0))
        self.assertEqual(capture.count('console_attached'), 1)
        self.assertEqual(capture.count('adb_lost'), 0)
        self.assertEqual(capture.count('usb_absent'), 0,
                         'a vanishing CDC port was reported as a USB disconnect')
        self.assertEqual(capture.derived['console_last_uptime_s'], 385.0)
        self.assertEqual(capture.timeline['console_last_output']['utc'],
                         capture.expected_utc(285.0))
        self.assertEqual(capture.timeline['log_last_output']['channel'], 'cdc')
        self.assertEqual(capture.reason(), 'duration_elapsed')

    # -- 4 ---------------------------------------------------------------
    def test_three_usb_classes_are_separate(self):
        """Review item 7: Android, R108 stage-1 and Fastboot differ."""
        capture = self.simulate('t04-r108-renumeration.json', '--seconds', 120,
                                '--post-loss-seconds', 60)
        changes = capture.all('usb_class_changed')
        by_class = {}
        for record in changes:
            by_class.setdefault(record['usb_class'], []).append(record['present'])
        self.assertIn('android_usb', by_class)
        self.assertEqual(by_class['android_usb'], [True, False, True])
        self.assertEqual(by_class['r108_stage1'], [True, False])
        self.assertEqual(by_class['fastboot'], [True, False])
        classes_seen = set()
        for sample in capture.usb:
            classes_seen.update(sample.get('classes') or {})
        self.assertEqual(classes_seen,
                         {'android_usb', 'r108_stage1', 'fastboot'})
        self.assertEqual(capture.count('usb_absent'), 2)
        self.assertEqual(capture.count('usb_reappeared'), 2)
        self.assertEqual(len(capture.boots), 2,
                         'the re-enumerated Android boot was not fitted separately')

    # -- 5 ---------------------------------------------------------------
    def test_pnputil_failure_is_not_a_disconnect(self):
        """Review item 6: a failed sample keeps the old USB state."""
        capture = self.simulate('t05-pnputil-failure.json', '--seconds', 60,
                                '--post-loss-seconds', 5)
        self.assertEqual(capture.count('usb_absent'), 0,
                         'a failed pnputil call was read as an empty device list')
        self.assertEqual(capture.count('usb_present'), 1)
        self.assertEqual(capture.count('usb_sample_failed'), 1)
        self.assertEqual(capture.count('usb_sample_recovered'), 1)
        self.assertEqual(capture.batch['usb_sample_failures'], 3)
        failed = [sample for sample in capture.usb if sample.get('sample_failed')]
        self.assertEqual(len(failed), 3)
        self.assertEqual(capture.count('post_loss_window_armed'), 0)
        self.assertIsNone(capture.derived['usb_absence_detected_uptime_s'])
        self.assertFalse(capture.batch['deadline']['extended'])

    # -- 6 ---------------------------------------------------------------
    def test_brief_usb_disconnect_and_reconnect(self):
        """A real 0.4 s disconnect is reported, and the run is not shortened."""
        capture = self.simulate('t06-usb-brief-blip.json', '--seconds', 20,
                                '--post-loss-seconds', 2)
        absent = capture.first('usb_absent')
        self.assertIsNotNone(absent)
        self.assertEqual(absent['utc'], capture.expected_utc(10.4))
        reappeared = capture.first('usb_reappeared')
        self.assertIsNotNone(reappeared)
        self.assertAlmostEqual(reappeared['absent_for_s'], 0.4, 2)
        self.assertEqual(capture.count('adb_lost'), 1)
        self.assertEqual(capture.count('adb_recovered'), 1)
        self.assertIn(b'before the blip', capture.console)
        self.assertIn(b'after the reconnect', capture.console)
        self.assertFalse(capture.batch['deadline']['extended'],
                         '--post-loss-seconds=2 must not shorten a 20 s plan')
        self.assertEqual(capture.reason(), 'duration_elapsed')
        self.assertEqual(capture.finished_utc(), capture.expected_utc(20.0))

    # -- 7 ---------------------------------------------------------------
    def test_com_number_change(self):
        """Review item 8: COM7 -> COM9 detach, reopen and byte attribution."""
        capture = self.simulate('t07-com-number-change.json', '--seconds', 30,
                                '--post-loss-seconds', 60)
        self.assertEqual(capture.count('console_attached'), 2)
        detached = capture.first('console_detached')
        self.assertEqual(detached['port'], 'COM7')
        self.assertEqual(detached['reason'], 'port_vanished')
        second = capture.all('console_attached')[1]
        self.assertEqual(second['port'], 'COM9')
        self.assertEqual(second['rebound_from'], 'COM7')
        self.assertEqual({chunk['port'] for chunk in capture.chunks},
                         {'COM7', 'COM9'})
        self.assertIn(b'on COM7', capture.console)
        self.assertIn(b'still on COM9', capture.console)
        self.assertEqual(capture.batch['console_port'], 'COM9')
        self.assertEqual(capture.count('usb_absent'), 0)

    # -- 8 ---------------------------------------------------------------
    def test_planned_duration_is_enforced(self):
        """Review item 3: --seconds really stops the main loop."""
        capture = self.simulate('t08-planned-duration.json', '--seconds', 60,
                                '--post-loss-seconds', 60)
        self.assertEqual(capture.reason(), 'duration_elapsed')
        self.assertEqual(capture.finished_utc(), capture.expected_utc(60.0))
        self.assertEqual(len(capture.boots), 1)
        self.assertEqual(capture.boots[0]['samples'], 3,
                         'a step past the deadline was applied')
        self.assertNotIn(b'must not be captured', capture.console)
        self.assertEqual(capture.count('usb_absent'), 0)
        self.assertEqual(capture.count('adb_lost'), 0)
        last = max(record['host_monotonic_ns'] for record in capture.events
                   if record['event'] != 'capture_finished')
        self.assertLessEqual(last, capture.first('capture_finished')['host_monotonic_ns'])

    # -- 9 ---------------------------------------------------------------
    def test_post_loss_extends_but_never_shortens(self):
        """Review items 3 and 5: the loss window only moves the stop later."""
        delayed = self.simulate('t09-post-loss-window.json', '--seconds', 30,
                                '--post-loss-seconds', 45, name='extended')
        self.assertTrue(delayed.batch['deadline']['extended'])
        self.assertEqual(delayed.reason(), 'post_loss_elapsed')
        self.assertEqual(delayed.finished_utc(), delayed.expected_utc(65.0))
        self.assertEqual(delayed.count('post_loss_window_extended'), 1)
        r108 = [sample for sample in delayed.usb
                if sample.get('classes', {}).get('r108_stage1')]
        self.assertEqual(len(r108), 1,
                         're-enumeration inside the extended window was lost')
        self.assertEqual(r108[0]['utc'], delayed.expected_utc(64.5))

        early = self.simulate('t09-post-loss-window.json', '--seconds', 60,
                              '--post-loss-seconds', 5, name='not-shortened')
        self.assertFalse(early.batch['deadline']['extended'])
        self.assertEqual(early.count('post_loss_window_extended'), 0)
        self.assertEqual(early.reason(), 'duration_elapsed')
        self.assertEqual(early.finished_utc(), early.expected_utc(60.0))

    # -- 10 --------------------------------------------------------------
    def test_timebase_fits_each_boot_separately(self):
        """Review item 10: separate boot_id fits and boot-correct attribution."""
        capture = self.simulate('t10-two-boots.json', '--seconds', 200,
                                '--post-loss-seconds', 30)
        self.assertEqual(len(capture.boots), 2)
        ids = [boot['boot_id'] for boot in capture.boots]
        self.assertEqual(ids, ['bootA', 'bootB'])
        for boot in capture.boots:
            self.assertAlmostEqual(boot['slope'], 1.0, 6)
            self.assertLess(boot['residual_max_s'], 1e-3)
        self.assertEqual(capture.timeline['adb_lost']['boot_id'], 'bootA')
        self.assertEqual(capture.timeline['usb_disconnect_detected']['boot_id'],
                         'bootA')
        self.assertEqual(capture.timeline['kernel_log_last_output']['boot_id'],
                         'bootB')
        self.assertEqual(capture.derived['last_snapshot_boot_id'], 'bootB')
        # Extrapolating boot A events with boot A's fit, not with the active
        # (later) boot's fit.
        self.assertAlmostEqual(capture.derived['adb_lost_uptime_s'], 112.0, 2)
        self.assertAlmostEqual(
            capture.derived['usb_absence_detected_uptime_s'], 120.0, 2)
        self.assertAlmostEqual(capture.derived['unlogged_window_s'], 10.0, 2)
        self.assertAlmostEqual(
            capture.derived['adb_loss_to_usb_disconnect_s'], 8.0, 2)
        self.assertEqual(capture.derived['adb_lost_boot_id'], 'bootA')

    # -- 11 --------------------------------------------------------------
    def test_real_076_replay_is_preserved_and_reproduces_the_gap(self):
        """The committed 076 transcript must keep producing the known numbers."""
        self.assertTrue(REPLAY_076.is_file())
        raw = json.loads(REPLAY_076.read_text(encoding='utf-8'))
        self.assertEqual(len(raw['steps']), 34)
        self.assertEqual(raw['steps'][-1]['t'], 398.015)
        self.assertEqual(raw['steps'][-1]['usb'],
                         ['USB\\VID_1D6B&PID_0104\\TB371FC-R108-STAGE1'])
        capture = self.simulate(REPLAY_076, '--seconds', 420,
                                '--post-loss-seconds', 60)
        self.assertEqual(capture.console, b'',
                         'the 076 run captured no console; do not invent bytes')
        self.assertAlmostEqual(capture.derived['last_kmsg_uptime_s'], 253.712, 2)
        self.assertAlmostEqual(capture.derived['adb_lost_uptime_s'], 253.712, 2)
        self.assertAlmostEqual(
            capture.derived['usb_absence_detected_uptime_s'], 288.207, 2)
        self.assertAlmostEqual(capture.derived['unlogged_window_s'], 34.495, 2)
        self.assertLess(capture.derived['fit_residual_max_s'], 0.05)
        self.assertEqual(capture.timeline['adb_lost']['cause'], 'device_absent')
        self.assertEqual(capture.timeline['usb_disconnect_detected']['utc'],
                         '2026-11-30T06:28:57.944+00:00')
        self.assertEqual(capture.count('adb_not_yet_visible'), 0)

        # A shorter --seconds must cut the replay before USB disappears and must
        # not invent a disconnect.
        short = self.simulate(REPLAY_076, '--seconds', 300,
                              '--post-loss-seconds', 60, name='short')
        self.assertIsNone(short.timeline['usb_disconnect_detected'])
        self.assertIsNone(short.derived['usb_absence_detected_uptime_s'])
        self.assertEqual(short.reason(), 'duration_elapsed')

    # -- 12 --------------------------------------------------------------
    def test_self_test_flag_runs_the_076_replay(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), '--self-test'],
            capture_output=True, text=True, timeout=180, cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('SELFTEST PASSED', result.stdout)
        outputs = list(self.tmp.glob('evidence-selftest-*'))
        self.assertEqual(len(outputs), 1)

    # -- 13 --------------------------------------------------------------
    def test_cli_accepts_every_documented_name(self):
        """Review items 1 and 2: argparse names match the handoff document."""
        module = load_module()
        parser = module.build_parser()

        # The command quoted in the round-1 handoff (docs/PORTING/
        # OFFLINE-ROUND1-REVIEW.md section 5.1) must parse unchanged.
        handoff = module.normalize(parser, parser.parse_args([
            '--adb', 'D:/TB371FC/platform-tools/adb.exe',
            '--serial', 'HA1W0JA3',
            '--cdc-com', 'COM7',
            '--usb-poll-ms', '300',
            '--duration-sec', '600',
            '--post-loss-seconds', '60',
            '--out', 'D:/capture/test-079',
        ]))
        self.assertEqual(handoff.adb_serial, 'HA1W0JA3')
        self.assertEqual(handoff.console_port, 'COM7')
        self.assertEqual(handoff.seconds, 600.0)
        self.assertAlmostEqual(handoff.usb_interval, 0.3, 6)
        self.assertEqual(str(handoff.output).replace('\\', '/'),
                         'D:/capture/test-079')

        # The canonical form: output directory positional, canonical names.
        canonical = module.normalize(parser, parser.parse_args([
            'D:/capture/test-079',
            '--adb', 'D:/TB371FC/platform-tools/adb.exe',
            '--adb-serial', 'TB371FC-LINUX618-DIAG',
            '--console-port', 'COM7',
            '--usb-interval', '0.2',
            '--seconds', '600',
            '--post-loss-seconds', '60',
        ]))
        self.assertEqual(str(canonical.output).replace('\\', '/'),
                         'D:/capture/test-079')
        self.assertEqual(canonical.adb_ports, [5037, 5038, 5039])
        self.assertEqual(canonical.adb_serial, 'TB371FC-LINUX618-DIAG')

        repeated = module.normalize(parser, parser.parse_args([
            'out', '--adb-port', '5037', '--adb-port', '5038']))
        self.assertEqual(repeated.adb_ports, [5037, 5038])
        listed = module.normalize(parser, parser.parse_args([
            'out', '--adb-ports', '5037,5039']))
        self.assertEqual(listed.adb_ports, [5037, 5039])

        for bad in (['out', '--out', 'other'],
                    ['out', '--usb-interval', '1', '--usb-poll-ms', '500'],
                    ['--seconds', '10'],
                    ['out', '--seconds', '0'],
                    ['out', '--adb-port', '70000']):
            with self.assertRaises(SystemExit, msg=f'accepted invalid {bad}'), \
                    contextlib.redirect_stderr(io.StringIO()):
                module.normalize(parser, parser.parse_args(bad))

    def test_help_lists_the_canonical_options(self):
        result = subprocess.run([sys.executable, str(SCRIPT), '--help'],
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0)
        for option in ('--seconds', '--post-loss-seconds', '--usb-interval',
                       '--console-port', '--adb-serial', '--simulate',
                       '--self-test', '--out'):
            self.assertIn(option, result.stdout)
        self.assertIn('positional', result.stdout)

    # -- 14 --------------------------------------------------------------
    def test_pnputil_failure_modes_are_not_an_empty_list(self):
        """Review item 6 at unit level: every invalid sample returns None."""
        module = load_module()

        class Result:
            def __init__(self, code, stdout=b''):
                self.returncode = code
                self.stdout = stdout

        cases = {
            'non-zero exit': (lambda *a, **k: Result(1), None),
            'garbage output': (lambda *a, **k: Result(0, b'no devices here\n'), None),
            'empty output': (lambda *a, **k: Result(0, b''), None),
            'os error': (lambda *a, **k: (_ for _ in ()).throw(OSError('x')), None),
            'timeout': (lambda *a, **k: (_ for _ in ()).throw(
                module.subprocess.TimeoutExpired('pnputil', 5)), None),
            'valid but no tablet':
                (lambda *a, **k: Result(0, b'Instance ID: USB\\VID_1234&PID_5678\\X\n'),
                 []),
            'valid with tablet':
                (lambda *a, **k: Result(
                    0,
                    ("Instance ID: USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG\n"
                     "Instance ID: USB\\VID_1234&PID_5678\\X\n").encode()),
                 ['USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG']),
        }
        original = module.subprocess.run
        try:
            for name, (fake, expected) in cases.items():
                module.subprocess.run = fake
                self.assertEqual(module.pnputil_inventory(), expected,
                                 f'pnputil_inventory wrong for {name}')
        finally:
            module.subprocess.run = original

    def test_usb_classification(self):
        module = load_module()
        self.assertEqual(module.classify_usb(
            'USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG'), 'android_usb')
        self.assertEqual(module.classify_usb(
            'USB\\VID_1D6B&PID_0104\\TB371FC-R108-STAGE1'), 'r108_stage1')
        self.assertEqual(module.classify_usb(
            'USB\\VID_18D1&PID_D00D\\TB371FC-FASTBOOT'), 'fastboot')
        self.assertEqual(module.classify_usb(
            'USB\\VID_1D6B&PID_0104\\SOMETHING-ELSE'), 'android_usb')
        self.assertIsNone(module.classify_usb(
            'USB\\VID_1234&PID_5678\\UNRELATED'))

    def test_deadline_only_extends(self):
        module = load_module()
        late = module.Deadline(0, 30, 45)
        self.assertTrue(late.extend_for_loss(20 * 10 ** 9, 'usb_disconnect'))
        self.assertEqual(late.end_ns, 65 * 10 ** 9)
        self.assertFalse(late.extend_for_loss(1 * 10 ** 9, 'adb_loss'))
        self.assertTrue(late.extended)
        self.assertEqual(late.reason(), 'post_loss_elapsed')

        early = module.Deadline(0, 60, 5)
        self.assertFalse(early.extend_for_loss(10 * 10 ** 9, 'usb_disconnect'))
        self.assertEqual(early.end_ns, 60 * 10 ** 9)
        self.assertFalse(early.extended)
        self.assertEqual(early.reason(), 'duration_elapsed')

    def test_pyserial_is_required_for_live_capture(self):
        """Review item 9: no timeout-less blocking read as a fallback."""
        module = load_module()
        self.assertTrue(module.pyserial_available())
        original = sys.modules.get('serial')
        sys.modules['serial'] = None
        try:
            self.assertFalse(module.pyserial_available())
            with self.assertRaises(RuntimeError):
                module.open_console('COM99')
        finally:
            if original is None:
                sys.modules.pop('serial', None)
            else:
                sys.modules['serial'] = original


    # -- round 3: live ADB loop harness -----------------------------------
    def make_collector(self, module, name='unit', argv=None):
        parser = module.build_parser()
        args = module.normalize(parser, parser.parse_args(argv or ['out']))
        out = self.tmp / f'{name}-{len(list(self.tmp.iterdir()))}'
        out.mkdir()
        return module.Collector(out, args, module.time.monotonic_ns), out

    def adb_loop_run(self, rounds, snapshot_codes=(), extra=(), console_each=True):
        """Drive LiveRun._adb_loop offline with fake ADB servers.

        No socket is opened and no adb process is started: `adb_devices`,
        `_snapshot` and `_start_streams` are replaced.  Every port of every
        round is recorded in `calls`.
        """
        module = load_module()
        parser = module.build_parser()
        args = module.normalize(parser, parser.parse_args(
            ['out', '--adb-port', '5037', '--adb-port', '5038',
             '--adb-interval', '0.01', *[str(item) for item in extra]]))
        out = self.tmp / f'adb-loop-{len(list(self.tmp.iterdir()))}'
        out.mkdir()
        collector = module.Collector(out, args, module.time.monotonic_ns)
        run = module.LiveRun(collector, args)
        calls = []
        per_port = {}
        snapshots = []
        streaks = []
        stream_starts = []
        codes = list(snapshot_codes)
        limit = 2 * len(rounds)

        def fake_adb_devices(port, timeout=0.25):
            calls.append(port)
            index = per_port.get(port, 0)
            per_port[port] = index + 1
            if len(calls) >= limit:
                collector.stop.set()
            if index < len(rounds):
                return rounds[index].get(str(port))
            return rounds[-1].get(str(port))

        def fake_snapshot(runner, port, serial):
            snapshots.append((port, serial))
            code = codes.pop(0) if codes else 0
            parsed = ({'uptime': 100.0 + len(snapshots), 'boot_id': 'bootA'}
                      if code == 0 else {})
            collector.note_snapshot({
                **collector.stamp(), 'adb_port': port, 'exit_code': code,
                'snapshot': 'stub', 'parsed': parsed})
            streaks.append(collector.adb_consecutive_failures)
            if console_each:
                collector.note_console(b'cdc line during the adb round\n')

        def fake_start_streams(runner):
            stream_starts.append((runner.attached_port, runner.attached_serial))

        original_devices = module.adb_devices
        original_snapshot = module.LiveRun._snapshot
        original_streams = module.LiveRun._start_streams
        module.adb_devices = fake_adb_devices
        module.LiveRun._snapshot = fake_snapshot
        module.LiveRun._start_streams = fake_start_streams
        try:
            run._adb_loop()
        finally:
            module.adb_devices = original_devices
            module.LiveRun._snapshot = original_snapshot
            module.LiveRun._start_streams = original_streams
        with contextlib.redirect_stdout(io.StringIO()):
            collector.finish('test')
        capture = Capture(out)
        capture.streaks = streaks
        capture.stream_starts = stream_starts
        return capture, calls, snapshots, collector

    # -- round 3: eight new regressions ----------------------------------
    def test_multi_port_empty_server_does_not_hide_the_device(self):
        """Review 1: every port is probed, not just the first that answers."""
        target = 'TB371FC-LINUX618-DIAG'
        rounds = [{'5037': [],
                   '5038': [{'serial': target, 'state': 'device'}]}] * 3
        capture, calls, snapshots, _ = self.adb_loop_run(rounds)
        self.assertEqual(calls[:2], [5037, 5038],
                         'the loop stopped at the first answering port')
        self.assertEqual(calls.count(5037), len(rounds))
        self.assertEqual(calls.count(5038), len(rounds))
        self.assertEqual(snapshots[0], (5038, target))
        visible = capture.first('adb_devices_visible')
        self.assertIsNotNone(visible)
        self.assertEqual(visible['adb_port'], 5038)
        counters = capture.batch['adb_counters']
        self.assertEqual(counters['probes'], len(rounds))
        self.assertEqual(counters['transport_visible_polls'], len(rounds))
        self.assertEqual(counters['snapshot_ok'], len(rounds))
        self.assertEqual(capture.batch['collector_crashes'], [])

    def test_exact_serial_wins_over_a_device_on_an_earlier_port(self):
        """Review 2: exact --adb-serial match; ambiguity attaches nothing."""
        target = 'TB371FC-LINUX618-DIAG'
        other = 'SOME-OTHER-DEVICE'
        rounds = [{'5037': [{'serial': other, 'state': 'device'}],
                   '5038': [{'serial': target, 'state': 'device'}]}] * 3
        capture, _, snapshots, _ = self.adb_loop_run(
            rounds, extra=['--adb-serial', target])
        self.assertEqual(snapshots[0], (5038, target))
        self.assertEqual({serial for _, serial in snapshots}, {target})
        self.assertEqual(capture.first('adb_devices_visible')['adb_port'], 5038)
        self.assertEqual(capture.count('adb_serial_not_found'), 0)

        ambiguous, calls, snapshots, _ = self.adb_loop_run(rounds, extra=['--adb-serial-auto'])
        self.assertEqual(snapshots, [],
                         'two online devices without --adb-serial must not attach')
        self.assertEqual(ambiguous.count('adb_device_ambiguous'), 1)
        self.assertEqual(ambiguous.count('adb_channel_unusable'), 1)
        self.assertEqual(ambiguous.count('adb_lost'), 0,
                         'an ambiguous bench was reported as a device loss')
        self.assertEqual(ambiguous.count('adb_devices_visible'), 0)
        counters = ambiguous.batch['adb_counters']
        self.assertEqual(counters['transport_visible_polls'], len(rounds))
        self.assertEqual(counters['snapshot_ok'] + counters['snapshot_fail'], 0)
        self.assertEqual(calls.count(5037), len(rounds))
        self.assertEqual(calls.count(5038), len(rounds))

        # The wanted serial is not on any port: report it, still no fake loss
        # before the device was ever seen.
        only_other = [{'5037': [{'serial': other, 'state': 'device'}],
                       '5038': None}] * 2
        missing, _, snapshots, _ = self.adb_loop_run(
            only_other, extra=['--adb-serial', target])
        self.assertEqual(snapshots, [])
        self.assertEqual(missing.count('adb_serial_not_found'), 1)
        self.assertEqual(missing.count('adb_lost'), 0)

    def test_three_shell_timeouts_trigger_a_stall(self):
        """Review 3/4/7: listed transport is not a working shell."""
        rounds = [{'5037': [{'serial': TARGET_SERIAL, 'state': 'device'}],
                   '5038': None}] * 7
        capture, _, snapshots, _ = self.adb_loop_run(
            rounds, snapshot_codes=[124, 124, 124, 0, 124, 0, 0])
        self.assertEqual(len(snapshots), len(rounds))
        stalls = capture.all('adb_snapshot_stalled')
        self.assertEqual(len(stalls), 1, 'the stall fired zero or several times')
        self.assertEqual(stalls[0]['consecutive'], 3)
        self.assertEqual(capture.first('adb_lost')['cause'], 'snapshot_stall')
        recovered = capture.first('adb_recovered')
        self.assertIsNotNone(recovered)
        self.assertEqual(recovered['cause'], 'snapshot_ok')
        counters = capture.batch['adb_counters']
        self.assertEqual(counters['snapshot_fail'], 4)
        self.assertEqual(counters['snapshot_ok'], 3)
        self.assertEqual(counters['stall_events'], 1)
        self.assertEqual(counters['snapshot_failure_streak'], 0)
        self.assertEqual(capture.streaks[:4], [1, 2, 3, 0],
                         'a listed transport cleared the failure streak')

    def test_snapshot_recovery_clears_the_failure_streak(self):
        """Review 5/6: only a completed snapshot resets the counter."""
        rounds = [{'5037': [{'serial': TARGET_SERIAL, 'state': 'device'}],
                   '5038': None}] * 4
        capture, _, snapshots, _ = self.adb_loop_run(
            rounds, snapshot_codes=[124, 124, 0, 0])
        self.assertEqual(len(snapshots), 4)
        self.assertEqual(capture.streaks, [1, 2, 0, 0])
        self.assertEqual(capture.count('adb_snapshot_stalled'), 0)
        counters = capture.batch['adb_counters']
        self.assertEqual(counters['snapshot_fail'], 2)
        self.assertEqual(counters['snapshot_ok'], 2)
        self.assertEqual(counters['snapshot_failure_streak'], 0)
        self.assertEqual(counters['stall_events'], 0)

    def test_com_enumeration_failure_is_not_a_disconnect(self):
        """Review 8/9: three-state serial_ports; None keeps the attachment."""
        module = load_module()
        collector, out = self.make_collector(module, 'cdc-enum')
        cdc = module.CdcState(collector)
        self.assertEqual(cdc.update(['COM7']), ('COM7', None))
        self.assertEqual(collector.console_port, 'COM7')
        self.assertEqual(cdc.update(None), (None, None))
        self.assertEqual(cdc.port, 'COM7', 'enumeration failure detached the port')
        self.assertEqual(cdc.attachments, 1)
        self.assertEqual(cdc.update(['COM7']), (None, None))
        self.assertEqual(cdc.attachments, 1)
        names = [record['event'] for record in read_jsonl(out / 'events.jsonl')]
        self.assertEqual(names.count('console_detached'), 0)
        self.assertEqual(names.count('console_enum_failed'), 1)
        self.assertEqual(cdc.update([]), (None, 'COM7'))
        self.assertIsNone(cdc.port)

        # serial_ports: list / valid empty list / None, in that order.
        fake_serial = types.ModuleType('serial')
        fake_tools = types.ModuleType('serial.tools')
        fake_list = types.ModuleType('serial.tools.list_ports')
        fake_tools.list_ports = fake_list
        fake_serial.tools = fake_tools
        fake_winreg = types.ModuleType('winreg')
        fake_winreg.HKEY_LOCAL_MACHINE = 0
        saved = {name: sys.modules.get(name) for name in
                 ('serial', 'serial.tools', 'serial.tools.list_ports', 'winreg')}
        original_pyserial = module.pyserial_module
        try:
            sys.modules['serial'] = fake_serial
            sys.modules['serial.tools'] = fake_tools
            sys.modules['serial.tools.list_ports'] = fake_list
            sys.modules['winreg'] = fake_winreg
            module.pyserial_module = lambda: fake_serial

            fake_list.comports = lambda: [types.SimpleNamespace(
                vid=0x1D6B, pid=0x0106, device='COM7')]
            self.assertEqual(module.serial_ports(), ['COM7'])

            fake_list.comports = lambda: []
            self.assertEqual(module.serial_ports(), [],
                             'a working enumeration with no tablet port is []')

            def enumeration_failed():
                raise OSError('SetupAPI failed')
            fake_list.comports = enumeration_failed

            def registry_unavailable(*args, **kwargs):
                raise OSError('registry unavailable')
            fake_winreg.OpenKey = registry_unavailable
            self.assertIsNone(module.serial_ports(),
                              'a failed enumeration must not look like []')

            def registry_missing(*args, **kwargs):
                raise FileNotFoundError('identity not present')
            fake_winreg.OpenKey = registry_missing
            self.assertEqual(module.serial_ports(), [],
                             'an absent USB identity is a valid empty list')
        finally:
            module.pyserial_module = original_pyserial
            for name, value in saved.items():
                if value is None:
                    sys.modules.pop(name, None)
                else:
                    sys.modules[name] = value

    def test_com_number_change_after_an_enumeration_blip(self):
        """Review 9/10: a blip adds no detach; COM7 -> COM9 still follows."""
        module = load_module()
        collector, out = self.make_collector(module, 'cdc-move')
        cdc = module.CdcState(collector)
        cdc.update(['COM7'])
        collector.note_console(b'on COM7\n', port='COM7')
        cdc.update(None)
        cdc.update(['COM9'])
        collector.note_console(b'on COM9\n', port='COM9')
        events = read_jsonl(out / 'events.jsonl')
        detaches = [record for record in events
                    if record['event'] == 'console_detached']
        self.assertEqual(len(detaches), 1, 'the blip or the move detached twice')
        self.assertEqual(detaches[0]['port'], 'COM7')
        self.assertEqual(detaches[0]['reason'], 'port_vanished')
        attaches = [record for record in events
                    if record['event'] == 'console_attached']
        self.assertEqual([record['port'] for record in attaches],
                         ['COM7', 'COM9'])
        self.assertEqual(attaches[1]['rebound_from'], 'COM7')
        chunks = read_jsonl(out / 'console-chunks.jsonl')
        self.assertEqual([chunk['port'] for chunk in chunks], ['COM7', 'COM9'])
        self.assertEqual((out / 'console-cdc.txt').read_bytes(),
                         b'on COM7\non COM9\n')

    def test_real_disconnect_then_reenumeration(self):
        """A real USB disconnect, R108 re-enumeration and a new Android boot."""
        capture = self.simulate('t11-disconnect-reenumerate.json',
                                '--seconds', 120, '--post-loss-seconds', 30)
        self.assertEqual(capture.count('usb_absent'), 2)
        self.assertEqual(capture.count('usb_reappeared'), 2)
        classes = {record['usb_class'] for record in capture.all('usb_class_changed')}
        self.assertEqual(classes, {'android_usb', 'r108_stage1'})
        detach = capture.first('console_detached')
        self.assertEqual(detach['port'], 'COM7')
        attaches = capture.all('console_attached')
        self.assertEqual([record['port'] for record in attaches], ['COM7', 'COM9'])
        self.assertEqual({chunk['port'] for chunk in capture.chunks},
                         {'COM7', 'COM9'})
        self.assertIn(b'before reset', capture.console)
        self.assertIn(b'after re-enumeration on COM9', capture.console)
        self.assertEqual(len(capture.boots), 2)
        for boot in capture.boots:
            self.assertAlmostEqual(boot['slope'], 1.0, 6)
        lost = capture.first('adb_lost')
        self.assertEqual(lost['cause'], 'device_absent')
        self.assertEqual(capture.timeline['adb_lost']['boot_id'], 'bootA')
        self.assertEqual(capture.timeline['console_last_output']['boot_id'],
                         'bootB')
        self.assertEqual(capture.count('adb_recovered'), 1)
        self.assertAlmostEqual(capture.derived['adb_lost_uptime_s'], 140.0, 2)
        self.assertAlmostEqual(
            capture.derived['usb_absence_detected_uptime_s'], 140.0, 2)
        self.assertAlmostEqual(capture.derived['unlogged_window_s'], 10.0, 2)
        self.assertFalse(capture.batch['deadline']['extended'])
        self.assertEqual(capture.reason(), 'duration_elapsed')

    def test_cdc_keeps_writing_while_the_adb_shell_is_stalled(self):
        """Review 5/10: the CDC follower is independent of the shell."""
        rounds = [{'5037': [{'serial': TARGET_SERIAL, 'state': 'device'}],
                   '5038': None}] * 5
        capture, _, _, _ = self.adb_loop_run(
            rounds, snapshot_codes=[124, 124, 124, 0, 0])
        stall = capture.first('adb_snapshot_stalled')
        self.assertIsNotNone(stall)
        after = [chunk for chunk in capture.chunks
                 if chunk['host_monotonic_ns'] > stall['host_monotonic_ns']]
        self.assertGreaterEqual(len(after), 1,
                                'no CDC chunk was written after the stall')
        self.assertGreater(len(capture.console), 0)
        self.assertEqual(capture.count('console_detached'), 0)
        self.assertEqual(capture.count('console_enum_failed'), 0)


    def test_handshake_writes_the_trigger_exactly_once(self):
        """Round 3.5: both markers -> one trigger write, console never reopened."""
        capture = self.simulate('t12-handshake-ok.json', '--seconds', 60,
                                '--handshake')
        self.assertEqual(capture.count('handshake_armed'), 1)
        markers = capture.all('handshake_marker_seen')
        self.assertEqual([record['marker'] for record in markers],
                         ['cpu', 'ready'])
        sent = capture.all('handshake_sent')
        self.assertEqual(len(sent), 1, 'the trigger was written zero or twice')
        self.assertEqual(sent[0]['trigger'], 'TB371FC-LINUX618')
        self.assertEqual(sent[0]['bytes'], len(b'TB371FC-LINUX618\n'))
        self.assertTrue(sent[0]['cpu_marker_before_ready'])
        self.assertGreaterEqual(sent[0]['after_arm_s'], 9.0)
        self.assertLessEqual(sent[0]['after_arm_s'], 20.0)
        self.assertEqual(capture.handshake_writes, b'TB371FC-LINUX618\n')
        self.assertEqual(capture.count('handshake_timeout'), 0)
        self.assertEqual(capture.count('handshake_incomplete'), 0)
        self.assertIn(b'post-trigger kernel log line', capture.console)
        self.assertEqual(capture.count('console_attached'), 1)
        self.assertEqual(capture.count('console_detached'), 0)
        self.assertTrue(capture.batch['handshake']['sent'])
        self.assertTrue(capture.batch['handshake']['ready_seen'])

        # Without the flag nothing is written and no handshake event appears.
        plain = self.simulate('t12-handshake-ok.json', '--seconds', 60,
                              name='no-handshake')
        self.assertEqual(plain.count('handshake_sent'), 0)
        self.assertEqual(plain.count('handshake_marker_seen'), 0)
        self.assertEqual(plain.handshake_writes, b'')
        self.assertFalse(plain.batch['handshake']['enabled'])
        self.assertEqual(plain.console, capture.console,
                         'the console capture itself must not depend on --handshake')

    def test_handshake_timeout_writes_nothing(self):
        """Round 3.5: one marker only -> no write, timeout reported, exit 3."""
        capture = self.simulate('t13-handshake-timeout.json', '--seconds', 90,
                                '--handshake', expect_rc=3)
        self.assertEqual(capture.count('handshake_sent'), 0)
        self.assertEqual(capture.handshake_writes, b'')
        timeouts = capture.all('handshake_timeout')
        self.assertEqual(len(timeouts), 1)
        self.assertEqual(timeouts[0]['missing'], ['ready'])
        self.assertEqual(timeouts[0]['cpu_marker'], 'online CPUs: 0')
        self.assertFalse(timeouts[0]['ready_seen'])
        self.assertAlmostEqual(timeouts[0]['waited_s'], 75.0, 1)
        self.assertFalse(capture.batch['handshake']['sent'])
        self.assertTrue(capture.batch['handshake']['timed_out'])
        self.assertIn(b'no ready line yet', capture.console)
        self.assertEqual(capture.reason(), 'duration_elapsed')


    # -- round 3.6: port discovery, PnP fallback, duration ----------------
    def test_port_5037_locks_the_target(self):
        rounds = [{'5037': [{'serial': TARGET_SERIAL, 'state': 'device'}],
                   '5038': None}] * 2
        capture, calls, snapshots, _ = self.adb_loop_run(rounds)
        locked = capture.first('adb_port_locked')
        self.assertIsNotNone(locked)
        self.assertEqual(locked['adb_port'], 5037)
        self.assertEqual(snapshots[0], (5037, TARGET_SERIAL))
        self.assertEqual({port for port, _ in snapshots}, {5037})

    def test_port_5038_locks_the_target(self):
        rounds = [{'5037': [], '5038': [{'serial': TARGET_SERIAL,
                                         'state': 'device'}]}] * 2
        capture, calls, snapshots, _ = self.adb_loop_run(rounds)
        self.assertEqual(calls[:2], [5037, 5038],
                         'port 5037 answered empty and probing stopped early')
        locked = capture.first('adb_port_locked')
        self.assertEqual(locked['adb_port'], 5038)
        self.assertEqual(snapshots[0], (5038, TARGET_SERIAL))
        self.assertEqual({port for port, _ in snapshots}, {5038})

    def test_both_ports_lock_the_serial_not_the_number(self):
        # 5037 has another device, 5038 has ours: the serial decides.
        mixed = [{'5037': [{'serial': 'SOME-OTHER-DEVICE', 'state': 'device'}],
                  '5038': [{'serial': TARGET_SERIAL, 'state': 'device'}]}] * 2
        capture, _, snapshots, _ = self.adb_loop_run(mixed)
        self.assertEqual(snapshots[0], (5038, TARGET_SERIAL))
        self.assertEqual({port for port, _ in snapshots}, {5038})
        self.assertNotIn('SOME-OTHER-DEVICE', [serial for _, serial in snapshots])

        # Both ports have our device: read the first probed port and stay there.
        both = [{'5037': [{'serial': TARGET_SERIAL, 'state': 'device'}],
                 '5038': [{'serial': TARGET_SERIAL, 'state': 'device'}]}] * 2
        capture, calls, snapshots, _ = self.adb_loop_run(both)
        self.assertEqual(snapshots[0], (5037, TARGET_SERIAL))
        self.assertEqual({port for port, _ in snapshots}, {5037})
        self.assertEqual(capture.count('adb_port_locked'), 1,
                         'the port was re-locked')
        self.assertEqual(capture.first('adb_port_locked')['adb_port'], 5037)

    def test_pnputil_failure_falls_back_to_pnp(self):
        module = load_module()
        collector, out = self.make_collector(
            module, 'usb-fallback',
            argv=['out', '--usb-interval', '0.01',
                  '--usb-pnp-interval', '0.01'])
        calls = {'pnputil': 0, 'pnp': 0}
        android = 'USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG'

        def fake_pnputil():
            calls['pnputil'] += 1
            return None

        def fake_pnp():
            calls['pnp'] += 1
            if calls['pnp'] >= 2:
                collector.stop.set()
            return [android]

        original_pnputil = module.pnputil_inventory
        original_pnp = module.pnp_inventory
        module.pnputil_inventory = fake_pnputil
        module.pnp_inventory = fake_pnp
        try:
            module.LiveRun(collector, collector.args).usb_loop()
        finally:
            module.pnputil_inventory = original_pnputil
            module.pnp_inventory = original_pnp
        with contextlib.redirect_stdout(io.StringIO()):
            collector.finish('test')
        capture = Capture(out)
        switched = capture.first('usb_backend_switched')
        self.assertIsNotNone(switched, 'no fallback to the PnP backend')
        self.assertEqual(switched['from_backend'], 'pnputil')
        self.assertEqual(switched['to_backend'], 'pnp')
        self.assertEqual(capture.count('usb_sample_failed'), 1)
        self.assertEqual(capture.count('usb_sample_recovered'), 1)
        self.assertEqual(capture.count('usb_absent'), 0,
                         'the fallback produced a fake USB disconnect')
        self.assertTrue(collector.usb_present)
        failed = [item for item in capture.usb if item.get('sample_failed')]
        self.assertEqual(len(failed), 2,
                         'the third failure is consumed by the switch itself')
        valid = [item for item in capture.usb if not item.get('sample_failed')]
        self.assertGreaterEqual(len(valid), 1)
        self.assertEqual(valid[0]['backend'], 'pnp')
        self.assertEqual(capture.batch['channels']['usb']['backend'], 'pnp')
        self.assertEqual(capture.batch['channels']['usb']['failed_samples'], 2)

    def test_deadline_extends_while_the_device_is_running(self):
        capture = self.simulate('t14-extend-while-running.json',
                                '--seconds', 100, '--extend-seconds', 60,
                                '--post-loss-seconds', 120)
        extended = capture.all('capture_extended')
        self.assertEqual(len(extended), 1)
        self.assertEqual(extended[0]['extension_s'], 60.0)
        self.assertEqual(extended[0]['new_stop_utc'],
                         capture.expected_utc(160.0))
        self.assertTrue(capture.batch['deadline']['extended'])
        self.assertEqual(capture.finished_utc(), capture.expected_utc(155.0))
        self.assertEqual(len(capture.boots), 1)
        self.assertEqual(capture.boots[0]['samples'], 3,
                         'the run did not continue past the first deadline')

        # With extension off the same transcript stops at the planned deadline.
        plain = self.simulate('t14-extend-while-running.json', 
                              '--seconds', 100, '--extend-seconds', 0,
                              name='no-extend')
        self.assertEqual(plain.count('capture_extended'), 0)
        self.assertEqual(plain.reason(), 'duration_elapsed')
        self.assertEqual(plain.finished_utc(), plain.expected_utc(100.0))
        self.assertEqual(plain.boots[0]['samples'], 1)

    def test_pnputil_localised_output_still_parses(self):
        """test-080: a localised Instance ID label made every pnputil sample fail."""
        module = load_module()

        class Result:
            returncode = 0
            stderr = b''
            # GBK-ish label bytes that are not valid UTF-8, then a real token.
            stdout = (b'\xc0\xfd\xc0\xfd ID: '
                      b'USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG\n')

        original = module.subprocess.run
        module.subprocess.run = lambda *a, **k: Result()
        try:
            self.assertEqual(
                module.pnputil_inventory(),
                ['USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG'])
        finally:
            module.subprocess.run = original

    def test_pnp_query_failure_reports_the_real_error(self):
        module = load_module()

        class Result:
            def __init__(self, out):
                self.returncode = 0
                self.stdout = out
                self.stderr = b''

        original = module.subprocess.run
        try:
            module.subprocess.run = lambda *a, **k: Result(
                b'__PSE_ERROR__ The RPC server is unavailable\n')
            self.assertIsNone(module.pnp_inventory())
            self.assertIn('RPC server is unavailable', module.LAST_PNP_ERROR)

            module.subprocess.run = lambda *a, **k: Result(
                b'USB\\VID_18D1&PID_D00D\\HA1W0JA3\n__PSE_END__\n')
            self.assertEqual(module.pnp_inventory(),
                             ['USB\\VID_18D1&PID_D00D\\HA1W0JA3'])
            self.assertEqual(module.LAST_PNP_ERROR, '')
        finally:
            module.subprocess.run = original


if __name__ == '__main__':
    unittest.main(verbosity=2)
