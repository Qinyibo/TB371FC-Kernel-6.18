import sys
from pathlib import Path

sys.path.insert(0, r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
from boot_flash import Pair, root, sh

d = Pair()
t = d.u
out = []
out.append('=== PROP ===')
out.append(sh(t, 'getprop ro.audio.spatializer_enabled; getprop ro.audio.monitorRotation'))
out.append('=== AUDIO SERVICES PIDS ===')
out.append(sh(t, "ps -A -o PID,NAME | grep -E 'audioserver|audio\\.effect|audio\\.service|media\\.codec|surfaceflinger' || true"))
out.append('=== DUMPSYS AUDIO SPATIALIZER ===')
out.append(sh(t, "dumpsys audio | grep -i -A 22 -E 'Spatializer|mHasSpatializer|Device Effects' || true"))
out.append('=== DUMPSYS AUDIO_FLINGER DEVICE EFFECTS ===')
out.append(sh(t, "dumpsys media.audio_flinger | grep -i -A 25 -E 'Device Effects|Effect chain|dynamics_processing|Spatializer' || true"))
out.append('=== DUMPSYS AUDIO_POLICY SPATIALIZER ===')
out.append(sh(t, "dumpsys media.audio_policy | grep -i -C 6 -E 'spatializ|CARD_0_DEV_0|dynamics' || true"))
out.append('=== TOMBSTONES ===')
out.append(root(t, 'ls -lt /data/tombstones 2>/dev/null | head -n 6 || true'))
out.append('=== MEDIA.PLAYER HEVC HDR10+ CHECK ===')
out.append(sh(t, "dumpsys media.player | grep -A 3 -E 'c2\\.v4l2\\.hevc\\.decoder|Main10HDR10Plus' || true"))
out.append('=== LOGCAT AUDIO EFFECT / SPATIALIZER ERRORS ===')
out.append(sh(t, "logcat -d | grep -i -E 'spatializer|dynamics_processing|audio_effects|EffectConfig|AudioPolicyEffects' | tail -n 60 || true"))
out.append('=== SCREEN & VOL CHECK ===')
out.append(sh(t, "dumpsys power | grep -E 'mWakefulness=|Display Power:' | head -n 4; settings get system volume_music_speaker"))
text = '\n'.join(out)
p = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch\v07_live_verify.txt')
p.write_text(text, encoding='utf8')
print('WROTE', p, len(text))
