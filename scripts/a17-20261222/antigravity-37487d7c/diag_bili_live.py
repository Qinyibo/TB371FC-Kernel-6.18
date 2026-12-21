import subprocess
ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== TOP CPU ==='
top -b -n 1 -m 15 2>/dev/null | head -22
echo '=== CPUFREQ & GPU ==='
for c in 0 4 7; do echo "cpu$c=$(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_cur_freq 2>/dev/null)/$(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_governor 2>/dev/null)"; done
cat /sys/class/devfreq/*gpu*/cur_freq /sys/class/devfreq/*kgsl*/cur_freq 2>/dev/null || true
cat /sys/class/power_supply/mm8013/temp 2>/dev/null || true
echo '=== AUDIO FLINGER ==='
dumpsys media.audio_flinger | head -120
echo '=== AUDIO FLINGER UNDERRUN / EFFECTS ==='
dumpsys media.audio_flinger | grep -iE 'underrun|overrun|frames|sampleRate|format|latency|thread|active|effect|james|dynamic|session|hal|period|standby|buffer|burst|CPU|sink' | head -80
echo '=== AUDIO POLICY / STREAM ==='
dumpsys audio | grep -iE 'mMusicActive|STREAM_MUSIC|Devices:|AudioTrack|playback' | head -20
echo '=== DISPLAY HDR & RATE ==='
dumpsys display | grep -iE 'mActiveMode|renderFrameRate|HdrCap|colorMode|mBrightness|sdrWhite|hdrSdrRatio|mUserDisabledHdr|mDisplayInfo' | head -20
echo '=== SURFACEFLINGER LAYERS (bili / SurfaceView / HDR / dataspace) ==='
dumpsys SurfaceFlinger | grep -iE -B 1 -A 6 'bili|SurfaceView|dataspace|colorMode|hdr|AB30|RGBA_1010102|BT2020|PQ|HLG|ST2094|DEVICE|CLIENT|wcg|wideColor' | head -100
echo '=== SURFACEFLINGER COLOR/DISPLAY ==='
dumpsys SurfaceFlinger | grep -iE 'color mode|Active color mode|HDR|Dataspace|peak|sdr|Refresh rate|renderRate|frameRate|DisplayColorSetting' | head -40
echo '=== KMS PLANE STATE ==='
cat /sys/kernel/debug/dri/0/state 2>/dev/null | grep -E 'plane\[|fb=|format=|color_encoding|color_range|crtc\[|GAMMA_LUT|ACTIVE=|src-pos|crtc-pos' | head -60 || true
echo '=== MEDIA CODEC / PLAYER ==='
dumpsys media.metrics | grep -iE 'bili|video/hevc|video/avc|video/av01|c2\.|hdr|color|audio|underrun' | tail -40
echo '=== LOGCAT BILI / HDR / AUDIO / C2 ==='
logcat -d -t 400 | grep -iE 'underrun|AudioFlinger|AudioTrack|jamesdsp|DynamicsProcessing|c2\.v4l2|CCodec|hdr|st2094|BT2020|PQ|HLG|buffer.*late|audio.*drop|bili.*(hdr|codec|play|audio)|dither|hwc' | tail -50
echo '=== DONE ==='
""".replace('\r\n', '\n')
p = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=30)
print(p.stdout.decode('utf-8', 'replace'))
if p.stderr:
    print('STDERR:', p.stderr.decode('utf-8', 'replace')[:400])
