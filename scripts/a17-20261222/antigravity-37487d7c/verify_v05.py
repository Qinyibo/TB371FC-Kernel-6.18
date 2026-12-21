"""Live verification of V05 Audio Stage B (spatializer + speaker dynamics_processing)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import root, sh, Pair, check

d = Pair()
t = d.u
out = {}
out['bootTag'] = d.key
out['audio_pids'] = root(t, 'pidof audioserver android.hardware.audio.service-aidl.example android.hardware.audio.effect.service-aidl.example 2>&1 || true')
out['ps_audio'] = root(t, 'ps -A -o PID,USER,NAME | grep -iE "audio|sound" || true')
out['xml_stat'] = root(t, 'ls -laZ /vendor/etc/audio_effects_config.xml; sha256sum /vendor/etc/audio_effects_config.xml')
out['dumpsys_spatializer'] = root(t, 'dumpsys audio | grep -i -E "spatial|mHasSpatial|Spatializer" | head -n 40 || true')
out['dumpsys_flinger_effects'] = root(t, 'dumpsys media.audio_flinger | grep -i -C 6 -E "Device Effect|dynamics|spatializer|Effect Chain" | head -n 60 || true')
out['dumpsys_media_audio_policy'] = root(t, 'dumpsys media.audio_policy | grep -i -C 4 -E "speaker|dynamics|effect" | head -n 30 || true')
out['logcat_effect'] = root(t, 'logcat -d | grep -i -E "EffectConfig|AHAL_Effect|spatializer|dynamics_processing|audio_effects" | tail -n 50 || true')
out['crashes'] = root(t, 'logcat -d -b crash | tail -n 30 || true')
out['tombstones'] = root(t, 'ls -lt /data/tombstones/ 2>/dev/null | head -n 8 || true')
out['hdr_prop'] = root(t, 'getprop ro.surface_flinger.has_HDR_display; getprop ro.surface_flinger.has_wide_color_display')
out['c2_hevc_before'] = root(t, 'dumpsys media.player | grep -A 22 "c2.v4l2.hevc.decoder" | head -n 30 || true')
out['c2_sw_hevc'] = root(t, 'dumpsys media.player | grep -A 22 "c2.android.hevc.decoder" | head -n 30 || true')
out['apex_list'] = root(t, 'ls -laZ /vendor/apex/com.android.hardware.audio.apex /apex/com.android.hardware.audio/lib64/soundfx/ 2>&1 || true')
out['audio_linker'] = root(t, 'grep -n -C 5 "permitted.paths" /linkerconfig/com.android.hardware.audio/ld.config.txt 2>&1 | head -n 30 || true')

out_path = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch\v05_live_verify.json')
out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding='utf8')
for k, v in out.items():
    print(f'=== {k} ===')
    print(v)
