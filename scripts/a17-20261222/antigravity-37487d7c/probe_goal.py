import sys, pathlib
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root, sh

d = Pair(); t = d.u
print('=== 1. PROPS (HDR/HWC/AUDIO/SPATIAL/VENDOR) ===')
print(root(t, 'getprop | grep -iE "hdr|hwc|color|spatial|audio\\.effect|jamesdsp|dolby|media\\.drm|widevine|codec2" || true'))
print('=== 2. VENDOR/APEX SOUNDFX & AUDIO CONFIG ===')
print(root(t, 'ls -la /vendor/etc/audio_effects* 2>&1 || true; ls -la /vendor/lib64/soundfx/ 2>&1 || true; echo "---APEX SOUNDFX---"; ls -la /apex/com.android.hardware.audio/lib64/soundfx/ 2>&1 || true; echo "---APEX BIN---"; ls -la /apex/com.android.hardware.audio/bin/hw/ 2>&1 || true; echo "---APEX ETC---"; ls -la /apex/com.android.hardware.audio/etc/ 2>&1 || true; echo "---VENDOR XML---"; grep -v "^$" /vendor/etc/audio_effects_config.xml | grep -v "^ *<!--" | head -n 90 || true'))
print('=== 3. AUDIO SERVICE & SPATIALIZER STATUS ===')
print(sh(t, 'dumpsys audio | grep -iE "spatial|headtracker|Compatible" | head -n 30 || true; echo "---AUDIO FLINGER---"; dumpsys media.audio_flinger | grep -iE "Effect|spatial|chain|deviceEffect|standby|Output thread" | head -n 45 || true'))
print('=== 4. CODEC2 HEVC DECODER HDR10+ / DYNAMIC METADATA ===')
print(root(t, 'ls -la /vendor/etc/media_codecs* /apex/com.android.media.swcodec/etc/* 2>&1 || true; cat /vendor/etc/media_codecs_c2.xml 2>&1 || true; echo "---DUMPSYS MEDIA PLAYER---"; dumpsys media.player | grep -iE "hevc|hdr10|dynamic|p010|main10|profile" | head -n 40 || true'))
print('=== 5. VENDOR SPACE & FILES ===')
print(root(t, 'df -h /vendor /system /data /apex/com.android.hardware.audio 2>&1 || true; ls -la /vendor/lib64/libgbm* /vendor/lib64/hw/gralloc* /vendor/lib64/dri* /vendor/lib64/hw/android.hardware.graphics.composer* /vendor/apex/* /vendor/lib64/android.hardware.media* 2>&1 || true'))
print('=== 6. KERNEL TFA98XX & DRM CONFIG ===')
print(root(t, 'cat /proc/asound/card0/pcm0p/info 2>&1 || true; zcat /proc/config.gz | grep -iE "TFA|SND_SOC_QCOM|DRM_MSM" | head -n 30 || true'))
print('=== 7. AUDIO EFFECTS CONF & POLICY ===')
print(root(t, 'ls -laZ /vendor/etc/audio_effects_config.xml /vendor/etc/audio_policy_configuration.xml /vendor/etc/primary_audio_policy_configuration.xml 2>&1 || true; echo "---"; dumpsys media.audio_policy | grep -iE "speaker|spatial|drc" | head -n 25 || true; echo "---VENDOR BIN HW---"; ls -la /vendor/bin/hw/ 2>&1 || true'))
