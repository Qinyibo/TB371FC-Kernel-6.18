"""Clean 20-round ACK->ACK verification for W07-DPUFIX (no watchdog diag)."""
import datetime, json, pathlib, re, subprocess as sp, sys, time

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

def main():
    max_n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    log_p = OUT / f'w07_ack_{int(time.time())}.jsonl'
    for i in range(1, max_n + 1):
        _, info, _ = root('cat /proc/sys/kernel/random/boot_id; cat /sys/class/power_supply/mm8013/capacity; cat /sys/class/power_supply/mm8013/voltage_now; cat /sys/class/power_supply/mm8013/temp')
        ls = info.splitlines()
        b0 = ls[0]
        print(f'[{i}/{max_n}] {ts()} pre={b0[:8]} bat={ls[1:4]}', flush=True)
        adb('-s', SERIAL, 'reboot', timeout=15)
        t0 = time.monotonic(); last_log = 0.0; ok = False; b1 = ''; up = ''; saw_fb = False
        time.sleep(3)
        while time.monotonic() - t0 < 120:
            el = time.monotonic() - t0
            if fb_present():
                saw_fb = True
                print(f'[{i}/{max_n}] ENTERED FASTBOOT at {el:.1f}s -> stopping loop', flush=True)
                raise SystemExit(3)
            if usb_present():
                try:
                    rc, out, _ = root('cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /proc/uptime', 10)
                    rls = out.splitlines()
                    if rc == 0 and len(rls) >= 3 and rls[0] and rls[0] != b0 and rls[1] == '1':
                        ok = True; b1 = rls[0]; up = rls[2]; break
                except Exception:
                    pass
            elif el >= 15 and el - last_log >= 15:
                last_log = el
                print(f'   ...waiting {el:.0f}s usb=GONE', flush=True)
            time.sleep(0.8)
        dt = time.monotonic() - t0
        if not ok:
            print(f'[{i}/{max_n}] HANG TIMEOUT >120s!', flush=True)
            raise SystemExit(2)
        _, dpu, _ = root('getprop ro.boot.bootreason; dmesg | grep -E "firmware scanout|hw recovery|failed to stop" || true', 10)
        dpu_line = ' | '.join(dpu.splitlines())
        tag = 'NORMAL' if dt <= 42 else 'SLOW_RETRY'
        print(f'[{i}/{max_n}] {tag} dt={dt:.1f}s up={up} :: {dpu_line}', flush=True)
        with log_p.open('a', encoding='utf8') as f:
            f.write(json.dumps(dict(round=i, ts=ts(), tag=tag, dt=round(dt, 1), up=up, pre=b0, post=b1, dpu=dpu_line)) + '\n')
        time.sleep(1.5)
    print('W07_ALL_DONE', max_n, log_p, flush=True)

if __name__ == '__main__':
    main()
