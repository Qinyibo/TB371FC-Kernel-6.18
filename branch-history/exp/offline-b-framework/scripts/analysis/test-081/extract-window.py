#!/usr/bin/env python3
"""Extract a console window from a collector run -- byte-correct.

Why this file exists
--------------------
D:\\capture\\extract-run1-reset.py builds `text = f.read()` (a decoded str) and
then slices it with offsets that come from console-chunks.jsonl `bytes` fields
(byte counts).  `text[a:b]` indexes *characters*, so every non-ASCII byte in the
stream shifts the window: the slice silently starts and ends somewhere else, and
on a stream with multi-byte UTF-8 it can even split a character.  The fix is to
keep the file as bytes, slice the bytes, and decode only the slice.

Usage:
    python extract-window.py <run-dir> <start-utc> <end-utc> [label]

    <start-utc>/<end-utc> accept ISO-8601 ("2026-11-30T15:51:00+00:00") or a
    bare local time ("23:51:00") which is interpreted in the host's zone, the
    same way the capture events are rendered in the reports.
"""
import json, re, sys, os, bisect
from datetime import datetime, timezone, time as dtime

CHUNK = 'console-chunks.jsonl'
TEXT = 'console-cdc.txt'


def parse_utc(s):
    t = datetime.fromisoformat(s.replace('Z', '+00:00'))
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t


def parse_bound(s, tz, ref_date):
    s = s.strip()
    if 'T' in s or ' ' in s:
        return parse_utc(s)
    hh, mm, rest = s.split(':')
    sec = float(rest)
    # bare times belong to the capture's own local date, not to "today"
    return datetime.combine(ref_date, dtime(int(hh), int(mm), int(sec), int((sec % 1) * 1e6)), tzinfo=tz)


def loc(t, tz):
    return t.astimezone(tz).strftime('%H:%M:%S.%f')[:-3]


def main():
    run = sys.argv[1]
    tz = datetime.now().astimezone().tzinfo
    label = sys.argv[4] if len(sys.argv) > 4 else 'window'

    times, offs = [], []
    off = 0
    with open(os.path.join(run, CHUNK), encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            times.append(parse_utc(o['utc']))
            offs.append(off)
            off += int(o.get('bytes') or 0)

    ref_date = times[0].astimezone(tz).date()
    start = parse_bound(sys.argv[2], tz, ref_date)
    end = parse_bound(sys.argv[3], tz, ref_date)

    raw = open(os.path.join(run, TEXT), 'rb').read()

    # byte offsets for the requested time window (one chunk of slack each side)
    i = max(0, bisect.bisect_left(times, start) - 1)
    j = min(len(offs), bisect.bisect_right(times, end) + 1)
    a = offs[i] if i < len(offs) else 0
    b = offs[j] if j < len(offs) else len(raw)

    seg_bytes = raw[a:b]
    seg = seg_bytes.decode('utf-8', 'replace')

    print(f"run={run}")
    print(f"chunks={len(times)} sum_chunk_bytes={off} file_bytes={len(raw)}")
    print(f"first_chunk={times[0].isoformat()} last_chunk={times[-1].isoformat()}")
    print(f"window {loc(start, tz)} .. {loc(end, tz)}  ->  bytes {a}..{b} "
          f"({len(seg_bytes)} bytes, {len(seg)} chars)")
    print()
    print(f"=== {label} ===")
    print(seg)

    up_re = re.compile(r'\[\s*(\d+\.\d+)\]')
    ups = [float(m.group(1)) for m in up_re.finditer(seg)]
    print(f"\nmax kernel uptime inside window: {max(ups) if ups else None}")
    allups = [float(m.group(1)) for m in up_re.finditer(raw)]
    print(f"max kernel uptime in whole run:  {max(allups) if allups else None}")


if __name__ == '__main__':
    main()
