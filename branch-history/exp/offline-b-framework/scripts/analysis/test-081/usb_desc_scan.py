#!/usr/bin/env python3
"""Summarise USB descriptor changes from an aux capture (usb-descriptors.jsonl).

Prints one line per distinct descriptor signature with first/last sighting, so a
PID change (0104 -> 0106) can be read as "what the device actually presented",
instead of being guessed from a name string.

Usage: python usb_desc_scan.py <aux-dir> [aux-dir ...]
"""
import json, os, sys
from datetime import datetime

def parse(ts):
    t = datetime.fromisoformat(ts)
    return t

def sig(dev):
    ifaces = []
    for cfg in dev.get('configs', []):
        for it in cfg.get('interfaces', []):
            ifaces.append(f"{it.get('class')}/{it.get('subclass')}/{it.get('protocol')}"
                          + ('*ADB*' if it.get('is_adb') else ''))
    return (dev.get('vid'), dev.get('pid'), dev.get('product'), dev.get('serial'),
            dev.get('deviceClass'), ','.join(ifaces) or '-',
            dev.get('bcdDevice'))

for aux in sys.argv[1:]:
    path = os.path.join(aux, 'usb-descriptors.jsonl')
    if not os.path.exists(path):
        print(f"== {aux}: no usb-descriptors.jsonl")
        continue
    print(f"== {os.path.basename(aux)}")
    cur = None
    first = last = None
    count = 0
    has_adb_seen = None

    def flush():
        global cur, first, last, count, has_adb_seen
        if cur is None:
            return
        v, p, prod, ser, dc, ifc, bcd = cur
        print(f"   {first} .. {last}  ({count} samples)  vid={v} pid={p} "
              f"bcd={bcd} product={prod!r} serial={ser!r} adb={has_adb_seen}")
        print(f"       devclass={dc}  interfaces={ifc}")

    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            if o.get('kind') != 'usb_descriptors':
                continue
            devs = o.get('devices') or []
            if not devs:
                s = None
            else:
                s = sig(devs[0])
            if s != cur:
                flush()
                cur = s
                first = last = o['utc']
                count = 1
                has_adb_seen = o.get('has_adb_interface')
            else:
                last = o['utc']
                count += 1
                has_adb_seen = has_adb_seen or o.get('has_adb_interface')
    flush()
    print()
