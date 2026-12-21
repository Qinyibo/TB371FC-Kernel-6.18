#!/system/bin/sh
set -u
T=/sys/kernel/tracing
echo 0 > "$T/tracing_on"
echo > "$T/trace"
echo > "$T/kprobe_events" 2>/dev/null || true

echo 'p:evchg vdec_event_change inst=%x0:x64 suff=%x2:u32 err=+0(%x1):u32 h=+4(%x1):u32 w=+8(%x1):u32 etype=+12(%x1):x32 prof=+28(%x1):u32 lvl=+32(%x1):u32 bdepth=+36(%x1):x32 pic=+40(%x1):u32 cs=+44(%x1):u32 ent=+48(%x1):u32 bcnt=+52(%x1):u32 cw=+64(%x1):u32 ch=+68(%x1):u32' >> "$T/kprobe_events"
echo 'p:evntf vdec_event_notify inst=%x0:x64 ev=%x1:x32 etype=+12(%x2):x32 h=+4(%x2):u32 w=+8(%x2):u32 bdepth=+36(%x2):x32 bcnt=+52(%x2):u32' >> "$T/kprobe_events"
echo 'p:gfmt vdec_g_fmt ftype=+0(%x2):u32' >> "$T/kprobe_events"
echo 'p:sfmt vdec_s_fmt ftype=+0(%x2):u32 w=+8(%x2):u32 h=+12(%x2):u32 pix=+16(%x2):x32' >> "$T/kprobe_events"
echo 'p:stops vdec_stop_streaming qtype=+0(%x0):u32' >> "$T/kprobe_events"
echo 'p:starts vdec_start_streaming qtype=+0(%x0):u32' >> "$T/kprobe_events"

echo 1 > "$T/events/kprobes/evchg/enable"
echo 1 > "$T/events/kprobes/evntf/enable"
echo 1 > "$T/events/kprobes/gfmt/enable"
echo 1 > "$T/events/kprobes/sfmt/enable"
echo 1 > "$T/events/kprobes/stops/enable"
echo 1 > "$T/events/kprobes/starts/enable"
echo 1 > "$T/tracing_on"

RX0=$(awk '/wlan0:/{print $2}' /proc/net/dev)
input tap 1460 1150
sleep 7
RX1=$(awk '/wlan0:/{print $2}' /proc/net/dev)
echo "=== RX_DELTA=$((RX1 - RX0)) ==="
echo "=== TRACE ==="
cat "$T/trace" | grep -v "^#" | head -n 120
echo "=== CLEANUP KPROBES ==="
echo 0 > "$T/tracing_on"
for e in evchg evntf gfmt sfmt stops starts; do
    echo 0 > "$T/events/kprobes/$e/enable" 2>/dev/null || true
done
echo > "$T/kprobe_events"
echo "=== LOGCAT V4L2/CCODEC ==="
logcat -d -t 900 | grep -E "V4L2Decoder:|Need [0-9]+ output|raw\.color\.|coded\.pl\.profile|coded\.vui|Selected driver" | tail -n 35
echo "=== SF ==="
dumpsys SurfaceFlinger | grep -E "dataspace=|BT2020|ST2084|PQ|AB30|P010" | head -n 15
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
