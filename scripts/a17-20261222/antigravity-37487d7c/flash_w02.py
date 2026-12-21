"""Single-variable boot_a Fastboot flash for #08D: W01 + V12 + S03 -> W02 + V12 + S03.
Owner: AG-37487d7c.
"""
import base64, datetime, hashlib, ipaddress, json, re, secrets, struct, subprocess as sp, sys, time, zlib
from pathlib import Path
from contextlib import contextmanager
import msvcrt

E = Path(r'E:\TB371FC-Repair-1219')
ROOT = E / 'live-1221-01a2965a-r6'
PROOF = E / 'live-1221-01a2965a-w08'
ADB = Path(r'E:\android-sdk\platform-tools\adb.exe')
FB = Path(r'E:\android-sdk\platform-tools\fastboot.exe')
OWNER = 'AG-37487d7c'
PIN = json.loads((E / 'live-01a293b9-r4/role03b/.role03b-local').read_text(encoding='utf8'))

BPATH = '/dev/block/by-name/boot_a'
VPATH = '/dev/block/mapper/vendor_a'
SPATH = '/dev/block/mapper/system_a'
CFG = '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3'
KID = '80a692594609c249de315b7534a968bc15a1ee26'
WIFI_CONF = '/vendor/etc/wifi/wpa_supplicant_overlay.conf'
WIFI_SHA = 'b0cfcf22ddb73d115a1316ae22fd7da1b410ea61d56d9fa5a766cb73f227fdfd'

BOOT_W01 = (PROOF / 'w01/boot-K2-W01-e10d2031.img', 31670272, 'e10d20310f07256bd2d9ddf6fe594c9600bdbaebc801e1437349f1ef3361c5db')
VEND_V12 = (PROOF / 'v12e/vendor-V12-WOW-aa429701.img', 111751168, 'aa4297019b605f5e32cde3be6e6e7be8569ec4584e868ddc05490428aae5578d')
SYS_S03  = (ROOT / 'system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img', 1329352704, '289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9')

W2M = json.loads((PROOF / 'w02/manifest.json').read_text(encoding='utf8'))
BOOT_W02 = (PROOF / 'w02' / W2M['file'], W2M['bytes'], W2M['sha256'])

def utc(): return datetime.datetime.now().astimezone().isoformat(timespec='seconds')
def log(*a):
    line = utc() + ' ' + ' '.join(map(str, a))
    print(line, flush=True)
    with (PROOF / 'ag_w02.log').open('a', encoding='utf8', newline='\n') as f:
        f.write(line + '\n')
