#!/usr/bin/env python3
"""Extract reset-window evidence from a collector run (read-only).

console-chunks.jsonl carries (utc, bytes) per write; console-cdc.txt holds the
concatenated text, so a chunk's byte count gives the offset of the next chunk.
"""
import json, re, sys, os, bisect
from datetime import datetime, timezone

run = sys.argv[1]
start = sys.argv[2]
end = sys.argv[3]
label = sys.argv[4] if len(sys.argv) > 4 else 'window'

def parse(ts):
    t = datetime.fromisoformat(ts.replace('Z', '+00:00'))
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    return t

chunk_path = os.path.join(run, 'console-chunks.jsonl')
text_path = os.path.join(run, 'console-cdc.txt')

times, offsets = [], []
off = 0
with open(chunk_path, encoding='utf-8', errors='replace') as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        times.append(parse(o['utc']))
        offsets.append(off)
        off += int(o.get('bytes') or 0)

with open(text_path, encoding='utf-8', errors='replace') as f:
    text = f.read()

print(f"run={run}")
print(f"chunks={len(times)} total_bytes_from_chunks={off} text_bytes={len(text.encode('utf-8', 'replace'))}")
if times:
    print(f"first={times[0].isoformat()} last={times[-1].isoformat()}")

s, e = parse(start), parse(end)
i = bisect.bisect_left(times, s)
j = bisect.bisect_left(times, e)
i = max(0, i - 1)
j = min(len(offsets), j + 1)
a = offsets[i] if i < len(offsets) else 0
b = offsets[j] if j < len(offsets) else len(text)
seg = text[a:b]

print(f"\n=== {label}: {start} .. {end} (bytes {a}..{b}, {len(seg)} chars) ===")
print(seg)

uptime_re = re.compile(r'\[\s*(\d+\.\d+)\]')
ups = [float(m.group(1)) for m in uptime_re.finditer(text)]
print(f"\nmax kernel uptime in whole run: {max(ups) if ups else None}")
