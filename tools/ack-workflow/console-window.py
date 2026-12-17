#!/usr/bin/env python3
"""Print the console bytes captured in a wall-clock window, using the chunk
byte counts to map time -> offset in console-cdc.txt."""
import json
import sys
from datetime import datetime, timezone

dir_ = sys.argv[1]
start = sys.argv[2]  # e.g. 2026-12-01T04:14:30
end = sys.argv[3]

def parse(ts):
    dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt

t0 = parse(start)
t1 = parse(end)

chunks = []
with open(f"{dir_}/console-chunks.jsonl", encoding="utf-8", errors="replace") as fh:
    for line in fh:
        line = line.strip()
        if not line:
            continue
        chunks.append(json.loads(line))

data = open(f"{dir_}/console-cdc.txt", "rb").read()
offset = 0
out = []
for c in chunks:
    n = int(c.get("bytes") or 0)
    t = parse(c["utc"])
    if t0 <= t <= t1:
        out.append(data[offset:offset + n])
    offset += n

print(f"chunks total={len(chunks)} bytes total={offset} file size={len(data)}")
text = b"".join(out).decode("utf-8", "replace")
print(f"--- window {start} .. {end}: {len(text)} bytes ---")
print(text)
