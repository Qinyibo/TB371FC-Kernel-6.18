#!/usr/bin/env python3
"""Read only Slate probe results + Perfetto frequency export, never a device."""
from pathlib import Path
import re
import sys


def opp(current, busy, total, up, delta):
    """simple_ondemand on the two RC3 OPPs, no external min/max limits."""
    if not total or not current or busy * 100 > total * up:
        return 300000000
    if busy * 100 > total * (up - delta):
        return current
    target = (busy * current // total) * 100 // (up - delta // 2)
    return 37500000 if target <= 37500000 else 300000000


def report(folder, disk):
    lines = (folder / 'results').read_text().splitlines()
    if not any(re.fullmatch(r'full verify \d+ bytes OK', s) for s in lines):
        raise ValueError('missing successful full-file verification')
    events = []
    for s in (folder / 'frequency.txt').read_text().splitlines():
        cols = [f.strip() for f in s.strip('|').split('|')]
        if len(cols) == 6 and cols[1] == '1d84000.ufshc':
            events.append((float(cols[0]), *map(int, cols[2:])))
    events.sort()
    if any(a[1] != b[2] for a, b in zip(events, events[1:])):
        raise ValueError('discontinuous frequency history')
    print('test threads MB/s p95_us p99_us sync_ms sectors expected min_MHz_ms first_up_ms')
    for i, s in enumerate(lines):
        if not s.startswith('t='):
            continue
        def field(key):
            return float(re.search(r'\b' + key + r'=([0-9.]+)', s)[1])
        name = s.split()[1]
        reading = 'R' in name or name == 'warm4K'
        def stat(row):
            fields = row.split()
            if fields[2] != disk:
                raise ValueError(f'expected diskstats for {disk}')
            return int(fields[5 if reading else 9])
        sectors = stat(lines[i+1]) - stat(lines[i-1])
        expected = int(field('n')) * (8 if ('rand' in name or '4K' in name or name == 'syncW') else 1024)
        start = field('t')
        end = start + field('elapsed')
        cursor, freq, low, up = start, events[0][2] if events else None, 0, '-'
        for t, hz, prev, busy, total in events:
            if t > end:
                break
            if t >= start:
                if freq == 37500000:
                    low += t - cursor
                if hz > prev and up == '-':
                    up = round((t - start) * 1000, 2)
                cursor = t
            freq = hz
        if freq == 37500000:
            low += end - cursor
        print(name, int(field('q')), s.split()[4] if sectors >= expected else 'EXCLUDE',
              field('p95'), field('p99'), field('final_sync'), sectors, expected,
              round(low * 1000, 2) if freq else '?', up)
    print('observed_transition_s busy_pct prev actual model_70_5 model_50_10 model_55_5')
    for t, hz, prev, busy, total in events:
        print(t, round(busy * 100 / total, 2) if total else '?', prev, hz,
              opp(prev, busy, total, 70, 5), opp(prev, busy, total, 50, 10),
              opp(prev, busy, total, 55, 5))


if __name__ == '__main__':
    report(Path(sys.argv[1]), sys.argv[2])
