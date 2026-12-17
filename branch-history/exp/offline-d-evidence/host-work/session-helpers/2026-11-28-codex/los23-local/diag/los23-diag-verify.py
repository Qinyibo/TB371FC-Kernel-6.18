#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Check a captured Stage-2 console log for diagnostic-beacon coverage.

The beacon (``los23-diag-beacon.sh``) writes one short line per tick.  This
tool answers the only questions that matter after a reset:

  * which sections are present, and how often;
  * the largest gap per section (did the beacon stop before the reset?);
  * the last line of every section (the device's last words);
  * the byte rate, to prove the beacon is not a log flood;
  * whether the capture ends with a watchdog ``left=0`` or a USB change.

It reads a plain text capture (``console-cdc.txt`` from the collector, or any
file saved from the CDC port).  No device access, no ADB.

Usage:
  python los23-diag-verify.py console-cdc.txt [--section BEACON ...]
  python los23-diag-verify.py --self-test
"""

import argparse
import re
import sys
from datetime import datetime

LINE = re.compile(r'^(?P<tag>BEACON|WDT|PROC|USB|GFX|AUTOCONFIG|DIAG_READY|DIAG_STOP)\b')
UPTIME = re.compile(r'\bup=(?P<up>[0-9]+(?:\.[0-9]+)?)')

# Expected period per section, seconds.  The default warning threshold is 2x.
PERIODS = {'BEACON': 5, 'WDT': 5, 'PROC': 10, 'USB': 10, 'GFX': 15,
           'AUTOCONFIG': 60}


def parse_lines(text):
    """Return [(tag, uptime_or_None, raw_line)] for every beacon line."""
    records = []
    for raw in text.replace('\r', '').splitlines():
        match = LINE.match(raw.strip())
        if not match:
            continue
        up = UPTIME.search(raw)
        records.append((match.group('tag'),
                        float(up.group('up')) if up else None,
                        raw.strip()))
    return records


def summarise(records, sections, expect_gap=None):
    report = {'sections': {}, 'total_lines': len(records)}
    for tag in sections:
        limit = expect_gap if expect_gap is not None else 2 * PERIODS.get(tag, 15)
        rows = [row for row in records if row[0] == tag]
        entry = {'count': len(rows), 'first_up': None, 'last_up': None,
                 'max_gap_s': None, 'last_line': None}
        if rows:
            entry['first_up'] = rows[0][1]
            entry['last_up'] = rows[-1][1]
            entry['last_line'] = rows[-1][2]
            stamps = [row[1] for row in rows if row[1] is not None]
            gaps = [round(b - a, 1) for a, b in zip(stamps, stamps[1:])]
            entry['max_gap_s'] = max(gaps) if gaps else None
            if entry['max_gap_s'] is not None and \
                    entry['max_gap_s'] > limit:
                entry.setdefault('warnings', []).append(
                    'gap %s s > %s s (expected every %s s)'
                    % (entry['max_gap_s'], limit, PERIODS.get(tag, 15)))
        report['sections'][tag] = entry
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('log', nargs='?')
    parser.add_argument('--section', action='append',
                        choices=['BEACON', 'WDT', 'PROC', 'USB', 'GFX',
                                 'AUTOCONFIG'],
                        help='section to check (default: all)')
    parser.add_argument('--expect-gap', type=float, default=None,
                        help='largest acceptable gap inside any section, in '
                             'seconds of device uptime (default: 2x the '
                             'section period)')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.log:
        parser.error('log file is required unless --self-test is used')
    text = open(args.log, encoding='utf-8', errors='replace').read()
    records = parse_lines(text)
    sections = args.section or ['BEACON', 'WDT', 'PROC', 'USB', 'GFX',
                                'AUTOCONFIG']
    report = summarise(records, sections, args.expect_gap)
    if not records:
        print('no beacon lines found')
        return 1
    span = None
    stamps = [row[1] for row in records if row[1] is not None]
    if stamps:
        span = max(stamps) - min(stamps)
    print(f'beacon lines : {report["total_lines"]}')
    print(f'uptime span  : {span} s' if span is not None else 'uptime span  : unknown')
    print(f'bytes        : {len(text.encode("utf-8"))}')
    if span:
        print(f'byte rate    : {len(text.encode("utf-8")) / span:.1f} B/s '
              f'of device uptime')
    for tag, entry in report['sections'].items():
        print(f'{tag:10s} count={entry["count"]:<5d} '
              f'first={entry["first_up"]} last={entry["last_up"]} '
              f'max_gap={entry["max_gap_s"]}')
        for warning in entry.get('warnings', []):
            print(f'           WARNING {warning}')
        if entry['last_line']:
            print(f'           last: {entry["last_line"]}')
    missing = [tag for tag, entry in report['sections'].items()
               if entry['count'] == 0]
    if missing:
        print(f'MISSING sections: {", ".join(missing)}')
        return 1
    return 0


def self_test():
    sample = '\n'.join([
        'DIAG_READY pid=42 up=3 boot=deadbeef console=/dev/ttyGS0 heartbeat=5s',
        'BEACON seq=1 up=3 boot=deadbeef',
        'WDT up=3 state=active timeout=30 pre=15 left=27 pings=10 delta=0',
        'BEACON seq=2 up=8 boot=deadbeef',
        'WDT up=8 state=active timeout=30 pre=15 left=22 pings=12 delta=2',
        'PROC up=8 zygote=900 zygote32=901 system_server=902 surfaceflinger=903',
        'USB up=8 udc=configured gadget_udc=a600000.usb funcs=acm.usb0,ffs.adb, ffs_ready=1 usb_state=adb adb_prop=1',
        'BEACON seq=3 up=13 boot=deadbeef',
        'WDT up=13 state=active timeout=30 pre=15 left=17 pings=12 delta=0',
        'GFX up=13 allocator=found composer=found sf=found drm=card0,',
        'AUTOCONFIG total=7 ok=5 fail=2 items=allocator=0,mapper=0,mesa=0,composer=0,minigbm=0,audio=1,lights=1',
        'BEACON seq=4 up=18 boot=deadbeef',
        'WDT up=18 state=active timeout=30 pre=15 left=0 pings=12 delta=0',
    ]) + '\n'
    records = parse_lines(sample)
    sections = ['BEACON', 'WDT', 'PROC', 'USB', 'GFX', 'AUTOCONFIG']
    report = summarise(records, sections)
    problems = []
    if report['sections']['BEACON']['count'] != 4:
        problems.append('BEACON count')
    if report['sections']['WDT']['last_up'] != 18.0:
        problems.append('WDT last uptime')
    if 'left=0' not in (report['sections']['WDT']['last_line'] or ''):
        problems.append('last WDT line does not show timeleft=0')
    if report['sections']['AUTOCONFIG']['count'] != 1:
        problems.append('AUTOCONFIG count')
    if report['sections']['BEACON']['max_gap_s'] != 5.0:
        problems.append('BEACON max gap')
    for tag in sections:
        if report['sections'][tag]['count'] == 0:
            problems.append(f'{tag} missing')
    if problems:
        print('SELF-TEST FAILED')
        for problem in problems:
            print(f'  - {problem}')
        return 1
    print('SELF-TEST PASSED (6 sections parsed, 4 heartbeats, '
          'watchdog timeleft=0 as the last line, max gap 5 s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
