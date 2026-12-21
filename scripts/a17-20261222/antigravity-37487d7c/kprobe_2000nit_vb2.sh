#!/system/bin/sh
set -u
T=/sys/kernel/tracing
echo 0 > "$T/tracing_on"
echo > "$T/trace"
echo > "$T/kprobe_events" 2>/dev/null || true

echo 'p:hfimsg hfi_process_msg_packet sz=+0(%x1):u32 ptype=+4(%x1):x32 sid=+8(%x1):x32 eid=+12(%x1):x32 ed1=+16(%x1):x32 ed2=+20(%x1):u32 w2=+32(%x1):x32 w3=+36(%x1):x32 w5=+44(%x1):x32 w6=+48(%x1):x32 w9=+60(%x1):x32 w13=+76(%x1):x32' >> "$T/kprobe_events"
echo 'ptype == 0x21001' > "$T/events/kprobes/hfimsg/filter"
echo 'p:evchg vdec_event_change err=+0(%x1):u32 h=+4(%x1):u32 w=+8(%x1):u32 etype=+12(%x1):x32 prof=+28(%x1):u32 lvl=+32(%x1):u32 bdepth=+36(%x1):x32 bcnt=+52(%x1):u32' >> "$T/kprobe_events"
echo 'p:stops vdec_stop_streaming qtype=+0(%x0):u32' >> "$T/kprobe_events"
echo 'p:starts vdec_start_streaming qtype=+0(%x0):u32' >> "$T/kprobe_events"
echo 'p:hflush hfi_session_flush ftype=%x1:x32 block=%x2:u32' >> "$T/kprobe_events" 2>/dev/null || true
echo 'p:vbq vb2_qbuf' >> "$T/kprobe_events" 2>/dev/null || true

for e in hfimsg evchg stops starts hflush; do
    echo 1 > "$T/events/kprobes/$e/enable" 2>/dev/null || true
done
echo 1 > "$T/events/vb2/vb2_buf_done/enable" 2>/dev/null || true
echo 1 > "$T/events/vb2/vb2_buf_queue/enable" 2>/dev/null || true
echo 1 > "$T/tracing_on"

# Enter fullscreen first, open quality menu, switch 4K -> HDR 真彩
input tap 920 550
sleep 0.3
input tap 1785 1040
sleep 0.8
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.5
input tap 1460 1150
sleep 5
echo "=== TRACE ==="
cat "$T/trace" | grep -v "^#" | tail -n 100
echo "=== CLEANUP ==="
echo 0 > "$T/tracing_on"
for e in hfimsg evchg stops starts hflush; do
    echo 0 > "$T/events/kprobes/$e/enable" 2>/dev/null || true
done
echo 0 > "$T/events/vb2/vb2_buf_done/enable" 2>/dev/null || true
echo 0 > "$T/events/vb2/vb2_buf_queue/enable" 2>/dev/null || true
echo > "$T/kprobe_events"
echo "=== LOGCAT ==="
logcat -d -t 400 | grep -E "V4L2Decoder:|Need [0-9]+|Selected driver|stale input|error|fail|EOS" | tail -n 25
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
