"""Run W04-DUMP capture loop: ACK->ACK reboots (fast, ~30s/round) until soft hang triggers
w04_dump_fn at t=35s and auto-recovers via open_timeout=60 + bite=30 (~120s).
Also supports `twrp` mode (Android->TWRP->Android).
Immediately reads /dev/block/sde54 (logdump) 512 KiB on any slow/recovered boot!
"""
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

def dump_logdump(tag):
    out_bin = OUT / f'w04_sde54_{tag}.bin'
    p = sp.run([ADB, '-s', SERIAL, 'exec-out', 'su 0 dd if=/dev/block/sde54 bs=4096 count=128 2>/dev/null'],
               capture_output=True, timeout=30)
    out_bin.write_bytes(p.stdout)
    head = p.stdout[:128].decode('utf8', 'replace')
    has_magic = p.stdout.startswith(b'TB371FC_W04_DUMP') or p.stdout.startswith(b'TB371FC_W05_DUMP')
    print(f'LOGDUMP SAVED: {out_bin} ({len(p.stdout)} B) HAS_MAGIC={has_magic}', flush=True)
    print('HEADER:', repr(head), flush=True)
    if has_magic:
        txt = p.stdout[128:].rstrip(b'\0').decode('utf8', 'replace')
        out_txt = OUT / f'w04_sde54_{tag}.txt'
        out_txt.write_text(txt, encoding='utf8')
        print(f'TEXT SAVED: {out_txt} ({len(txt)} chars)', flush=True)
        # Print key sections
        for marker in ('TB371FC_W04_DUMP_START', 'TB371FC_W04_UNINTERRUPTIBLE', 'TB371FC_W04_RUNNING',
                       'TB371FC_W05_DUMP_START', 'TB371FC_W05_UNINTERRUPTIBLE', 'TB371FC_W05_RUNNING'):
            idx = txt.find(marker)
            if idx != -1:
                print(f'=== FOUND {marker} @ {idx} ===', flush=True)
        print('=== LAST 6000 CHARS ===\n' + txt[-6000:], flush=True)
    return has_magic

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'ack'
    max_n = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    log_p = OUT / f'w04_{mode}_{int(time.time())}.jsonl'
    for i in range(1, max_n + 1):
        _, info, _ = root('cat /proc/sys/kernel/random/boot_id; cat /sys/class/power_supply/mm8013/capacity; cat /sys/class/power_supply/mm8013/voltage_now; cat /sys/class/power_supply/mm8013/temp')
        ls = info.splitlines()
        b0 = ls[0]
        print(f'[{i}/{max_n}] {ts()} pre={b0[:8]} bat={ls[1:4]} mode={mode}', flush=True)
        if mode == 'twrp':
            adb('-s', SERIAL, 'reboot', 'recovery', timeout=15)
            tr = time.monotonic(); tw_ok = False; hopped = False
            time.sleep(3)
            while time.monotonic() - tr < 110:
                if re.search(rf'^{re.escape(SERIAL)}\s+recovery\b', adb('devices', timeout=10).stdout, re.M):
                    tw_ok = True; break
                fbd = sp.run([FB, 'devices'], capture_output=True, text=True, timeout=10).stdout
                if not hopped and re.search(rf'^{re.escape(SERIAL)}\s+fastboot\b', fbd, re.M):
                    sp.run([FB, '-s', SERIAL, 'reboot', 'recovery'], timeout=15)
                    hopped = True
                time.sleep(1.0)
            if not tw_ok:
                print(f'[{i}/{max_n}] TWRP timeout', flush=True); raise SystemExit(4)
            print(f'[{i}/{max_n}] in TWRP ({time.monotonic()-tr:.1f}s) -> adb reboot', flush=True)
        adb('-s', SERIAL, 'reboot', timeout=15)
        t0 = time.monotonic(); last_log = 0.0; ok = False; b1 = ''; up = ''; wmsg = ''
        time.sleep(3)
        while time.monotonic() - t0 < 180:
            el = time.monotonic() - t0
            if usb_present():
                try:
                    rc, out, _ = root('cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /proc/uptime; printf V > /dev/watchdog0 && echo WDT_STOPPED', 10)
                    rls = out.splitlines()
                    if rc == 0 and len(rls) >= 4 and rls[0] and rls[0] != b0 and rls[1] == '1':
                        ok = True; b1 = rls[0]; up = rls[2]; wmsg = rls[3]; break
                except Exception:
                    pass
            elif el >= 15 and el - last_log >= 15:
                last_log = el
                print(f'   ...waiting {el:.0f}s usb=GONE', flush=True)
            time.sleep(0.8)
        dt = time.monotonic() - t0
        if not ok:
            print(f'[{i}/{max_n}] HARD TIMEOUT >180s (pre-probe or UFS block)!', flush=True)
            raise SystemExit(2)
        tag = 'NORMAL' if dt <= 42 else 'SOFT_HANG_CAPTURED!'
        print(f'[{i}/{max_n}] {tag} dt={dt:.1f}s up={up} {wmsg}', flush=True)
        rec = dict(round=i, ts=ts(), tag=tag, dt=round(dt,1), up=up, pre=b0, post=b1)
        with log_p.open('a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
        if dt > 42:
            dump_logdump(f'{mode}_r{i:02d}')
            raise SystemExit(0)
        # Sanity check clean boot didn't trigger W04_DUMP
        _, chk, _ = root('dmesg | grep -E "TB371FC_WDT|TB371FC_W04" || true', 10)
        if 'W04_DUMP_START' in chk:
            print('WARNING: W04 fired on normal boot?!', chk, flush=True)
            dump_logdump(f'{mode}_false_r{i:02d}')
            raise SystemExit(3)
        time.sleep(1.5)
    print('ALL_NORMAL', max_n, log_p, flush=True)

if __name__ == '__main__':
    main()
