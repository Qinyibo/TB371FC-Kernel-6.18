import json, pathlib, sys
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root, sh

p = pathlib.Path(r'E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\install-01\finalscan-1797829173384934200.json')
d = json.loads(p.read_text(encoding='utf8'))
print('=== FINALSCAN ===')
for r in d['runs']:
    c = r['code']
    fmt = [s.strip() for s in r['lines'] if s.startswith(('PLAIN', 'DIRECT', 'FORMAT', 'DECODE'))]
    kms = [x.strip() for x in r['scanout'] if 'format=' in x or ('crtc-pos=' in x and '0x0+0+0' not in x)]
    print(f'{c}: {fmt} | KMS={kms}')

print('\n=== STOCK7 ===')
s = pathlib.Path(r'E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\install-01\stock-AB30-TU03-HWC01-1797829227375985600.json')
sd = json.loads(s.read_text(encoding='utf8'))
for r in sd['runs']:
    kms = [x.strip() for x in r['kms'] if 'format=' in x or ('crtc-pos=' in x and '0x0+0+0' not in x)]
    print(f'{r["code"]}: KMS={kms}')

pair = Pair()
t = pair.u
print('\n=== BACKLIGHT ===')
print(root(t, 'ls -la /sys/class/backlight/ /sys/class/leds/ 2>/dev/null; for f in /sys/class/backlight/*/*; do [ -f "$f" ] && printf "%s=%s\\n" "$f" "$(cat "$f" 2>/dev/null)"; done | head -n 40'))
print('\n=== SF HDR/COLOR ===')
print(sh(t, 'dumpsys SurfaceFlinger | grep -iE "HWC Support|ColorMode|hdrOutputType|displayBrightness|sdrWhite|wideColor|HdrCap|colorTransform|Composition|ClientTarget|MaxLuminance|dataspace" | head -n 50'))
print('\n=== DISPLAY CONFIG ===')
print(sh(t, 'dumpsys display | grep -iE "mSupportedColorModes|mHdrBrightness|mBrightnessNits|supportedHdrTypes|mMaxLuminance|DisplayDeviceConfig|mSdrToHdrRatio|brightness=|mDisplayDeviceConfig" | head -n 45'))
print('\n=== VENDOR/SYSTEM DISPLAY XML ===')
print(root(t, 'find /vendor/etc /product/etc /system/etc -iname "*display*" 2>/dev/null | head -n 40'))
print('\n=== DRM PROPS ===')
print(root(t, 'grep -E "^(crtc|plane|connector)|bpc|GAMMA|DEGAMMA|CTM|COLOR|HDR|colorspace" /sys/kernel/debug/dri/0/state | head -n 40'))
