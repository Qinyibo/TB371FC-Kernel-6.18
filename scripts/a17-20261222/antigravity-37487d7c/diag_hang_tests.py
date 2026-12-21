"""Zero-flash diagnostic tests for TB371FC reboot black-screen hangs.
Modes:
  testA : MARK-A + sysrq-c (panic=20) -> check ramoops persistence
  testB : MARK-B + open /dev/watchdog0 without 'V' -> check qcom_wdt bite + ramoops
  loop  : N rounds of ACK->ACK `adb reboot`, recording dmesg timings and any hang
"""
import datetime, json, pathlib, re, subprocess as sp, sys, time

ADB = r'E:\android-sdk\platform-tools\adb.exe'
OUT = pathlib.Path(r'E:\TB371FC-Repair-1219\live-1221-01a2965a-w08\hang-diag')
OUT.mkdir(parents=True, exist_ok=True)
SERIAL = '<DEVICE_SERIAL>'

def ts():
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')

def adb(*args, timeout=20):
    return sp.run([ADB, *args], capture_output=True, text=True, timeout=timeout, errors='replace')

def root(cmd, timeout=25):
    p = sp.run([ADB, '-s', SERIAL, 'shell', 'su 0 sh'],
               input=cmd.replace('\r\n', '\n'), text=True, capture_output=True, timeout=timeout, errors='replace')
    return p.returncode, p.stdout.replace('\r', '').strip(), p.stderr.replace('\r', '').strip()

def usb_present():
    r = adb('devices', timeout=10)
    return bool(re.search(rf'^{re.escape(SERIAL)}\s+device\b', r.stdout, re.M))

def pnputil_check():
    r = sp.run(['pnputil', '/enum-devices', '/connected'], capture_output=True, text=True, timeout=10, errors='replace')
    hits = [ln.strip() for ln in r.stdout.splitlines() if re.search(r'9008|900E|QUSB|Qualcomm|Android|18D1|05C6|17EF', ln, re.I)]
    return hits

def wait_back(prev_boot_id, timeout_sec=260, trace=False):
    t0 = time.monotonic()
    last_log = 0.0
    time.sleep(3)
    while time.monotonic() - t0 < timeout_sec:
        el = time.monotonic() - t0
        if usb_present():
            try:
                rc, out, _ = root("cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /proc/uptime; awk '/^btime /{print $2}' /proc/stat", 10)
                lines = out.splitlines()
                if rc == 0 and len(lines) >= 2 and lines[0] and lines[0] != prev_boot_id and lines[1] == '1':
                    return True, el, lines[0], lines[2] if len(lines)>2 else '', lines[3] if len(lines)>3 else ''
            except Exception:
                pass
        elif trace and el >= 15 and el - last_log >= 15:
            last_log = el
            print(f'   ...waiting {el:.0f}s usb=GONE pnp={pnputil_check()}', flush=True)
        time.sleep(1.0)
    return False, time.monotonic() - t0, '', '', ''

def parse_timings(dmesg_text):
    pats = {
        'pcie_not_found': r'\[\s*([\d.]+)\].*qcom-pcie.*Device not found',
        'pwrctrl_loaded': r'\[\s*([\d.]+)\].*Loaded kernel module.*pci-pwrctrl-pwrseq',
        'mhi_power_on': r'\[\s*([\d.]+)\].*mhi mhi0: Requested to power ON',
        'mhi_wait': r'\[\s*([\d.]+)\].*mhi mhi0: Wait for device',
        'ath11k_pci_loaded': r'\[\s*([\d.]+)\].*Loaded kernel module.*ath11k_pci',
        'ath11k_fw': r'\[\s*([\d.]+)\].*ath11k_pci.*fw_version',
        'ktz8866_loaded': r'\[\s*([\d.]+)\].*Loaded kernel module.*tb371fc-ktz8866',
        'panel_loaded': r'\[\s*([\d.]+)\].*Loaded kernel module.*panel-novatek-nt36523',
        'fbcon_switch': r'\[\s*([\d.]+)\].*switching to colour frame buffer',
        'usb_cfg': r'\[\s*([\d.]+)\].*dwc3.*a600000|configfs-gadget',
    }
    res = {}
    for k, pat in pats.items():
        m = re.search(pat, dmesg_text)
        res[k] = float(m.group(1)) if m else None
    return res

