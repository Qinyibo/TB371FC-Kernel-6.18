import json, pathlib, sys
sys.path.insert(0, r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
from pad import Pair, root, sh

d = Pair(); t = d.u
print('output_bpc:', root(t, 'cat /sys/kernel/debug/dri/0/DSI-1/output_bpc || true'))
print('vrr_range:', root(t, 'cat /sys/kernel/debug/dri/0/DSI-1/vrr_range || true'))
print('DSI-1/panel:', root(t, 'ls -la /sys/kernel/debug/dri/0/DSI-1/panel || true'))
print('dri/0/debug:', root(t, 'ls -la /sys/kernel/debug/dri/0/debug || true'))
print('dri/0/debug/core_irq? etc:', root(t, 'find /sys/kernel/debug/dri/0/debug -maxdepth 2 | head -n 40 || true'))
print('PROPS:')
print(sh(t, 'getprop | grep -iE "hdr|color|hwc[.]drm|surface_flinger|wcg|wide_color" || true'))

s = pathlib.Path(r'E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\install-01\stock-AB30-TU03-HWC01-1797829227375985600.json')
sd = json.loads(s.read_text(encoding='utf8'))
print('\n=== STOCK7 LINES SUMMARY ===')
for r in sd['runs']:
    interesting = [x for x in r['lines'] if any(k in x for k in ('ROUTE', 'FORMAT', 'SURFACE', 'COLOR', 'VK_AHB', 'END_ID', 'MAGENTA'))][:6]
    print(r['code'], interesting)
