#!/usr/bin/env python3
"""Per-capture framework-gate summary.

For every console-cdc.txt under D:\\capture, report whether the second stage
reached the Android framework gate:
  - autoconfig ran at all (AUTOCONFIG START)
  - zygote started (init: ... started service 'zygote' has pid N)
  - verify pass saw zygote running (PREFLIGHT zygote=running)
  - any post-zygote framework marker (SystemServerTiming / system_server pid)
  - console length after zygote start (how much of the framework we can see)
"""
import os, glob, re, json, bisect, sys
from datetime import datetime, timezone

def parse(ts):
    t = datetime.fromisoformat(ts.replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)

def loc(t):
    return t.astimezone().strftime('%H:%M:%S.%f')[:-3]

rows = []
for path in sorted(glob.glob(r"D:\capture\**\console-cdc.txt", recursive=True)):
    run = os.path.dirname(path)
    raw = open(path, 'rb').read()
    name = os.path.relpath(run, r"D:\capture")
    row = {'run': name, 'bytes': len(raw)}

    row['autoconfig'] = raw.count(b"TB371FC_AUTOCONFIG: START")
    m = re.search(rb"started service 'zygote' has pid (\d+)", raw)
    row['zygote_pid'] = int(m.group(1)) if m else None
    row['zygote_off'] = m.start() if m else None
    row['zygote_running'] = raw.count(b"PREFLIGHT zygote=running")
    row['sst'] = raw.count(b"SystemServerTiming")
    row['ss_pid'] = None
    m2 = re.search(rb"Caller\(pid=(\d+),uid=1000,sid=u:r:system_server:s0\)", raw)
    if m2:
        row['ss_pid'] = int(m2.group(1))
    row['boot_completed'] = raw.count(b"sys.boot_completed=1")
    row['after_zygote_bytes'] = (len(raw) - row['zygote_off']) if row['zygote_off'] is not None else None

    # console last chunk time
    ch = os.path.join(run, 'console-chunks.jsonl')
    if os.path.exists(ch):
        last = None
        with open(ch, encoding='utf-8', errors='replace') as f:
            for line in f:
                line = line.strip()
                if line:
                    last = json.loads(line)['utc']
        row['last_chunk'] = loc(parse(last)) if last else '-'
    else:
        row['last_chunk'] = '-'
    rows.append(row)

hdr = f"{'run':34s} {'bytes':>9s} {'ac':>3s} {'zygote':>6s} {'run?':>4s} {'sst':>5s} {'ss_pid':>6s} {'bootc':>5s} {'after_zyg':>9s}  last_chunk"
print(hdr)
for r in rows:
    print(f"{r['run'][:34]:34s} {r['bytes']:9d} {r['autoconfig']:3d} "
          f"{r['zygote_pid'] if r['zygote_pid'] else '-':>6} {r['zygote_running']:4d} "
          f"{r['sst']:5d} {r['ss_pid'] if r['ss_pid'] else '-':>6} {r['boot_completed']:5d} "
          f"{r['after_zygote_bytes'] if r['after_zygote_bytes'] is not None else '-':>9}  {r['last_chunk']}")

n = len(rows)
print()
print(f"captures={n}")
print(f"  autoconfig ran      : {sum(1 for r in rows if r['autoconfig'])}")
print(f"  zygote started      : {sum(1 for r in rows if r['zygote_pid'])}")
print(f"  verify zygote=running: {sum(1 for r in rows if r['zygote_running'])}")
print(f"  SystemServerTiming   : {sum(1 for r in rows if r['sst'])}")
print(f"  system_server pid     : {sum(1 for r in rows if r['ss_pid'])}")
print(f"  boot_completed=1      : {sum(1 for r in rows if r['boot_completed'])}")
