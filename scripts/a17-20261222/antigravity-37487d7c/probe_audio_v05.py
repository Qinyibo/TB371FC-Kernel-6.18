"""Diagnose why V05 spatializer and deviceEffects did not activate."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, Pair

d = Pair()
t = d.u
cmds = [
    ('VENDOR_APEX_ETC', 'ls -la /apex/com.android.hardware.audio/etc/ /vendor/etc/*effect* 2>&1 || true'),
    ('PROPS', 'getprop | grep -iE "audio|effect|spatial|dolby" | sort || true'),
    ('PID_593_LOG', 'logcat -d --pid=593 2>&1 | head -n 80 || true'),
    ('PID_594_LOG_EFF', 'logcat -d --pid=594 2>&1 | grep -iE "effect|spatial|xml|config|fail|err" | head -n 80 || true'),
    ('FLINGER_FULL_HEAD', 'dumpsys media.audio_flinger | head -n 45 || true'),
    ('FLINGER_DUMPS_DEV', 'dumpsys media.audio_flinger | tail -n 60 || true'),
    ('AUDIO_EFF_CMD', 'lshal 2>&1 | grep -i effect || true'),
    ('EFFECT_SERVICE_DUMP', 'dumpsys android.hardware.audio.effect.IFactory/default 2>&1 | head -n 60 || true'),
    ('POLICY_DEV_EFFECT', 'service list | grep -i audio || true'),
    ('DMESG_AUDIO', 'dmesg | grep -iE "tfa|sound|audio|q6" | tail -n 20 || true'),
    ('AUDIO_SVC_LOG', 'logcat -d | grep -iE "AudioSvc\\.Spatial|EffectsFactory|EffectConfig|parseEffect|skipping|deviceEffect|AudioFlinger.*effect" | head -n 60 || true'),
    ('AUDIO_POLICY_XML', 'ls -la /vendor/etc/*audio* 2>&1 || true'),
    ('SPATIAL_CMD', 'cmd audio 2>&1 | head -n 20 || true'),
]
for label, cmd in cmds:
    print(f'=== {label} ===')
    print(root(t, cmd))