def check(cond, msg):
    if not cond: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def hashfile(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        while c := f.read(4 * 1024 * 1024): h.update(c)
    return h.hexdigest()
def js(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def own():
    active = [(x['id'], x['owner']) for x in js(E / 'queue.json') if x['state'] == 'active']
    check(active == [('08D', OWNER)], f'owner mismatch: {active}')
def trusted(s):
    return secrets.compare_digest(sha(bytes.fromhex(PIN['salt']) + s.encode()), PIN['unit'])
def run(args, sec=25):
    p = sp.run(list(map(str, args)), timeout=sec, capture_output=True)
    return p.returncode, (p.stdout + b'\n' + p.stderr).decode('utf8', 'replace').replace('\r', '').strip()
def adb(*args, timeout=20):
    rc, out = run([ADB, *args], timeout)
    check(rc == 0, f'adb {args[:3]} rc={rc}: {out[:200]}')
    return out
def rows():
    return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)', adb('devices', '-l'), re.M)
def fastboot():
    rc, out = run([FB, 'devices'], 12)
    check(rc == 0, 'fastboot devices failed')
    return [x.split()[0] for x in out.splitlines() if x.split()[1:2] == ['fastboot']]
def sh(t, cmd, sec=25): return adb('-t', str(t), 'shell', cmd, timeout=sec)
def root(t, cmd, sec=25):
    p = sp.run([str(ADB), '-t', str(t), 'shell', 'su 0 sh'],
               input=cmd.replace('\r\n', '\n').encode('utf8'), capture_output=True, timeout=sec)
    out = p.stdout.decode('utf8', 'replace').replace('\r', '').strip()
    err = p.stderr.decode('utf8', 'replace').replace('\r', '').strip()
    check(p.returncode == 0, f'root rc={p.returncode} err={err[:200]} out={out[:200]}')
    return out
@contextmanager
def exclusive():
    with (ROOT / 'install-01/.device.lock').open('a+b') as f:
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        try: yield
        finally: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
def local(item):
    f, n, h = item
    check(not f.is_symlink() and f.stat().st_size == n and n % 4096 == 0 and hashfile(f) == h, 'local hash ' + f.name)
def pair_info():
    r = rows()
    u = [(s, t) for s, st, t in r if st == 'device' and ':' not in s and '_adb-tls' not in s]
    w = [(s, t) for s, st, t in r if st == 'device' and (':' in s or '_adb-tls' in s)]
    check(len(u) == 1 and trusted(u[0][0]) and len(w) == 1, f'expected USB+TLS pair, got {r}')
    def ident(t):
        return sh(t, 'getprop ro.product.device;getprop ro.serialno;cat /proc/sys/kernel/random/boot_id;getprop sys.boot_completed;getprop ro.boot.slot_suffix').splitlines()
    iu, iw = ident(u[0][1]), ident(w[0][1])
    check(iu[0] == 'tb371fc' and trusted(iu[1]) and iu[:3] == iw[:3] and iu[-1] == '_a' and iw[-1] == '_a', f'pair mismatch {iu} {iw}')
    return u[0][1], w[0][1], sha(iu[2].encode())[:12]
def gpt(t):
    dev = '/dev/block/sde'
    sizes = root(t, 'readlink -f ' + BPATH + '; blockdev --getss ' + dev + '; blockdev --getsize64 ' + dev).splitlines()
    check(sizes[:2] == ['/dev/block/sde11', '4096'], 'boot dev')
    blocks = int(sizes[2]) // 4096
    def take(i, k):
        b = base64.b64decode(root(t, f'dd if={dev} bs=4096 skip={i} count={k} 2>/dev/null | base64'))
        check(len(b) == k * 4096, 'GPT len'); return b
    def table(i):
        buf = take(i, 1); size, crc = struct.unpack_from('<II', buf, 12)
        check(buf[:8] == b'EFI PART' and zlib.crc32(buf[:16] + bytes(4) + buf[20:size]) == crc, 'GPT hdr')
        pos, num, width, ecrc = struct.unpack_from('<QIII', buf, 72)
        b = take(pos, (num * width + 4095) // 4096)[:num * width]
        check(zlib.crc32(b) == ecrc, 'GPT entries'); return b
    a = table(1); check(a == table(blocks - 1), 'GPT pair mismatch')
    labels = {a[i+56:i+128].decode('utf-16-le').strip('\0'): i for i in range(0, len(a), 128)}
    flags = a[labels['boot_a'] + 54]; retry = (flags >> 3) & 7
    check(flags & 64 and flags & 4 and not (flags & 128) and retry >= 4, f'GPT flags={flags} retry={retry}')
    log('paired GPT aligned, A active+successful, retries', retry)
    return retry
def power(t):
    flags = root(t, 'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode}; cat /sys/class/typec/port0-partner/{supports_usb_power_delivery,accessory_mode};cat /sys/class/drm/card*-DP-*/status;cat /sys/class/udc/*/state;cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online /sys/class/power_supply/pm8150b-usb-observed/online;cat /sys/class/power_supply/tcpm*/voltage_now').splitlines()
    check(flags == ['[sink]', 'host [device]', 'default', 'no', 'none', 'disconnected', 'configured', 'N', '0', '1', '5000000'], f'power flags {flags}')
    bat = root(t, 'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp,status,health}').splitlines()
    pct, mv, tmp = map(int, bat[:3])
    check(10 <= pct <= 100 and 3650000 <= mv <= 4490000 and 100 <= tmp <= 400 and bat[3] in ('Charging', 'Full', 'Discharging') and bat[4] == 'Good', f'battery {bat}')
    log('direct USB, no dock, 5V, pump off; battery', bat)
def verify_parts(t, boot_item):
    for path, item in [(BPATH, boot_item), (VPATH, VEND_V12), (SPATH, SYS_S03)]:
        _, n, h = item
        out = root(t, f'set -o pipefail; dd if={path} bs=4096 count={n//4096} 2>/dev/null | sha256sum', 90)
        check(out.split()[0] == h, f'readback mismatch {path}: {out[:80]} != {h}')
        log('verified', path, n, h)
def verify_android(boot_item, mod_manifest, label):
    own()
    u, w, key = pair_info()
    st = root(u, 'bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;bootctl is-slot-bootable 0;getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;getprop ro.build.id;uname -r;blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getsize64 ' + SPATH).splitlines()
    check(st == ['0','0','1','1','orange','1','CP4A.261205.010','6.18.65-tb371fc-android16-firststage','100663296','580661248','1330266112'], f'status {st}')
    gpt(u); power(u)
    check(root(u, 'zcat /proc/config.gz|sha256sum').split()[0] == CFG, 'cfg')
    b = base64.b64decode(root(u, 'base64 /sys/kernel/notes'))
    i = 0; kid = None
    while i + 12 <= len(b):
        n, m, k = struct.unpack_from('<III', b, i); i += 12
        name = b[i:i+n].strip(b'\0'); i += (n + 3) & ~3
        payload = b[i:i+m]; i += (m + 3) & ~3
        if name == b'GNU' and k == 3: kid = payload.hex(); break
    check(kid == KID, f'kid {kid}')
    mods = js(mod_manifest)
    ids = js(ROOT / 'gc/live.json')['runningModules']
    for name in ('ath11k', 'ath11k_pci', 'mac80211', 'cfg80211', 'tcpm'):
        ids[name] = mods[name + '.ko']['buildId']
    for k, v in ids.items():
        got = ''.join(root(u, f'od -An -tx1 -j16 /sys/module/{k}/notes/.note.gnu.build-id').split())
        check(got == v, f'module {k}: {got} != {v}')
    root(u, 'test -e /sys/class/net/wlan0/device/of_node/wakeup-source')
    check(root(u, f'sha256sum {WIFI_CONF}').split()[0] == WIFI_SHA, 'wifi conf')
    verify_parts(u, boot_item)
    svc = sh(u, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in svc]
    check(not missing, f'missing services {missing}')
    wow = root(u, 'iw phy phy0 wowlan show')
    log('WoWLAN live:', wow.replace('\n', ' | '))
    log('PASS android', label, 'ath11k', ids['ath11k'], 'bootTag', key)
    return u, w, key
def fb_var(s, k):
    rc, out = run([FB, '-s', s, 'getvar', k], 12)
    m = re.search(r'^(?:\(bootloader\)\s*)?' + re.escape(k) + r':\s*(\S+)', out, re.M | re.I)
    check(rc == 0 and m, f'getvar {k}: {out}')
    return m[1]
def fbgate():
    ds = fastboot(); check(len(ds) == 1 and trusted(ds[0]), f'fastboot {ds}')
    s = ds[0]; check(fb_var(s, 'serialno') == s, 'serial')
    fields = 'product is-userspace unlocked current-slot slot-successful:a slot-unbootable:a slot-retry-count:a partition-size:boot_a battery-voltage battery-soc-ok'.split()
    a = [fb_var(s, k) for k in fields]; log('bootloader', dict(zip(fields, a)))
    check(a[:6] == ['spinel', 'no', 'yes', 'a', 'yes', 'no'] and int(a[6], 0) >= 4, f'fb gate {a}')
    check(int(a[7], 0) == 100663296 and 3650 <= int(a[8], 0) <= 4490 and a[9] == 'yes', f'fb bat {a}')
    return s
def reconnect(prev):
    start = time.monotonic(); tried = set()
    while time.monotonic() - start < 90:
        r = rows()
        u = [(s, t) for s, st, t in r if st == 'device' and ':' not in s and '_adb-tls' not in s]
        if u:
            check(len(u) == 1 and trusted(u[0][0]), 'wrong usb')
            t = u[0][1]
            k = sh(t, 'getprop ro.product.device;getprop ro.serialno;cat /proc/sys/kernel/random/boot_id;getprop sys.boot_completed;getprop ro.boot.slot_suffix').splitlines()
            check(k[0] == 'tb371fc' and trusted(k[1]) and sha(k[2].encode())[:12] != prev and k[-1] == '_a', 'wrong boot')
            if sh(t, 'settings get global adb_wifi_enabled 2>/dev/null || :') == '1':
                mp = re.search(r'\btls_port=(\d+)', sh(t, 'dumpsys adb 2>/dev/null | grep tls_port || :'))
                mi = re.search(r'\binet ([\d.]+)/', sh(t, 'ip -4 addr show wlan0 2>/dev/null || :'))
                if mp and mi and 1024 < int(mp[1]) <= 65535 and mp[1] != '5555' and ipaddress.ip_address(mi[1]).is_private:
                    ep = f'{mi[1]}:{mp[1]}'
                    peers = [q for s, st, q in r if st == 'device' and (s == ep or ('_adb-tls-connect.' in s and k[1] in s))]
                    if not peers and ep not in tried:
                        tried.add(ep); rc, out = run([ADB, 'connect', ep], 10); log('connect', ep, rc, out)
                    if peers and k[3] == '1' and root(t, 'bootctl is-slot-marked-successful 0 || :') == '1':
                        log('dual ADB + boot_completed + successful A in', round(time.monotonic()-start, 1), 's')
                        return
        time.sleep(0.5)
    raise RuntimeError('90s reconnect timeout (check screen; do NOT re-flash)')
def main():
    marker = PROOF / 'ag-b02.attempt'
    with exclusive():
        own()
        check(not marker.exists(), 'ag-b02.attempt exists')
        check(not fastboot() and not any(st in ('recovery', 'sideload') for _, st, _ in rows()), 'other transport')
        for it in (BOOT_W01, BOOT_W02, VEND_V12, SYS_S03): local(it)
        check(W2M['crcCount'] == 6904 and W2M['emptyRoundTrip'] and W2M['repeat'] and W2M['bootModules'] == 106 and W2M['vendorModules'] == 15, 'w02 manifest')
        log('local hashes and w02 manifest verified')
        u, w, prev = verify_android(BOOT_W01, PROOF / 'w01/modules.json', 'W01+V12')
        log('rebooting to bootloader for W02')
        adb('-t', str(u), 'reboot', 'bootloader', timeout=15)
        start = time.monotonic(); s = None
        while time.monotonic() - start < 90:
            if fastboot(): s = fbgate(); break
            time.sleep(0.4)
        check(s is not None, 'no fastboot within 90s')
        local(BOOT_W02); own(); check(fastboot() == [s], 'fb peer drifted')
        with marker.open('x') as f: f.write(utc() + ' ' + BOOT_W02[2])
        log('single boot_a write W02', BOOT_W02[1], BOOT_W02[2])
        rc, out = run([FB, '-s', s, 'flash', 'boot_a', BOOT_W02[0]], 80)
        out = out.replace(s, '[unit]')
        log('fastboot flash rc=', rc, out)
        check(rc == 0 and out.count("Sending 'boot_a'") == 1 and out.count("Writing 'boot_a'") == 1, 'uncertain fastboot result')
        check(not re.search('Erasing|Setting current.slot|Switching slot', out, re.I), 'unexpected fb action')
        check(fastboot() == [s] and fb_var(s, 'current-slot') == 'a' and fb_var(s, 'slot-unbootable:a') == 'no', 'post-write fb check')
        check(run([FB, '-s', s, 'reboot'], 15)[0] == 0, 'fastboot reboot failed')
        log('rebooted; monitoring 90s')
        reconnect(prev)
        verify_android(BOOT_W02, PROOF / 'w02/modules.json', 'W02+V12')
        (PROOF / 'ag-b02.receipt.json').write_text(json.dumps(dict(
            boot='W02', vendor='V12', system='S03', finished=utc(), readback=True,
            boot_sha=BOOT_W02[2], vendor_sha=VEND_V12[2], system_sha=SYS_S03[2],
            rollback_boot=BOOT_W01[2], ath11k=W2M['ath11k']
        ), indent=2), encoding='utf8')
        log('VERIFIED W02 ON V12+S03!')
if __name__ == '__main__':
    main()
