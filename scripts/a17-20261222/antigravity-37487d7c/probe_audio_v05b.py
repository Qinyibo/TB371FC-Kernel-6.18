"""Quick live check of AudioFlinger/audioserver effect registry and EffectFactory binder."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
t = d.u
cmds = [
    ('AUDIO_EFFECT_XML_CHECK', 'cat /vendor/etc/audio_effects_config.xml | grep -E "spatial|dynamics|deviceEffects|AUDIO_DEVICE"'),
    ('IFACTORY_CHECK', 'service check android.hardware.audio.effect.IFactory/default; dumpsys media.audio_flinger | grep -i -E "effect|library|uuid|spatial|dynamic" | head -n 40 || true'),
    ('LOGCAT_BUFS', 'logcat -d -b system,main | grep -iE "592|593|594|AHAL_Effect|AudioSvc.Spatial|EffectConfig" | head -n 60 || true'),
    ('AUDIO_FIND_XML', 'find /vendor /system /system_ext /product /apex -maxdepth 4 -name "*audio_effect*" 2>/dev/null || true'),
    ('SPATIAL_SETTINGS', 'dumpsys audio | grep -i -C 4 "Spatial audio" || true'),
    ('POLICY_EFFECTS', 'dumpsys media.audio_policy | grep -i -C 5 -E "effect|spatial" | head -n 40 || true'),
    ('LOGCAT_593_EXACT', 'logcat -d | grep -E "^[0-9-]+ [0-9:.]+ +59[23] " | head -n 60 || true'),
]
for label, cmd in cmds:
    print(f'=== {label} ===')
    print(root(t, cmd))
