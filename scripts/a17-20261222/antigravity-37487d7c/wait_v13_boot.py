import hashlib, ipaddress, json, re, secrets, struct, subprocess as sp, time, zlib, base64
from pathlib import Path

E = Path(r'E:\TB371FC-Repair-1219')
PROOF = E / 'live-1221-01a2965a-w08'
ROOT = E / 'live-1221-01a2965a-r6'
SCRATCH = Path(__file__).resolve().parent
ADB = Path(r'E:\android-sdk\platform-tools\adb.exe')
FB = Path(r'E:\android-sdk\platform-tools\fastboot.exe')
PIN = json.loads((E / 'live-01a293b9-r4/role03b/.role03b-local').read_text(encoding='utf8'))

def sha(b): return hashlib.sha256(b).hexdigest()
def hashfile(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        while c := f.read(4*1024*1024): h.update(c)
    return h.hexdigest()
def trusted(s): return secrets.compare_digest(sha(bytes.fromhex(PIN['salt']) + s.encode()), PIN['unit'])
def run(args, sec=20):
    p = sp.run(list(map(str, args)), timeout=sec, capture_output=True)
    return p.returncode, (p.stdout + b'\n' + p.stderr).decode('utf8', 'replace').replace('\r', '').strip()
def rows():
    rc, out = run([ADB, 'devices', '-l'], 10)
    return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)', out, re.M) if rc == 0 else []
def sh(t, cmd, sec=20):
    rc, out = run([ADB, '-t', str(t), 'shell', cmd], sec)
    return rc, out
def root(t, cmd, sec=25):
    p = sp.run([str(ADB), '-t', str(t), 'shell', 'su 0 sh'], input=cmd.encode('utf8'), capture_output=True, timeout=sec)
    return p.returncode, p.stdout.decode('utf8', 'replace').replace('\r', '').strip()

# Trigger reboot from TWRP
rc, out = run([ADB, '-s', '<DEVICE_SERIAL>', 'reboot'], 15)
print('TWRP_REBOOT', rc, out, flush=True)

start = time.monotonic(); tried = set(); seen_u = False
while time.monotonic() - start < 90:
    r = rows()
    u = [(s, t) for s, st, t in r if st == 'device' and ':' not in s and '_adb-tls' not in s]
    if u and trusted(u[0][0]):
        t = u[0][1]
        if not seen_u:
            seen_u = True
            print(f'USB_ONLINE at {round(time.monotonic()-start,1)}s tid={t}', flush=True)
        rc, info = sh(t, 'getprop ro.product.device;getprop sys.boot_completed;getprop ro.boot.slot_suffix;getprop ro.boot.bootreason')
        lines = info.splitlines()
        if len(lines) >= 3 and lines[0] == 'tb371fc' and lines[1] == '1':
            _, en = sh(t, 'settings get global adb_wifi_enabled 2>/dev/null || :')
            _, d_adb = sh(t, 'dumpsys adb 2>/dev/null | grep tls_port || :')
            _, d_ip = sh(t, 'ip -4 addr show wlan0 2>/dev/null || :')
            mp = re.search(r'\btls_port=(\d+)', d_adb)
            mi = re.search(r'\binet ([\d.]+)/', d_ip)
            peers = [q for s, st, q in r if st == 'device' and (':' in s or '_adb-tls' in s)]
            if en == '1' and mp and mi and mp[1] != '5555':
                ep = f'{mi[1]}:{mp[1]}'
                if not peers and ep not in tried:
                    tried.add(ep)
                    rc2, out2 = run([ADB, 'connect', ep], 10)
                    print('TLS_CONNECT', ep, rc2, out2, flush=True)
            if peers or time.monotonic() - start > 60:
                print(f'ANDROID_READY at {round(time.monotonic()-start,1)}s info={lines} peers={len(peers)}', flush=True)
                _, diag = root(t, '''
echo "=== PSTORE ==="
ls -la /sys/fs/pstore/ 2>&1
for f in /sys/fs/pstore/*; do [ -f "$f" ] && { echo "--- $f ---"; head -n 40 "$f"; }; done
echo "=== BOOTREASON ==="
getprop ro.boot.bootreason; getprop sys.boot.reason; getprop sys.boot.reason.last
echo "=== PMIC PON / RESET ==="
dmesg | grep -iE "Power-on reason|Power-off reason|boot|ramoops|pstore|panic|watchdog|ktz|backlight|msm_dpu|ath11k.*err|fail|SMMU" | head -n 45
echo "=== AUDIO XML & WIFI CONF ==="
sha256sum /vendor/etc/audio_effects_config.xml /vendor/etc/wifi/wpa_supplicant_overlay.conf
grep -c "<postprocess>" /vendor/etc/audio_effects_config.xml || true
echo "=== TOMBSTONES ==="
ls -lt /data/tombstones/ | head -n 8
echo "=== LOGCAT DPFrequency ==="
logcat -d -t 500 | grep -c DPFrequency || true
echo "=== WOWLAN ==="
iw phy phy0 wowlan show
echo "=== SERVICES ==="
service list | grep -cE "android.hardware.(usb.IUsb|usb.gadget.IUsbGadget|media.c2.IComponentStore|health.IHealth|audio.core.IModule|graphics.composer3.IComposer|sensors.ISensors|power.IPower|thermal.IThermal|wifi.IWifi|biometrics.fingerprint.IFingerprint|light.ILights)/default|SurfaceFlinger:|battery:|usb:|media.player:|ICameraProvider/internal/0"
echo "=== READBACKS ==="
dd if=/dev/block/by-name/boot_a bs=4096 count=7732 2>/dev/null | sha256sum
dd if=/dev/block/mapper/vendor_a bs=4096 count=27283 2>/dev/null | sha256sum
dd if=/dev/block/mapper/system_a bs=4096 count=324549 2>/dev/null | sha256sum
echo "=== VOL/WAKE ==="
dumpsys power | grep -m 1 mWakefulness=
echo "=== DONE ==="
''', 60)
                print(diag, flush=True)
                raise SystemExit(0)
    time.sleep(0.5)
rc, fb = run([FB, 'devices'], 10)
print('TIMEOUT_90S fb=', fb, 'rows=', rows(), flush=True)
raise SystemExit(1)
