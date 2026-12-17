#!/usr/bin/env python3
"""Per-run reset timeline: last console byte, last kernel uptime, disconnect, re-enumeration."""
import json, re, sys, os
from datetime import datetime, timezone

def parse(ts):
    t = datetime.fromisoformat(ts.replace('Z', '+00:00'))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)

def local(dt):
    return dt.astimezone().strftime('%H:%M:%S.%f')[:-3]

run = sys.argv[1]
label = sys.argv[2]

times, offsets = [], []
off = 0
with open(os.path.join(run, 'console-chunks.jsonl'), encoding='utf-8', errors='replace') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        times.append(parse(o['utc']))
        offsets.append(off)
        off += int(o.get('bytes') or 0)

with open(os.path.join(run, 'console-cdc.txt'), encoding='utf-8', errors='replace') as f:
    text = f.read()

events = []
with open(os.path.join(run, 'events.jsonl'), encoding='utf-8', errors='replace') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        if o.get('event') in ('usb_absent', 'usb_reappeared', 'usb_class_changed', 'handshake_sent',
                              'console_attached', 'console_detached', 'post_loss_window_armed'):
            events.append(o)

up_re = re.compile(r'\[\s*(\d+\.\d+)\]')

def uptimes_in(a, b):
    seg = text[a:b]
    return [float(m.group(1)) for m in up_re.finditer(seg)]

# Android stage2 start = first android_usb sighting after handshake
handshake = next((e for e in events if e['event'] == 'handshake_sent'), None)
hs_t = parse(handshake['utc']) if handshake else None

def prev_classes(e):
    return e.get('previous_classes') or {}

disconnect = next((e for e in events
                   if e['event'] == 'usb_absent'
                   and (hs_t is None or parse(e['utc']) > hs_t)
                   and 'android_usb' in prev_classes(e)), None)
reappear = None
if disconnect:
    for e in events:
        if e['event'] == 'usb_reappeared' and parse(e['utc']) > parse(disconnect['utc']):
            reappear = e
            break

print(f"### {label}")
if handshake:
    print(f"handshake_sent           {local(parse(handshake['utc']))}")
if disconnect:
    print(f"usb_absent (reset)       {local(parse(disconnect['utc']))}")
if reappear:
    print(f"r108 re-enumerated       {local(parse(reappear['utc']))}  (absent {reappear.get('absent_for_s')} s)")
if handshake and disconnect:
    print(f"stage2 lifetime          {(parse(disconnect['utc'])-parse(handshake['utc'])).total_seconds():.1f} s")

# last console byte before the disconnect
cut = parse(disconnect['utc']) if disconnect else None
last_i = None
for i, t in enumerate(times):
    if cut and t <= cut:
        last_i = i
if last_i is not None:
    a = offsets[last_i]
    b = offsets[last_i + 1] if last_i + 1 < len(offsets) else len(text)
    ups = uptimes_in(a, b)
    print(f"last console chunk       {local(times[last_i])}  uptime_last={ups[-1] if ups else None}")
    if cut:
        print(f"console silence before reset  {(cut - times[last_i]).total_seconds():.1f} s")
    # last non-empty line of that chunk
    lines = [l for l in text[a:b].splitlines() if l.strip()]
    print("last line: " + (lines[-1][:160] if lines else ''))

all_ups = uptimes_in(0, len(text))
print(f"max kernel uptime in captured console: {max(all_ups) if all_ups else None} s")
print()
