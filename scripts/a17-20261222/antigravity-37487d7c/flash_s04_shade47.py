"""Single-variable system_a TWRP flasher for #47 (S04-SHADE47):
  S03 -> S04-SHADE47 on live W02 + current vendor_a (V15/V16/V17/V18).
Usage: python flash_s04_shade47.py <vendor_tag: v15|v16|v17|v18>
"""
import base64, datetime, hashlib, ipaddress, json, msvcrt, re, secrets, struct, subprocess as sp, sys, tempfile, time, zlib
from contextlib import contextmanager
from pathlib import Path

E = Path(r'E:\TB371FC-Repair-1219')
W = Path(r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
ROOT = E / 'live-1221-01a2965a-r6'
PROOF = E / 'live-1221-01a2965a-w08'
ADB = Path(r'E:\android-sdk\platform-tools\adb.exe')
FB = Path(r'E:\android-sdk\platform-tools\fastboot.exe')
OWNER = 'AG-37487d7c'
PIN = json.loads((E / 'live-01a293b9-r4/role03b/.role03b-local').read_text(encoding='utf8'))

BPATH = '/dev/block/by-name/boot_a'
VPATH = '/dev/block/mapper/vendor_a'
SPATH = '/dev/block/mapper/system_a'
BOOT_W02 = (PROOF / 'w02/boot-K2-W02-e3380fad.img', 31670272, 'e3380faddf6ec47aaae78da26ffe0c13ea0e688db4df5c1667724014d32231c7')
SYS_S03  = (ROOT / 'system-media32-hdr10p2-sf10/system-MEDIA32-HDR10P2-SF10-28978187.img', 1329352704, '289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9')
SYS_S04  = (PROOF / 's04-shade47/system-S04-SHADE47-79b9d64c.img', 1329352704, '79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd')

def load_vend(tag):
    h, name = (PROOF / f'{tag}/SHA256SUMS').read_text(encoding='utf8').strip().split()
    f = PROOF / tag / name
    return (f, f.stat().st_size, h)

def utc():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')

def log(*a):
    line = utc() + ' ' + ' '.join(map(str, a))
    print(line, flush=True)
    with (PROOF / 'ag_s04_shade47.log').open('a', encoding='utf8', newline='\n') as f:
        f.write(line + '\n')

def check(cond, msg):
    if not cond:
        raise RuntimeError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def hashfile(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        while c := f.read(4 * 1024 * 1024):
            h.update(c)
    return h.hexdigest()

def js(p):
    return json.loads(Path(p).read_text(encoding='utf-8-sig'))

def own():
    active = [(x['id'], x['owner']) for x in js(E / 'queue.json') if x['state'] == 'active']
    check(all(o in ('', OWNER) for _, o in active), f'other owner active: {active}')

def trusted(s):
    return secrets.compare_digest(sha(bytes.fromhex(PIN['salt']) + s.encode()), PIN['unit'])

def run(args, sec=20):
    p = sp.run(list(map(str, args)), timeout=sec, capture_output=True)
    return p.returncode, (p.stdout + b'\n' + p.stderr).decode('utf8', 'replace').replace('\r', '').strip()

def adb(*args, timeout=20):
    rc, out = run([ADB, *args], timeout)
    check(rc == 0, f'adb {args[:3]} failed rc={rc}: {out[:200]}')
    return out

def rows():
    return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)', adb('devices', '-l'), re.M)

def fastboot():
    rc, out = run([FB, 'devices'], 12)
    check(rc == 0, 'fastboot devices failed')
    return [x.split()[0] for x in out.splitlines() if x.split()[1:2] == ['fastboot']]

def sh(t, cmd, sec=25):
    return adb('-t', str(t), 'shell', cmd, timeout=sec)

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

def gpt(t, android):
    rd = root if android else sh
    dev = '/dev/block/sde'
    sizes = rd(t, 'readlink -f ' + BPATH + '; blockdev --getss ' + dev + '; blockdev --getsize64 ' + dev).splitlines()
    check(sizes[:2] == ['/dev/block/sde11', '4096'] and int(sizes[2]) % 4096 == 0, 'boot dev')
    blocks = int(sizes[2]) // 4096
    def take(i, k):
        b = base64.b64decode(rd(t, f'dd if={dev} bs=4096 skip={i} count={k} 2>/dev/null | base64'))
        check(len(b) == k * 4096, 'GPT len')
        return b
    def table(i):
        buf = take(i, 1)
        size, crc = struct.unpack_from('<II', buf, 12)
        check(buf[:8] == b'EFI PART' and zlib.crc32(buf[:16] + bytes(4) + buf[20:size]) == crc, 'GPT hdr')
        pos, num, width, ecrc = struct.unpack_from('<QIII', buf, 72)
        b = take(pos, (num * width + 4095) // 4096)[:num * width]
        check(zlib.crc32(b) == ecrc, 'GPT entries')
        return b
    a = table(1); check(a == table(blocks - 1), 'GPT pair mismatch')
    labels = {a[i+56:i+128].decode('utf-16-le').strip('\0'): i for i in range(0, len(a), 128)}
    idx = labels['boot_a']; flags = a[idx + 54]; retry = (flags >> 3) & 7
    check(flags & 64 and flags & 4 and not (flags & 128) and retry >= 4, f'GPT flags={flags} retry={retry}')
    log('paired GPT aligned, A active+successful, retries', retry)

def power(t):
    flags = root(t, 'cat /sys/class/typec/port0/{power_role,data_role,power_operation_mode}; cat /sys/class/typec/port0-partner/{supports_usb_power_delivery,accessory_mode};cat /sys/class/drm/card*-DP-*/status;cat /sys/class/udc/*/state;cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online /sys/class/power_supply/pm8150b-usb-observed/online;cat /sys/class/power_supply/tcpm*/voltage_now').splitlines()
    check(flags == ['[sink]', 'host [device]', 'default', 'no', 'none', 'disconnected', 'configured', 'N', '0', '1', '5000000'], f'power flags {flags}')
    bat = root(t, 'cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp,status,health}').splitlines()
    pct, mv, tmp = map(int, bat[:3])
    check(10 <= pct <= 100 and 3650000 <= mv <= 4490000 and 100 <= tmp <= 400 and bat[3] in ('Charging', 'Full', 'Discharging') and bat[4] == 'Good', f'battery {bat}')
    log('direct USB, no dock, 5V, pump off; battery', bat)

def verify_parts(t, vend, sys_item, android=True):
    rd = root if android else sh
    for path, item in [(BPATH, BOOT_W02), (VPATH, vend), (SPATH, sys_item)]:
        _, n, h = item
        out = rd(t, f'set -o pipefail; dd if={path} bs=4096 count={n//4096} 2>/dev/null | sha256sum', 150)
        check(out.split()[0] == h, f'readback mismatch {path}: {out[:80]} != {h}')
        log('verified', path, n, h)

def verify_android(vend, sys_item, tag):
    own()
    u, w, key = pair_info()
    st = root(u, 'bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;bootctl is-slot-bootable 0;getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;getprop ro.build.id;uname -r;blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getsize64 ' + SPATH).splitlines()
    check(st == ['0','0','1','1','orange','1','CP4A.261205.010','6.18.65-tb371fc-android16-firststage','100663296','580661248','1330266112'], f'status {st}')
    gpt(u, True); power(u)
    verify_parts(u, vend, sys_item, True)
    svc = sh(u, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in svc]
    check(not missing, f'missing services {missing}')
    if tag == 's04':
        want_apk = 'c26bfa7a953e7eb3c66b33cc98948c2fd93406a7589495afae39270566951a55'
        got_apk = root(u, 'sha256sum /system/system_ext/priv-app/SystemUI/SystemUI.apk').split()[0]
        check(got_apk == want_apk, f'SystemUI.apk mismatch: {got_apk}')
    log('volume:', sh(u, 'cmd media_session volume --stream 3 --get | tail -n 1'))
    log('PASS android', tag.upper(), 'bootTag', key)
    return u, w, key

def tw_find():
    ds = [(s, t) for s, st, t in rows() if st == 'recovery' and ':' not in s]
    check(len(ds) == 1 and trusted(ds[0][0]), f'twrp not found: {ds}')
    return ds[0][1]

def tw_state(t, vend, sys_item):
    check(tw_find() == t, 'twrp changed')
    ident = sh(t, 'getprop ro.product.device;getprop ro.product.board;getprop ro.twrp.version;getprop ro.boot.slot_suffix;getprop ro.boot.verifiedbootstate').splitlines()
    check(ident == ['TB371FC', 'spinel', '3.7.1_12-0', '_a', 'orange'], f'twrp ident {ident}')
    geom = sh(t, f'blockdev --getsize64 {BPATH};blockdev --getsize64 {VPATH};blockdev --getsize64 {SPATH};blockdev --getro {SPATH}').split()
    check(geom == ['100663296', '580661248', '1330266112', '0'], f'geom {geom}')
    dm = sh(t, 'readlink -f ' + SPATH).split('/')[-1]
    check(re.fullmatch('dm-[0-9]+', dm) and sh(t, f'cat /sys/block/{dm}/dm/name') == 'system_a', 'dm')
    info = sh(t, 'cat /proc/self/mountinfo').splitlines()
    dn = sh(t, f'cat /sys/block/{dm}/dev')
    check(all(s.split()[2] != dn and s.split()[4] not in ('/system', '/system_root') for s in info), 'system mounted')
    check(not sh(t, f'ls -A /sys/block/{dm}/holders'), 'dm busy')
    gpt(t, False)
    verify_parts(t, vend, sys_item, False)

def prepare_system(t, item):
    f, n, h = item
    base = '/tmp/s04-' + h[:12]
    sh(t, f'set -e; mkdir -p {base}; test ! -L {base}; chmod 700 {base}')
    names = []
    with tempfile.TemporaryDirectory(dir=W) as tmp, f.open('rb') as src:
        while b := src.read(64 * 1024 * 1024):
            name = f'piece{len(names):02d}'; path = f'{base}/{name}'
            digest = sha(b)
            file = Path(tmp) / name; file.write_bytes(b)
            adb('-t', str(t), 'push', str(file), path, timeout=90)
            check(sh(t, 'sha256sum ' + path).split()[0] == digest, 'chunk mismatch')
            log('pushed chunk', len(names) + 1, len(b), digest[:12])
            names.append(path)
    dst = f'{base}/system.img'
    sh(t, f'set -e; cat {" ".join(names)} > {dst}')
    check(sh(t, 'stat -c %s ' + dst) == str(n) and sh(t, 'sha256sum ' + dst).split()[0] == h, 'tmpfs full mismatch')
    log('verified tmpfs system.img', n, h)
    return dst

def reconnect(prev):
    start = time.monotonic(); tried = set()
    while time.monotonic() - start < 100:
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
    raise RuntimeError('100s reconnect timeout')

def main():
    vtag = sys.argv[1]
    check(vtag in ('v15', 'v16', 'v17', 'v18'), 'usage: flash_s04_shade47.py v15|v16|v17|v18')
    vend = load_vend(vtag)
    marker = PROOF / 'ag-s04-shade47.attempt'
    with exclusive():
        own()
        check(not marker.exists(), 'ag-s04-shade47.attempt exists')
        check(not fastboot() and not any(st in ('recovery', 'sideload') for _, st, _ in rows()), 'other transport')
        for it in (BOOT_W02, vend, SYS_S03, SYS_S04):
            local(it)
        log('local hashes verified for S04-SHADE47 over', vtag)
        u, w, prev = verify_android(vend, SYS_S03, 's03')
        adb('-t', str(u), 'reboot', 'recovery', timeout=15)
        start = time.monotonic(); t = None
        while time.monotonic() - start < 90:
            if any(st == 'recovery' for _, st, _ in rows()):
                t = tw_find(); tw_state(t, vend, SYS_S03); break
            if fastboot():
                ds = fastboot(); check(len(ds) == 1 and trusted(ds[0]), 'wrong fb')
                check(run([FB, '-s', ds[0], 'reboot', 'recovery'], 15)[0] == 0, 'fb reboot recovery failed')
                s2 = time.monotonic()
                while time.monotonic() - s2 < 90:
                    if any(st == 'recovery' for _, st, _ in rows()):
                        t = tw_find(); tw_state(t, vend, SYS_S03); break
                    time.sleep(0.5)
                break
            time.sleep(0.4)
        check(t is not None, 'no TWRP within 90s')
        log('READY TWRP')
        dst = prepare_system(t, SYS_S04)
        tw_state(t, vend, SYS_S03); own()
        check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == SYS_S04[2], 'staged drift')
        with marker.open('x') as f: f.write(utc() + ' ' + SYS_S04[2])
        log('writing system_a S04-SHADE47', SYS_S04[1], SYS_S04[2])
        out = sh(t, f'set -e; dd if={dst} of={SPATH} bs=1048576 conv=fsync; blockdev --flushbufs {SPATH}; echo SYNC_DONE', 180)
        check('SYNC_DONE' in out, 'sync incomplete')
        verify_parts(t, vend, SYS_S04, False); gpt(t, False)
        log('TWRP exact readback OK; rebooting')
        adb('-t', str(t), 'reboot', timeout=15)
        reconnect(prev)
        verify_android(vend, SYS_S04, 's04')
        (PROOF / 'ag-s04-shade47.receipt.json').write_text(json.dumps(dict(
            boot='W02', vendor=vtag.upper(), system='S04-SHADE47', finished=utc(), readback=True,
            boot_sha=BOOT_W02[2], vendor_sha=vend[2], system_sha=SYS_S04[2],
            rollback_system=SYS_S03[2]
        ), indent=2), encoding='utf8')
        log('VERIFIED S04-SHADE47 ON W02+' + vtag.upper() + '!')

if __name__ == '__main__':
    main()
