#!/system/bin/sh
set -u
input keyevent KEYCODE_WAKEUP
sleep 0.5
wm dismiss-keyguard
sleep 0.5
echo "=== LOCK/POWER ==="
dumpsys power | grep -E "mWakefulness=|mHoldingDisplaySuspendBlocker=" | head -n 4
dumpsys window | grep -E "mDreamingLockscreen=|isKeyguardShowing=" | head -n 4
echo "=== SO_HASH ==="
sha256sum /vendor/lib64/libv4l2_codec2_components.so /vendor/lib64/libv4l2_codec2_v4l2.so
grep libv4l2_codec2_components /proc/mounts || echo NO_BIND_MOUNT
echo "=== RETEST_2000NIT ==="
/data/local/tmp/retest_v18_bili.sh
echo "=== AUDIO_HAL_CPU_THREADS ==="
AUDIO_PID=$(pidof android.hardware.audio.service.aidl || pidof android.hardware.audio.service || ps -A | awk '/audio\.service|audio\.core/{print $2; exit}')
echo "AUDIO_PID=${AUDIO_PID:-none}"
if [ -n "${AUDIO_PID:-}" ]; then
    top -b -n 1 -H -p "$AUDIO_PID" | head -n 20
fi
echo "=== VOL_TEST ==="
cmd media_session volume --stream 3 --set 2
sleep 0.4
dumpsys media.audio_flinger | grep -E "Stream 3|Effect ID|James Audio DSP|Standby:" | head -n 8
cmd media_session volume --stream 3 --get | tail -n 1
cmd media_session volume --stream 3 --set 1
sleep 0.4
cmd media_session volume --stream 3 --get | tail -n 1
echo "=== TOMBSTONES ==="
ls -lt /data/tombstones/ 2>/dev/null | head -n 6
echo "=== C2_LOG_ERRORS ==="
logcat -d -t 500 | grep -E "FATAL|DEBUG|SIGSEGV|VIDIOC_QBUF|reportError" | tail -n 10 || true
