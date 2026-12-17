#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Generate the synthetic regression transcripts for the D-P1 collector.

Every file written here is *synthetic*: it encodes a required scenario from the
2026-11-30 review, not device data.  The one real transcript,
``los23-evidence-076-pretimeout-replay.json``, lives next to the collector and
is never generated or rewritten by this script.

Run:  python make-transcripts.py [--out DIR]
"""

import argparse
import json
from pathlib import Path

ANDROID = 'USB\\VID_1D6B&PID_0106\\TB371FC-LINUX618-DIAG'
R108 = 'USB\\VID_1D6B&PID_0104\\TB371FC-R108-STAGE1'
FASTBOOT = 'USB\\VID_18D1&PID_D00D\\TB371FC-FASTBOOT'
T0 = '2026-11-30T00:00:00.000+00:00'


def step(t, usb=None, com=None, adb=None, **extra):
    item = {'t': t}
    if usb is not None:
        item['usb'] = usb
    if com is not None:
        item['com'] = com
    if adb is not None:
        item['adb'] = adb
    item.update(extra)
    return item


def scenario(name, note, steps):
    return {
        'name': name,
        'kind': 'synthetic',
        'note': note,
        't0_utc': T0,
        'steps': steps,
    }


SCENARIOS = {
    # 1. ADB missing at start is not a loss; it appears 70 s in.
    't01-adb-late.json': scenario(
        'start without ADB, Android ADB appears at 70 s',
        'Synthetic. Exercises review item 4: absence before the first sighting '
        'must not be reported as a device loss and must not arm --post-loss.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=False),
            step(10.0, usb=[ANDROID], com=['COM7'], adb=False),
            step(30.0, usb=[ANDROID], com=['COM7'], adb=False),
            step(69.0, usb=[ANDROID], com=['COM7'], adb=False),
            step(70.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=180.0, boot_id='bootA', rtc=1767945355),
            step(72.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=182.0, boot_id='bootA', rtc=1767945357),
            step(80.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=190.0, boot_id='bootA', rtc=1767945365),
            step(95.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=205.0, boot_id='bootA', rtc=1767945380),
        ]),
    # 2. ADB dies at 253.5 s, CDC keeps producing bytes.
    't02-adb-loss-cdc-continues.json': scenario(
        'ADB lost at 253.5 s, CDC console keeps writing',
        'Synthetic. Exercises review item 5: after ADB loss the CDC collector '
        'must keep running and the run must be extended, not stopped.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA', rtc=1767945275),
            step(100.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=200.0, boot_id='bootA', rtc=1767945375),
            step(200.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=300.0, boot_id='bootA', rtc=1767945475),
            step(250.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=350.0, boot_id='bootA', rtc=1767945525),
            step(253.5, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=353.5, boot_id='bootA', rtc=1767945528),
            step(254.0, usb=[ANDROID], com=['COM7'], adb=False,
                 kmsg='11,1,353708041,-;last kernel line before the silence\n',
                 console='console still alive after adb loss\n'),
            step(260.0, usb=[ANDROID], com=['COM7'], adb=False,
                 console='wdt_bark irq=132\n'),
            step(270.0, usb=[ANDROID], com=['COM7'], adb=False,
                 console='phase 600 still running\n'),
            step(290.0, usb=[ANDROID], com=['COM7'], adb=False,
                 console='still here at 290\n'),
            step(299.0, usb=[ANDROID], com=['COM7'], adb=False),
            step(310.0, usb=[ANDROID], com=['COM7'], adb=False,
                 console='late byte after the planned deadline\n'),
            step(320.0, usb=[ANDROID], com=['COM7'], adb=False),
        ]),
    # 3. CDC port disappears at 288 s while ADB is healthy.
    't03-cdc-gone-288.json': scenario(
        'CDC console port vanishes at 288 s, ADB stays healthy',
        'Synthetic. Exercises review item 8: a CDC port that disappears must be '
        'detached exactly once and must not be confused with a USB disconnect.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA'),
            step(200.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=300.0, boot_id='bootA'),
            step(285.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=385.0, boot_id='bootA',
                 console='last console byte before detach\n'),
            step(288.0, usb=[ANDROID], com=[], adb=True,
                 uptime=388.0, boot_id='bootA'),
            step(290.0, usb=[ANDROID], com=[], adb=True,
                 uptime=390.0, boot_id='bootA'),
            step(299.0, usb=[ANDROID], com=[], adb=True,
                 uptime=399.0, boot_id='bootA'),
            step(310.0, usb=[ANDROID], com=[], adb=True,
                 uptime=410.0, boot_id='bootA'),
        ]),
    # 4. R108 stage-1 and Fastboot are their own USB classes.
    't04-r108-renumeration.json': scenario(
        'Android -> R108 stage-1 -> Fastboot -> Android re-enumeration',
        'Synthetic. Exercises review item 7: Android USB, R108 stage-1 and '
        'Fastboot USB states are recorded separately.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA'),
            step(20.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=120.0, boot_id='bootA'),
            step(21.0, usb=[], com=[], adb=False),
            step(30.0, usb=[R108], com=[], adb=False),
            step(40.0, usb=[], com=[], adb=False),
            step(45.0, usb=[FASTBOOT], com=[], adb=False),
            step(60.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=2.0, boot_id='bootB'),
            step(65.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=7.0, boot_id='bootB'),
        ]),
    # 5. pnputil fails transiently: never an empty device list.
    't05-pnputil-failure.json': scenario(
        'pnputil fails for three samples while the tablet is still connected',
        'Synthetic. Exercises review item 6: a failed pnputil call is not an '
        'empty device list and must not produce a physical disconnect.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA'),
            step(5.0, usb_failed=True, com=['COM7']),
            step(5.2, usb_failed=True, com=['COM7']),
            step(5.4, usb_failed=True, com=['COM7']),
            step(6.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=106.0, boot_id='bootA'),
            step(7.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=107.0, boot_id='bootA'),
            step(10.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=110.0, boot_id='bootA'),
        ]),
    # 6. Brief USB disconnect, then reconnection.
    't06-usb-brief-blip.json': scenario(
        'USB disappears for 0.4 s and comes back',
        'Synthetic. Exercises review item 6 from the other side: a real, valid '
        'transition is still reported, and a short loss does not shorten the run.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA'),
            step(5.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=105.0, boot_id='bootA', console='before the blip\n'),
            step(10.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=110.0, boot_id='bootA'),
            step(10.4, usb=[], com=[], adb=False),
            step(10.8, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=111.0, boot_id='bootA',
                 console='after the reconnect\n'),
            step(19.5, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=119.5, boot_id='bootA'),
            step(25.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=125.0, boot_id='bootA'),
        ]),
    # 7. COM number changes.
    't07-com-number-change.json': scenario(
        'CDC console moves from COM7 to COM9',
        'Synthetic. Exercises review item 8: dynamic discovery, detach and '
        'reopen across a different COM number.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA', console='on COM7\n'),
            step(6.0, usb=[ANDROID], com=['COM9'], adb=True,
                 uptime=106.0, boot_id='bootA', console='on COM9\n'),
            step(12.0, usb=[ANDROID], com=['COM9'], adb=True,
                 uptime=112.0, boot_id='bootA', console='still on COM9\n'),
            step(20.0, usb=[ANDROID], com=['COM9'], adb=True,
                 uptime=120.0, boot_id='bootA'),
        ]),
    # 8. Planned duration reached, nothing wrong.
    't08-planned-duration.json': scenario(
        'normal capture: the planned duration is reached',
        'Synthetic. Exercises review item 3: --seconds is really enforced by the '
        'main loop, and no loss is invented.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA'),
            step(30.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=130.0, boot_id='bootA', console='halfway\n'),
            step(59.5, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=159.5, boot_id='bootA'),
            step(61.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=161.0, boot_id='bootA', console='must not be captured\n'),
            step(120.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=220.0, boot_id='bootA'),
        ]),
    # 9. A late loss extends the run; an early loss never shortens it.
    't09-post-loss-window.json': scenario(
        'device loss after the planned window extends the capture',
        'Synthetic. Exercises review item 3: --post-loss-seconds extends the run '
        'after a loss and never cuts a longer planned capture short.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA'),
            step(10.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=110.0, boot_id='bootA'),
            step(20.0, usb=[], com=[], adb=False),
            step(64.5, usb=[R108], com=[], adb=False),
            step(66.0, usb=[R108], com=[], adb=False),
        ]),
    # 10. Two kernel boots are fitted separately.
    't10-two-boots.json': scenario(
        'two kernel boots: uptime is fitted again after re-enumeration',
        'Synthetic. Exercises review item 10: the timebase fits each boot_id '
        'separately and attributes events to the boot they happened in.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA', rtc=1767945355),
            step(5.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=105.0, boot_id='bootA', rtc=1767945360),
            step(10.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=110.0, boot_id='bootA', rtc=1767945365),
            step(12.0, usb=[ANDROID], com=['COM7'], adb=False,
                 kmsg='11,1,112000000,-;last line of boot A\n'),
            step(20.0, usb=[], com=[], adb=False),
            step(30.0, usb=[R108], com=[], adb=False),
            step(40.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=2.0, boot_id='bootB', rtc=1767945500,
                 kmsg='11,1,2000000,-;first line of boot B\n'),
            step(45.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=7.0, boot_id='bootB', rtc=1767945505),
        ]),
    # 11. Real disconnect, R108 re-enumeration, Android comes back on COM9.
    't11-disconnect-reenumerate.json': scenario(
        'real USB disconnect, R108 re-enumeration, new Android boot on COM9',
        'Synthetic. Exercises the full disconnect -> re-enumeration path across '
        'USB, CDC and ADB, with a new COM number and a new kernel boot.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA', rtc=1767945355),
            step(30.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=130.0, boot_id='bootA', rtc=1767945385,
                 console='before reset\n'),
            step(40.0, usb=[], com=[], adb=False),
            step(56.0, usb=[R108], com=[], adb=False),
            step(70.0, usb=[], com=[], adb=False),
            step(75.0, usb=[ANDROID], com=['COM9'], adb=True,
                 uptime=2.0, boot_id='bootB', rtc=1767945430,
                 console='after re-enumeration on COM9\n'),
            step(80.0, usb=[ANDROID], com=['COM9'], adb=True,
                 uptime=7.0, boot_id='bootB', rtc=1767945435),
            step(95.0, usb=[ANDROID], com=['COM9'], adb=True,
                 uptime=22.0, boot_id='bootB', rtc=1767945450),
            step(125.0, usb=[ANDROID], com=['COM9'], adb=True,
                 uptime=52.0, boot_id='bootB', rtc=1767945480),
        ]),
    # 12. R108 handshake: both markers, trigger written once, console keeps going.
    't12-handshake-ok.json': scenario(
        'R108 handshake completes: both markers, one trigger write',
        'Synthetic. Exercises --handshake: online CPUs marker, then the handoff '
        'ready marker split across two reads, then the trigger. The console must '
        'keep being captured after the write.',
        [
            step(0.0, usb=[R108], com=['COM7'], adb=False),
            step(5.0, usb=[R108], com=['COM7'], adb=False,
                 console='[5.0] stage-1 console up\n'),
            step(6.0, usb=[R108], com=['COM7'], adb=False,
                 console='online CPUs: 0\n'),
            step(7.0, usb=[R108], com=['COM7'], adb=False,
                 console='6.18 handoff ready: waiting for one host '),
            step(7.5, usb=[R108], com=['COM7'], adb=False, console='trigger\n'),
            step(9.0, usb=[R108], com=['COM7'], adb=False,
                 console='6.18 handoff armed: kernel shutdown without explicit '
                         'UDC unbind\n'),
            step(30.0, usb=[R108], com=['COM7'], adb=False,
                 console='post-trigger kernel log line\n'),
        ]),
    # 13. R108 handshake: only one marker, so nothing may be written.
    't13-handshake-timeout.json': scenario(
        'R108 handshake times out with only the CPU marker',
        'Synthetic. Exercises --handshake timeout: the ready marker never '
        'arrives, so no trigger may be written and the run must report it.',
        [
            step(0.0, usb=[R108], com=['COM7'], adb=False),
            step(5.0, usb=[R108], com=['COM7'], adb=False,
                 console='online CPUs: 0\n'),
            step(20.0, usb=[R108], com=['COM7'], adb=False,
                 console='still booting\n'),
            step(75.0, usb=[R108], com=['COM7'], adb=False,
                 console='no ready line yet\n'),
            step(90.0, usb=[R108], com=['COM7'], adb=False,
                 console='window long gone\n'),
        ]),
    # 14. The deadline is reached while the tablet is still running.
    't14-extend-while-running.json': scenario(
        'deadline reached while the tablet is still running',
        'Synthetic. Exercises --extend-seconds: the first deadline is crossed '
        'with the device alive, so the capture must continue and only stop at '
        'the extended deadline.',
        [
            step(0.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=100.0, boot_id='bootA'),
            step(100.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=200.0, boot_id='bootA', console='still running\n'),
            step(155.0, usb=[ANDROID], com=['COM7'], adb=True,
                 uptime=255.0, boot_id='bootA'),
        ]),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path,
                        default=Path(__file__).with_name('transcripts'))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, payload in SCENARIOS.items():
        path = args.out / name
        path.write_text(json.dumps(payload, indent=1) + '\n', encoding='utf-8')
        print(f'wrote {path}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
