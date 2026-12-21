echo "=== BILI PID / LOGCAT HDR/CODEC ==="
BPID=$(pidof tv.danmaku.bili || true)
echo "BPID=$BPID"
if [ -n "$BPID" ]; then
  logcat -d --pid="$BPID" | grep -iE "hdr|dolby|hevc|265|av1|codec|profile|format|resolution|quality|qn|color|10bit|p010|dovi|display|mode|wcg" | tail -n 80
fi
echo "=== C2 / MEDIA CODEC HDR PROFILES ==="
dumpsys media.codec | grep -A 35 "c2.v4l2.hevc.decoder" | head -n 40
echo "=== SF ACTIVE MODE & HDR ==="
dumpsys SurfaceFlinger | grep -E "activeMode=|hdrOutputType|HDR|colorMode|mColor|wideColor|mSupportsWideColor" | head -n 25
echo "=== SYSTEMUI / SETTINGS HDR ==="
settings list global | grep -iE "hdr|color|display" | head -n 20
settings list secure | grep -iE "hdr|color|display" | head -n 20
echo "=== CHECK BILI DISPLAY HDR VIA DUMPSYS ==="
dumpsys window displays | grep -iE "hdr|colorMode|modeId|cur=" | head -n 15
echo "=== CHECK MEDIA.PLAYER ACTIVE CODECS ==="
dumpsys media.player | grep -iE "hevc|hdr|color|profile|10bit|p010|c2\.|OMX" | tail -n 30
