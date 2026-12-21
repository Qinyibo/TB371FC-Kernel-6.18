import sys
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root
d = Pair(); t = d.u
print('=== /linkerconfig/com.android.hardware.audio/ld.config.txt (first 110 lines) ===')
print(root(t, 'head -n 110 /linkerconfig/com.android.hardware.audio/ld.config.txt'))
print('=== check vendor/default in com.android.hardware.audio ld.config.txt ===')
print(root(t, 'grep -n -E "section|namespace\\.default\\.search|namespace\\.default\\.permitted|namespace\\.vendor|link\\.vendor|soundfx|allow_all" /linkerconfig/com.android.hardware.audio/ld.config.txt | head -n 60 || true'))
print('=== check /vendor/lib64/soundfx permissions in file_contexts (live system) ===')
print(root(t, 'grep -E "soundfx|audio_effects" /system/etc/selinux/plat_file_contexts /vendor/etc/selinux/vendor_file_contexts 2>/dev/null || true'))
print('=== check mediaserver/audioserver & audio HAL PIDs ===')
print(root(t, 'ps -A -o PID,NAME | grep -E "audio|media\\.c2" || true'))
