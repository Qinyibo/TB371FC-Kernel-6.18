import sys
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root
d = Pair(); t = d.u
print('=== CODEC2 LIBS ON TABLET ===')
print(root(t, 'ls -la /vendor/lib64/libv4l2_codec2* /vendor/bin/hw/android.hardware.media.c2* 2>&1 || true'))
print('=== AUDIO APEX LIB64 ===')
print(root(t, 'ls -la /apex/com.android.hardware.audio/lib64/ | head -n 45'))
print('=== LINKER CONFIG FOR com.android.hardware.audio ===')
print(root(t, 'grep -n -A 35 "\\[vendor\\]" /linkerconfig/ld.config.txt 2>/dev/null | head -n 40 || true; echo "---AUDIO APEX---"; grep -n -A 40 "com_android_hardware_audio" /linkerconfig/com.android.hardware.audio/ld.config.txt 2>/dev/null | head -n 45 || ls -la /linkerconfig/com.android.hardware.audio/ 2>&1 || true'))
print('=== VENDOR LINKER NAMESPACE CHECK ===')
print(root(t, 'cat /linkerconfig/com.android.hardware.audio/ld.config.txt 2>/dev/null | grep -n -C 5 "soundfx\|vendor/lib64\|default" | head -n 60 || true'))
print('=== CHECK /vendor/etc/audio_effects_config.xml SHA ===')
print(root(t, 'sha256sum /vendor/etc/audio_effects_config.xml'))
