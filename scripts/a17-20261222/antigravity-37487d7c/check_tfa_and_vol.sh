#!/bin/sh
set -u
KO=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/snd-soc-tfa98xx.ko
W=/var/tmp/role47-01a293b9/ubuntu/work
echo "=== 1. snd-soc-tfa98xx.ko tfa98xx_dai ==="
nm -n "$KO" | grep -iE 'dai|format|tfa98xx_pcm|playback' | head -n 30
python3 - "$KO" <<'PY'
import subprocess, re, sys
ko = sys.argv[1]
out = subprocess.check_output(['readelf', '-s', ko], text=True)
syms = [l for l in out.splitlines() if 'tfa98xx_dai' in l]
print('SYMS:', syms)
# Dump rodata/data around tfa98xx_dai
obj = subprocess.check_output(['objdump', '-s', '-j', '.data', ko], text=True)
print('DATA_LEN:', len(obj))
# Find tfa98xx_dai symbol via objdump -t
tout = subprocess.check_output(['objdump', '-t', ko], text=True)
for l in tout.splitlines():
    if 'dai' in l.lower():
        print('T:', l)
PY
objdump -d "$KO" | grep -A 35 '<tfa98xx_startup>:' | head -n 36 || true
echo "=== 2. AudioFlinger isVolumeControl & EffectModule::setVolume ==="
grep -rn -C 4 "isVolumeControl\|setVolume(" "$W/frameworks/av/services/audioflinger/EffectChain.cpp" "$W/frameworks/av/services/audioflinger/Effects.cpp" 2>/dev/null | head -n 55
echo "=== 3. Check EffectImpl.cpp for setVolume ==="
grep -rn -C 3 "volumeStereo\|setVolume" "$W/hardware/interfaces/audio/aidl/default/EffectImpl.cpp" 2>/dev/null | head -n 30 || true
