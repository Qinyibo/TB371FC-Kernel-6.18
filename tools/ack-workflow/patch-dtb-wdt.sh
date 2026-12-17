#!/bin/sh
# Add timeout-sec = <20> to the watchdog node so watchdog_init_timeout() picks 20 s.
set -u
SRC=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-090-dpu-fix3/board.dtb
OUT=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/evidence/los23/test-090-dpu
mkdir -p "$OUT"
LOG="$OUT/dtb-timeout-patch.txt"
: > "$LOG"

echo "== source ==" >> "$LOG"
ls -l "$SRC" >> "$LOG" 2>&1
sha256sum "$SRC" >> "$LOG" 2>&1

echo >> "$LOG"
echo "== watchdog node before ==" >> "$LOG"
fdtget -p "$SRC" /soc@0/watchdog >> "$LOG" 2>&1
echo "-- timeout-sec: $(fdtget -t x "$SRC" /soc@0/watchdog timeout-sec 2>&1) --" >> "$LOG"

work=$(mktemp -d)
dtc -I dtb -O dts -o "$work/board.dts" "$SRC" 2>>"$LOG"
echo "decompile rc=$?" >> "$LOG"

echo >> "$LOG"
echo "== watchdog node in dts before ==" >> "$LOG"
awk '/watchdog@/{f=1} f{print} f&&/};/{exit}' "$work/board.dts" | head -20 >> "$LOG"

# insert timeout-sec right after the compatible line of the watchdog node
python3 - "$work/board.dts" <<'PY' >> "$LOG" 2>&1
import re, sys
p = sys.argv[1]
s = open(p).read()
# find the watchdog node block
m = re.search(r'(\n(\s*)watchdog@[0-9a-fA-F]+ \{)(.*?)(\n\2\};)', s, re.S)
if not m:
    print("watchdog node not found in dts")
    sys.exit(1)
head, indent, body, tail = m.group(1), m.group(2), m.group(3), m.group(4)
if 'timeout-sec' in body:
    print("timeout-sec already present")
    sys.exit(0)
body2 = body.rstrip() + "\n" + indent + "\ttimeout-sec = <0x14>;"
s = s[:m.start()] + head + body2 + tail + s[m.end():]
open(p, 'w').write(s)
print("inserted timeout-sec = <0x14> (20 s)")
PY

echo >> "$LOG"
echo "== watchdog node in dts after ==" >> "$LOG"
awk '/watchdog@/{f=1} f{print} f&&/};/{exit}' "$work/board.dts" | head -22 >> "$LOG"

dtc -I dts -O dtb -o "$work/board-new.dtb" "$work/board.dts" 2>>"$LOG"
echo "compile rc=$?" >> "$LOG"

echo >> "$LOG"
echo "== new dtb ==" >> "$LOG"
ls -l "$work/board-new.dtb" >> "$LOG" 2>&1
sha256sum "$work/board-new.dtb" >> "$LOG" 2>&1
echo "-- timeout-sec after: $(fdtget -t x "$work/board-new.dtb" /soc@0/watchdog timeout-sec 2>&1) --" >> "$LOG"
echo "-- node props after --" >> "$LOG"
fdtget -p "$work/board-new.dtb" /soc@0/watchdog >> "$LOG" 2>&1

cp -f "$work/board-new.dtb" /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/evidence/los23/test-090-dpu/board-wdt20.dtb
echo "copied to evidence dir as board-wdt20.dtb" >> "$LOG"
rm -rf "$work"
echo DONE >> "$LOG"
