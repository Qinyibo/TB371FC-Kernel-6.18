"""Loop ACK->ACK on W08-XRAY3 until apexd-bootstrap failure writes TB371FC_RBT_DUMP to sde54 (also checks pstore)."""
import datetime, pathlib, re, subprocess as sp, sys, time

ADB = r'E:\android-sdk\platform-tools\adb.exe'
FB = r'E:\android-sdk\platform-tools\fastboot.exe'
SERIAL = '<DEVICE_SERIAL>'
OUT = pathlib.Path(r'E:\TB371FC-Repair-1219\live-1221-01a2965a-w08\hang-diag')

def ts():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')

def adb(*args, timeout=20):
    return sp.run([ADB, *args], capture_output=True, text=True, timeout=timeout, errors='replace')

def root(cmd, timeout=25):
    p = sp.run([ADB, '-s', SERIAL, 'shell', 'su 0 sh'],
               input=cmd.replace('\r\n', '\n'), text=True, capture_output=True, timeout=timeout, errors='replace')
    return p.returncode, p.stdout.replace('\r', '').strip(), p.stderr.replace('\r', '').strip()

def usb_present():
    return bool(re.search(rf'^{re.escape(SERIAL)}\s+device\b', adb('devices', timeout=10).stdout, re.M))

def fb_present():
    return bool(re.search(rf'^{re.escape(SERIAL)}\s+fastboot\b', sp.run([FB, 'devices'], capture_output=True, text=True, timeout=10).stdout, re.M))

def check_sde54(tag):
    p = sp.run([ADB, '-s', SERIAL, 'exec-out', 'su 0 dd if=/dev/block/sde54 bs=4096 count=128 2>/dev/null'],
               capture_output=True, timeout=30)
    if p.stdout.startswith(b'TB371FC_RBT_DUMP'):
        out_bin = OUT / f'w08x3_{tag}.bin'
        out_txt = OUT / f'w08x3_{tag}.txt'
        out_bin.write_bytes(p.stdout)
        txt = p.stdout[128:].rstrip(b'\0').decode('utf8', 'replace')
        out_txt.write_text(txt, encoding='utf8')
        print(f'CAPTURED RBT DUMP! {out_txt} ({len(txt)} chars)', flush=True)
        print('HEADER:', repr(p.stdout[:128].decode('utf8', 'replace').strip()), flush=True)
        print('=== KEY LINES ===', flush=True)
        for line in txt.splitlines():
            if any(k in line for k in ('W08_', 'bogus i_mode', 'apexd', 'ctl_0', 'ctl:1', 'Sector size 0', 'Mode Sense: 00 00', 'Asking for cache', 'critical target', 'INQUIRY result', 'secilc', 'Oops', 'BUG', 'panic', 'reboot', 'erofs', 'MHI_CB', 'HTT')):
                print(line, flush=True)
        return True
    return False

def check_pstore(tag):
    rc, out, _ = root('ls -A /sys/fs/pstore 2>/dev/null; for f in /sys/fs/pstore/*; do [ -f "$f" ] && echo "=== $f ===" && cat "$f"; done', 20)
    if out:
        p = OUT / f'w08x3_pstore_{tag}.txt'
        p.write_text(out, encoding='utf8')
        print(f'CAPTURED PSTORE! {p} ({len(out)} chars)', flush=True)
        print(out[-4000:], flush=True)
        return True
    return False

def main():
    max_n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    for i in range(1, max_n + 1):
        _, b0, _ = root('cat /proc/sys/kernel/random/boot_id')
        print(f'[{i}/{max_n}] {ts()} pre={b0[:8]}', flush=True)
        adb('-s', SERIAL, 'reboot', timeout=15)
        t0 = time.monotonic(); ok = False; up = ''; reason = ''; saw_fb = False
        time.sleep(3)
        while time.monotonic() - t0 < 150:
            if not saw_fb and fb_present():
                saw_fb = True
                print(f'   saw fastboot at {time.monotonic()-t0:.1f}s -> fastboot reboot', flush=True)
                sp.run([FB, '-s', SERIAL, 'reboot'], timeout=15)
                time.sleep(4)
                continue
            if usb_present():
                try:
                    rc, out, _ = root('cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /proc/uptime; getprop ro.boot.bootreason', 10)
                    ls = out.splitlines()
                    if rc == 0 and len(ls) >= 4 and ls[0] and ls[0] != b0 and ls[1] == '1':
                        ok = True; up = ls[2]; reason = ls[3]; break
                except Exception:
                    pass
            time.sleep(0.8)
        dt = time.monotonic() - t0
        if not ok:
            print(f'[{i}/{max_n}] HARD TIMEOUT >150s!', flush=True); raise SystemExit(2)
        print(f'[{i}/{max_n}] dt={dt:.1f}s up={up} fb={saw_fb} reason={reason}', flush=True)
        if check_sde54(f'r{i:02d}'):
            raise SystemExit(0)
        if dt > 42 or saw_fb or 'apexd' in reason:
            print('   (slow/fb/apexd boot without sde54 magic -> checking pstore)', flush=True)
            if check_pstore(f'r{i:02d}'):
                raise SystemExit(3)
        time.sleep(1.5)
    print('NO_APEXD_FAIL_IN', max_n, flush=True)

if __name__ == '__main__':
    main()
