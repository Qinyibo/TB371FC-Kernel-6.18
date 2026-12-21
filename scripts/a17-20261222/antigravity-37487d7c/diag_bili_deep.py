import subprocess
ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== LOGCAT SPAM RATE (1s sample) ==='
logcat -d -t 200 | awk '{print $5}' | sort | uniq -c | sort -rn | head -15
echo '=== LOGCAT LATEST 25 ==='
logcat -d -t 25
echo '=== PID 587 THREADS & CPUSET ==='
top -b -H -n 1 -p 587 2>/dev/null | head -15
cat /proc/587/cpuset /proc/587/cgroup 2>/dev/null | head -5
echo '=== AUDIO FLINGER TRACKS & EFFECT 83 ==='
dumpsys media.audio_flinger | grep -A 35 'Normal mixer raw underrun'
dumpsys media.audio_flinger | grep -A 25 'Effect ID 83 HAL dump' || true
echo '=== AUDIO EFFECTS XML ==='
grep -n -C 8 'dynamics_processing\|jamesdsp\|postprocess' /vendor/etc/audio_effects_config.xml /apex/com.android.hardware.audio/etc/audio_effects_config.xml 2>/dev/null || true
echo '=== TOP 10 WITH PID 582/587/610 ==='
top -b -n 1 -m 10 | head -16
echo '=== CURRENT ACTIVE CODEC IN LOGCAT / DUMPSYS ==='
dumpsys media.player | head -40
dumpsys media.resource_manager | grep -iE 'codec|pid|video|audio|6012|hevc|avc|width|height' | head -25
echo '=== HWC BINARY CHECK ==='
ls -la /vendor/bin/hw/android.hardware.composer.hwc3-service.drm
grep -aoE 'GetHdrCapabilities|hdr10plus|wideColorGamut|HLG|HDR10' /vendor/bin/hw/android.hardware.composer.hwc3-service.drm 2>/dev/null | sort -u | head -20
echo '=== DONE ==='
""".replace('\r\n', '\n')
p = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=25)
print(p.stdout.decode('utf-8', 'replace'))
