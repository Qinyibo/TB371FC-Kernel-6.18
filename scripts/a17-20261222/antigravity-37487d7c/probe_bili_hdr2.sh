echo "=== MEDIA.PLAYER DECODER c2.v4l2.hevc.decoder ==="
dumpsys media.player | grep -A 50 'Decoder "c2.v4l2.hevc.decoder"' | head -n 55
echo "=== BILI ALL ACTIVE CODECS IN DUMPSYS MEDIA.METRICS ==="
dumpsys media.metrics | grep "codec:c2" | tail -n 10
echo "=== LOGCAT C2 / V4L2 / VENUS ==="
logcat -d | grep -iE "v4l2|hdr10|2094|Main10|P010|NV12|bt2020|smpte2084|color\.|color-|hevc.*dec|qcom.*vid" | tail -n 45
echo "=== UIAUTOMATOR TEXT (check Bilibili quality/HDR badge, no image) ==="
uiautomator dump /data/local/tmp/bili_ui.xml >/dev/null 2>&1 && python3 -c "print('no py')" 2>/dev/null || tr '>' '\n' < /data/local/tmp/bili_ui.xml | grep -oE 'text="[^"]+"|content-desc="[^"]+"' | grep -iE "hdr|4k|1080|杜比|真彩|清晰|超清|高帧|画质|会员|60|120" | head -n 30
rm -f /data/local/tmp/bili_ui.xml
echo "=== DMESG VENUS ==="
dmesg | grep -iE "venus|vidc|3840|p010|hdr|hevc" | tail -n 25
echo "=== CHECK BILI RECENT SCREENSHOT / QUALITY LOG ==="
BPID=$(pidof tv.danmaku.bili || true)
[ -n "$BPID" ] && logcat -d --pid="$BPID" | grep -iE "hdr|dolby|10bit|p010|codec|quality|qn|super|2084|hlg|2094" | tail -n 30 || true
