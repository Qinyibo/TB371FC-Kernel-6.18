import subprocess
import sys
import time
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from boot_flash import Pair, root, sh, adb
from install7 import ADB

d = Pair()
t = d.u
print('=== 1. BOOT_ID, UPTIME, SELINUX, BUILD, KERNEL ===')
print(root(t, 'cat /proc/sys/kernel/random/boot_id; uptime; getenforce; getprop ro.build.id; getprop ro.build.type; uname -r'))

print('=== 2. DISPLAY 0 CONFIG (420 nits / 0.323 nits) & AB30 / GAMMA_LUT ===')
print(sh(t, "dumpsys SurfaceFlinger | grep -E 'ColorMode|Current color mode|hdrOutputType|displayBrightnessNits|activeMode=|LinearEffects' | head -n 30"))
print(sh(t, "dumpsys display | grep -E 'mBrightnessNitsForDefaultDisplay|nits=|mDisplayBrightness|hdrCapabilities|supportedHdrTypes' | head -n 20"))
print(root(t, 'cat /vendor/etc/displayconfig/display_id_0.xml | head -n 35'))

print('=== 3. ALL KEY LIVE COMPONENT HASHES ON S02 ===')
files = [
    '/system/bin/surfaceflinger',
    '/system/lib64/libgui.so',
    '/vendor/etc/audio_effects_config.xml',
    '/vendor/lib64/libv4l2_codec2_components.so',
    '/vendor/lib64/libv4l2_codec2_v4l2.so',
    '/apex/com.android.hardware.audio/lib64/soundfx/libjamesdspaidl.so',
    '/vendor/apex/com.android.hardware.audio.apex',
    '/vendor/lib64/hw/vulkan.freedreno.so',
    '/vendor/bin/hw/android.hardware.composer.hwc3-service.drm',
]
print(root(t, 'sha256sum ' + ' '.join(files)))

print('=== 4. RE-VERIFY V08 JAMESDSP + EFFECTPROBE + SILENT STREAM ON S02 ===')
adb('-t', t, 'push', str(SCRATCH / 'effectprobe.dex'), '/data/local/tmp/effectprobe.dex', timeout=20)
adb('-t', t, 'push', str(SCRATCH / 'jamesdspprobe.dex'), '/data/local/tmp/jamesdspprobe.dex', timeout=20)
adb('-t', t, 'push', str(SCRATCH / 'jdspstreamprobe.dex'), '/data/local/tmp/jdspstreamprobe.dex', timeout=20)
print(sh(t, 'CLASSPATH=/data/local/tmp/effectprobe.dex app_process /data/local/tmp EffectProbe 2>&1', 30))
print('---')
print(sh(t, 'CLASSPATH=/data/local/tmp/jamesdspprobe.dex app_process /data/local/tmp JamesDspProbe 2>&1', 30))
print('---')
print(sh(t, "CLASSPATH=/data/local/tmp/jdspstreamprobe.dex timeout 8 app_process /data/local/tmp JdspStreamProbe > /data/local/tmp/jp.out 2>&1 & P=$!; sleep 1.2; dumpsys media.audio_flinger | grep -i -E 'Effect ID|name: (James|Dynamics)|UUID: (f27317f4|e0e6539b)|2 effects for session|Enabled|Suspended|AUDIO_FORMAT_PCM_FLOAT'; wait $P || true; cat /data/local/tmp/jp.out; rm -f /data/local/tmp/jp.out", 25))
print('CLEAN_DEX:', sh(t, 'rm -f /data/local/tmp/effectprobe.dex /data/local/tmp/jamesdspprobe.dex /data/local/tmp/jdspstreamprobe.dex && echo OK'))

print('=== 5. DMESG DPU / DSI / SMMU / VENUS / AUDIO ERRORS ===')
print(root(t, "dmesg | grep -i -E 'dpu.*(err|fail|timeout|underflow)|dsi.*(err|fail|timeout)|smmu.*(fault|err)|venus.*(err|fail|crash)|msm_drm.*err|audio.*(err|fail)|tombstone|Call trace' | tail -n 30 || true"))

print('=== 6. LOGCAT FATAL / CRASH / ANR / SKSL / LIBGUI / CODEC ===')
print(sh(t, "logcat -d | grep -i -E 'FATAL|ANR in|SIGABRT|SIGSEGV|LinearColorFilter|construction error|Failed to set hdrMetadata|jamesdsp.*(err|fail|abort)' | tail -n 30 || true"))
print('=== 7. TOMBSTONES & INSTALLED TEST APKS ===')
print(root(t, 'ls -lt /data/tombstones'))
print('test_apks:', sh(t, "pm list packages | grep -i -E 'hdr10ptest|tucheck|tbvideo|james|lightning' || true"))
print('=== 8. FINAL SPATIALIZER / CODEC / POWER / VOLUME ===')
print('prop_spat=[' + sh(t, 'getprop ro.audio.spatializer_enabled') + ']')
print(sh(t, "dumpsys audio | grep -E 'mHasSpatializerEffect|isSpatializerEnabled' || true"))
print(sh(t, "dumpsys media.player | grep -E 'c2\\.v4l2\\.hevc\\.decoder|Main10HDR10Plus' || true"))
print(sh(t, "dumpsys power | grep -E 'mWakefulness=' | head -n 2"))
print(sh(t, 'cmd media_session volume --stream 3 --get 2>&1 || true'))
print('AUDIT_PASS1_LIVE_DONE')
