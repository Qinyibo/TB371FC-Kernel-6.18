#!/system/bin/sh
set -u
T=/sys/kernel/tracing
echo 0 > "$T/tracing_on"
echo > "$T/trace"
echo > "$T/kprobe_events" 2>/dev/null || true

# struct hfi_msg_event_notify_pkt:
# +0 size, +4 pkt_type, +8 session_id, +12 event_id, +16 ed1, +20 ed2, +24.. ext_event_data[]
echo 'p:hfimsg hfi_process_msg_packet sz=+0(%x1):u32 ptype=+4(%x1):x32 sid=+8(%x1):x32 eid=+12(%x1):x32 ed1=+16(%x1):x32 ed2=+20(%x1):u32 w0=+24(%x1):x32 w1=+28(%x1):x32 w2=+32(%x1):x32 w3=+36(%x1):x32 w4=+40(%x1):x32 w5=+44(%x1):x32 w6=+48(%x1):x32 w7=+52(%x1):x32 w8=+56(%x1):x32 w9=+60(%x1):x32 w10=+64(%x1):x32 w11=+68(%x1):x32 w12=+72(%x1):x32 w13=+76(%x1):x32 w14=+80(%x1):x32 w15=+84(%x1):x32 w16=+88(%x1):x32 w17=+92(%x1):x32 w18=+96(%x1):x32 w19=+100(%x1):x32' >> "$T/kprobe_events"
echo 'p:evchg vdec_event_change suff=%x2:u32 err=+0(%x1):u32 h=+4(%x1):u32 w=+8(%x1):u32 etype=+12(%x1):x32 prof=+28(%x1):u32 lvl=+32(%x1):u32 bdepth=+36(%x1):x32 pic=+40(%x1):u32 cs=+44(%x1):u32 ent=+48(%x1):u32 bcnt=+52(%x1):u32' >> "$T/kprobe_events"

echo 'ptype == 0x21001' > "$T/events/kprobes/hfimsg/filter"
echo 1 > "$T/events/kprobes/hfimsg/enable"
echo 1 > "$T/events/kprobes/evchg/enable"
echo 1 > "$T/tracing_on"

# Switch to fullscreen, open quality menu, tap 4K (1460, 1300) then wait, or first check current
input tap 920 550
sleep 0.3
input tap 1785 1040
sleep 0.8
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.5
input tap 1460 1300
sleep 4
echo "=== AFTER 4K ==="
cat "$T/trace" | grep -v "^#" | tail -n 20
echo > "$T/trace"
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.5
input tap 1460 1150
sleep 6
echo "=== AFTER HDR ==="
cat "$T/trace" | grep -v "^#" | tail -n 30
echo "=== CLEANUP ==="
echo 0 > "$T/tracing_on"
echo 0 > "$T/events/kprobes/hfimsg/enable" 2>/dev/null || true
echo 0 > "$T/events/kprobes/evchg/enable" 2>/dev/null || true
echo > "$T/kprobe_events"
echo "=== LOGCAT ==="
logcat -d -t 500 | grep -E "V4L2Decoder:|Need [0-9]+ output|raw\.color\.|coded\.pl\.profile|Selected driver" | tail -n 25
echo "=== VOL ==="
cmd media_session volume --stream 3 --get | tail -n 1