def dump_pstore(label, mark):
    _, ls_out, _ = root('ls -la /sys/fs/pstore')
    _, reason, _ = root('getprop ro.boot.bootreason; getprop sys.boot.reason; cat /sys/class/watchdog/watchdog0/bootstatus')
    _, mk, _ = root(f'grep -n "{mark}" /sys/fs/pstore/* 2>/dev/null || echo NO_MARK')
    _, tail, _ = root('tail -n 35 /sys/fs/pstore/console-ramoops-0 2>/dev/null || echo NO_CONSOLE_RAMOOPS')
    _, dm, _ = root('head -n 30 /sys/fs/pstore/dmesg-ramoops-0 2>/dev/null || echo NO_DMESG_RAMOOPS')
    txt = f"=== {label} ({ts()}) ===\nREASON:\n{reason}\n\nPSTORE LS:\n{ls_out}\n\nMARK ({mark}):\n{mk}\n\nCONSOLE TAIL:\n{tail}\n\nDMESG HEAD:\n{dm}\n"
    (OUT / f'{label}.txt').write_text(txt, encoding='utf8')
    print(txt, flush=True)

def main():
    mode = sys.argv[1]
    if mode in ('testA', 'testB'):
        _, b0, _ = root('cat /proc/sys/kernel/random/boot_id')
        _, pre_dm, _ = root('cat /sys/module/qcom_scm/parameters/download_mode')
        assert pre_dm == 'off', f'download_mode={pre_dm}, aborting!'
        mark = f'MARK-{"A" if mode == "testA" else "B"}-{int(time.time())}'
        print(f'{ts()} {mode} pre boot_id={b0} download_mode={pre_dm} mark={mark}', flush=True)
        if mode == 'testA':
            try:
                root(f'echo 1 > /proc/sys/kernel/sysrq\necho {mark} > /dev/kmsg\nsync\nsleep 1\necho c > /proc/sysrq-trigger\n', 10)
            except sp.TimeoutExpired:
                print(f'{ts()} testA shell timed out as expected after panic trigger', flush=True)
            wait_s = 140
        else:
            # Verify magic close isn't written, open /dev/watchdog0 and let fd close -> 30s bite
            rc, out, err = root(f'echo {mark} > /dev/kmsg\nsync\nexec 3>/dev/watchdog0\nsleep 1\ncat /sys/class/watchdog/watchdog0/state\necho WATCHDOG_OPENED\n', 15)
            print(f'{ts()} testB trigger rc={rc} out={out} err={err}', flush=True)
            wait_s = 160
        ok, dt, b1, _, _ = wait_back(b0, wait_s)
        print(f'{ts()} {mode} back={ok} dt={dt:.1f}s boot_id={b1}', flush=True)
        if not ok:
            print('PNPUTIL:', pnputil_check(), flush=True)
            raise SystemExit(2)
        dump_pstore(mode, mark)
    elif mode == 'loop':
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
        log_path = OUT / f'ack_loop_{int(time.time())}.jsonl'
        for i in range(1, n + 1):
            _, info, _ = root('cat /proc/sys/kernel/random/boot_id; cat /sys/class/power_supply/mm8013/capacity; cat /sys/class/power_supply/mm8013/voltage_now; cat /sys/class/power_supply/mm8013/temp; settings get global wifi_on')
            lines = info.splitlines()
            b0 = lines[0]
            t_cmd = time.time()
            print(f'[{i}/{n}] {ts()} pre boot_id={b0[:8]} t_cmd={t_cmd:.1f} bat={lines[1:4]} wifi={lines[4] if len(lines)>4 else "?"}', flush=True)
            adb('-s', SERIAL, 'reboot', timeout=15)
            ok, dt, b1, up, bt = wait_back(b0, 260, trace=True)
            btime_delta = (int(bt) - t_cmd) if bt.isdigit() else None
            rec = dict(round=i, ts=ts(), ok=ok, dt=round(dt, 1), t_cmd=round(t_cmd, 1), btime=bt, btime_delta=round(btime_delta, 1) if btime_delta is not None else None, uptime=up, pre_boot=b0, post_boot=b1, pre_bat=lines[1:4], wifi=lines[4] if len(lines)>4 else None)
            if not ok:
                rec['pnputil'] = pnputil_check()
                with log_path.open('a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
                print(f'[{i}/{n}] HARD HANG >260s! pnputil={rec["pnputil"]}', flush=True)
                raise SystemExit(2)
            _, dm, _ = root('dmesg', 20)
            (OUT / f'loop_r{i:02d}_dmesg.txt').write_text(dm, encoding='utf8')
            _, pstore_ls, _ = root('ls /sys/fs/pstore')
            rec['pstore'] = pstore_ls.split()
            rec['timings'] = parse_timings(dm)
            with log_path.open('a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
            tag = 'SLOW_REBOOT!' if dt > 45 else 'OK'
            print(f'[{i}/{n}] {tag} in {dt:.1f}s btime_delta={rec["btime_delta"]}s timings={rec["timings"]} pstore={rec["pstore"]}', flush=True)
            time.sleep(2)
        print('LOOP COMPLETE:', log_path, flush=True)
    elif mode == 'w03loop':
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
        log_path = OUT / f'w03_loop_{int(time.time())}.jsonl'
        for i in range(1, n + 1):
            _, info, _ = root('cat /proc/sys/kernel/random/boot_id; cat /sys/class/power_supply/mm8013/capacity; cat /sys/class/power_supply/mm8013/voltage_now; cat /sys/class/power_supply/mm8013/temp; cat /sys/class/watchdog/watchdog0/bootstatus')
            lines = info.splitlines()
            b0 = lines[0]
            print(f'[{i}/{n}] {ts()} pre boot_id={b0[:8]} bat={lines[1:4]} pre_bs={lines[4] if len(lines)>4 else "?"}', flush=True)
            adb('-s', SERIAL, 'reboot', timeout=15)
            # Track USB every 10s
            t0 = time.monotonic(); last_log = 0.0; ok = False; b1 = ''; bt = ''; up = ''
            time.sleep(3)
            while time.monotonic() - t0 < 230:
                el = time.monotonic() - t0
                if usb_present():
                    try:
                        rc, out, _ = root("cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /sys/class/watchdog/watchdog0/bootstatus; cat /proc/uptime; printf V > /dev/watchdog0 && echo WDT_STOPPED", 10)
                        ls = out.splitlines()
                        if rc == 0 and len(ls) >= 4 and ls[0] and ls[0] != b0 and ls[1] == '1':
                            ok = True; b1 = ls[0]; bs = ls[2]; up = ls[3]; wdt_msg = ls[4] if len(ls)>4 else '?'
                            break
                    except Exception:
                        pass
                elif el >= 10 and el - last_log >= 10:
                    last_log = el
                    print(f'   ...waiting {el:.0f}s usb=GONE pnp={pnputil_check()}', flush=True)
                time.sleep(0.8)
            dt = time.monotonic() - t0
            if not ok:
                rec = dict(round=i, ts=ts(), bucket='PRE_PROBE_OR_ABL_NO_RESET_230S', dt=round(dt,1), pre_boot=b0, pnputil=pnputil_check())
                with log_path.open('a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
                print(f'[{i}/{n}] *** BUCKET: PRE_PROBE_OR_ABL (>230s, WDT NEVER FIRED!) *** pnp={rec["pnputil"]}', flush=True)
                raise SystemExit(2)
            _, dm, _ = root('dmesg | grep -E "TB371FC_WDT|qcom_wdt|watchdog|ktz8866|panel-novatek|switching to colour|ath11k_pci.*fw_version|mhi0:" | head -n 20', 15)
            bucket = 'NORMAL' if dt <= 42 else ('HARD_HANG_WDT_30S' if dt <= 100 else 'SOFT_HANG_WDT_150S')
            rec = dict(round=i, ts=ts(), bucket=bucket, dt=round(dt,1), pre_boot=b0, post_boot=b1, bootstatus=bs, uptime=up, wdt_stop=wdt_msg, key_lines=dm.splitlines())
            with log_path.open('a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
            print(f'[{i}/{n}] {bucket} dt={dt:.1f}s bootstatus={bs} up={up} {wdt_msg}', flush=True)
            if bucket != 'NORMAL':
                print('KEY_LINES:\n' + dm, flush=True)
                raise SystemExit(3)
            time.sleep(1.5)
        print('W03_LOOP_ALL_NORMAL:', log_path, flush=True)
    elif mode == 'w03twrp':
        FB = r'E:\android-sdk\platform-tools\fastboot.exe'
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        log_path = OUT / f'w03_twrp_{int(time.time())}.jsonl'
        last_boot = ''
        for i in range(1, n + 1):
            fb_now = sp.run([FB, 'devices'], capture_output=True, text=True, timeout=10).stdout
            if i == 1 and re.search(rf'^{re.escape(SERIAL)}\s+fastboot\b', fb_now, re.M):
                print(f'[{i}/{n}] {ts()} starting in fastboot -> reboot recovery', flush=True)
                b0 = last_boot
                sp.run([FB, '-s', SERIAL, 'reboot', 'recovery'], timeout=15)
            else:
                _, info, _ = root('cat /proc/sys/kernel/random/boot_id; cat /sys/class/power_supply/mm8013/capacity; cat /sys/class/power_supply/mm8013/voltage_now; cat /sys/class/power_supply/mm8013/temp')
                lines = info.splitlines()
                b0 = lines[0]
                print(f'[{i}/{n}] {ts()} pre={b0[:8]} bat={lines[1:4]} -> reboot recovery', flush=True)
                adb('-s', SERIAL, 'reboot', 'recovery', timeout=15)
            # Wait for TWRP (hop via fastboot if landed there)
            t_r = time.monotonic(); tw_ok = False; hopped = False
            time.sleep(3)
            while time.monotonic() - t_r < 110:
                r = adb('devices', timeout=10)
                if re.search(rf'^{re.escape(SERIAL)}\s+recovery\b', r.stdout, re.M):
                    tw_ok = True; break
                fb_d = sp.run([FB, 'devices'], capture_output=True, text=True, timeout=10).stdout
                if not hopped and re.search(rf'^{re.escape(SERIAL)}\s+fastboot\b', fb_d, re.M):
                    print(f'[{i}/{n}] landed in fastboot ({time.monotonic()-t_r:.1f}s) -> fastboot reboot recovery', flush=True)
                    sp.run([FB, '-s', SERIAL, 'reboot', 'recovery'], timeout=15)
                    hopped = True
                time.sleep(1.0)
            if not tw_ok:
                print(f'[{i}/{n}] TWRP TIMEOUT 90s! pnp={pnputil_check()}', flush=True)
                raise SystemExit(4)
            print(f'[{i}/{n}] in TWRP ({time.monotonic()-t_r:.1f}s) -> adb reboot', flush=True)
            adb('-s', SERIAL, 'reboot', timeout=15)
            t0 = time.monotonic(); last_log = 0.0; ok = False; b1 = ''; bs = ''; up = ''; wdt_msg = ''
            time.sleep(3)
            while time.monotonic() - t0 < 230:
                el = time.monotonic() - t0
                if usb_present():
                    try:
                        rc, out, _ = root("cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /sys/class/watchdog/watchdog0/bootstatus; cat /proc/uptime; printf V > /dev/watchdog0 && echo WDT_STOPPED", 10)
                        ls = out.splitlines()
                        if rc == 0 and len(ls) >= 4 and ls[0] and ls[0] != b0 and ls[1] == '1':
                            ok = True; b1 = ls[0]; bs = ls[2]; up = ls[3]; wdt_msg = ls[4] if len(ls)>4 else '?'
                            break
                    except Exception:
                        pass
                elif el >= 10 and el - last_log >= 10:
                    last_log = el
                    print(f'   ...waiting {el:.0f}s usb=GONE pnp={pnputil_check()}', flush=True)
                time.sleep(0.8)
            dt = time.monotonic() - t0
            if not ok:
                rec = dict(round=i, ts=ts(), bucket='PRE_PROBE_OR_ABL_NO_RESET_230S', dt=round(dt,1), pre_boot=b0, pnputil=pnputil_check())
                with log_path.open('a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
                print(f'[{i}/{n}] *** BUCKET: PRE_PROBE_OR_ABL (>230s, WDT NEVER FIRED!) *** pnp={rec["pnputil"]}', flush=True)
                raise SystemExit(2)
            bucket = 'NORMAL' if dt <= 42 else ('HARD_HANG_WDT_30S' if dt <= 100 else 'SOFT_HANG_WDT_150S')
            rec = dict(round=i, ts=ts(), bucket=bucket, dt=round(dt,1), pre_boot=b0, post_boot=b1, bootstatus=bs, uptime=up, wdt_stop=wdt_msg)
            with log_path.open('a', encoding='utf8') as f: f.write(json.dumps(rec) + '\n')
            print(f'[{i}/{n}] {bucket} dt={dt:.1f}s bootstatus={bs} up={up} {wdt_msg}', flush=True)
            if bucket != 'NORMAL':
                raise SystemExit(3)
            time.sleep(1.5)
        print('W03_TWRP_ALL_NORMAL:', log_path, flush=True)
    else:
        raise SystemExit('usage: diag_hang_tests.py testA|testB|loop|w03loop|w03twrp [N]')

if __name__ == '__main__':
    main()
