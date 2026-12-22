"""Final 30/30 unattended ACK->ACK acceptance for clean production W10-FINAL."""
import datetime, json, pathlib, re, subprocess as sp, time

ADB = r'<ANDROID_SDK>\platform-tools\adb.exe'
FB = r'<ANDROID_SDK>\platform-tools\fastboot.exe'
SERIAL = '<DEVICE_SERIAL>'
OUT = pathlib.Path(r'<PROJECT_ROOT>\live-1221-01a2965a-w08\hang-diag\w10final-build')

def adb(*args, timeout=20):
    return sp.run([ADB, *args], capture_output=True, text=True, timeout=timeout, errors='replace')

def root(cmd, timeout=25):
    p = sp.run([ADB, '-s', SERIAL, 'shell', 'su 0 sh'],
               input=cmd.replace('\r\n', '\n'), text=True, capture_output=True, timeout=timeout, errors='replace')
    return p.returncode, p.stdout.replace('\r', '').strip(), p.stderr.replace('\r', '').strip()

def usb():
    return bool(re.search(rf'^{re.escape(SERIAL)}\s+device\b', adb('devices', timeout=10).stdout, re.M))

def fb():
    return bool(re.search(rf'^{re.escape(SERIAL)}\s+fastboot\b', sp.run([FB, 'devices'], capture_output=True, text=True, timeout=10).stdout, re.M))

def main():
    rows = []
    for i in range(1, 31):
        _, b0, _ = root('cat /proc/sys/kernel/random/boot_id')
        ts = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
        print(f'[{i}/30] {ts} pre={b0[:8]}', flush=True)
        adb('-s', SERIAL, 'reboot', timeout=15)
        t0 = time.monotonic()
        ok = False
        up = ''
        reason = ''
        saw_fb = False
        time.sleep(3)
        while time.monotonic() - t0 < 160:
            if not saw_fb and fb():
                saw_fb = True
                sp.run([FB, '-s', SERIAL, 'reboot'], timeout=15)
                time.sleep(4)
                continue
            if usb():
                try:
                    rc, out, _ = root('cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /proc/uptime; echo R:$(getprop ro.boot.bootreason)', 10)
                    ls = out.splitlines()
                    if rc == 0 and len(ls) >= 4 and ls[0] and ls[0] != b0 and ls[1] == '1':
                        ok = True
                        up = ls[2]
                        reason = ls[3][2:]
                        break
                except Exception:
                    pass
            time.sleep(0.8)
        dt = time.monotonic() - t0
        if not ok:
            print(f'[{i}/30] FAIL TIMEOUT >160s!', flush=True)
            (OUT / 'w10final-30boot.json').write_text(json.dumps({'passed': i - 1, 'failed_at': i, 'rows': rows}, indent=2), encoding='utf8')
            raise SystemExit(2)
        _, dm, _ = root('dmesg | grep -E "halted firmware scanout|Disabled firmware scanout|ctl_0|apexd-bootstrap: Failed|vold-failed"', 10)
        bad = saw_fb or ('apexd' in reason) or ('vold' in reason) or ('reset failed' in dm) or ('ctl_fail=0x0' not in dm) or ('ctl_retries=0' not in dm)
        print(f'[{i}/30] dt={dt:.1f}s up={up} fb={saw_fb} reason={reason} bad={bad}', flush=True)
        rows.append({'round': i, 'dt': round(dt, 2), 'up': up, 'fb': saw_fb, 'reason': reason, 'bad': bad, 'dmesg': dm})
        if bad:
            print('DMESG:\n' + dm, flush=True)
            (OUT / 'w10final-30boot.json').write_text(json.dumps({'passed': i - 1, 'failed_at': i, 'rows': rows}, indent=2), encoding='utf8')
            raise SystemExit(3)
        time.sleep(1.5)

    post_cmd = """echo SDE54=$(dd if=/dev/block/sde54 bs=4096 count=128 2>/dev/null | sha256sum | cut -d' ' -f1)
echo MISC=$(dd if=/dev/block/sda3 bs=2048 count=1 2>/dev/null | sha256sum | cut -d' ' -f1)
echo BOOT_A=$(dd if=/dev/block/by-name/boot_a bs=4096 count=7733 2>/dev/null | sha256sum | cut -d' ' -f1)
echo GOV=$(cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort -u | tr '\n' ' ')
echo VOL=$(cmd media_session volume --stream 3 --get 2>&1 | tr '\n' ' ')
echo PPS=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable 2>/dev/null || echo NA)
echo WIFI=$(cmd wifi status 2>&1 | head -n 2 | tr '\n' '; ')
echo HDR_CAPS=$(dumpsys display 2>/dev/null | grep -iE 'hdrCapabilities|supportedHdrTypes|activeMode' | head -n 3 | tr '\n' '; ')
echo AUDIO_FX=$(dumpsys media.audio_flinger 2>/dev/null | grep -iE 'jamesdsp|effect' | head -n 4 | tr '\n' '; ')
echo SVCS=$(service list 2>/dev/null | wc -l)
"""
    _, post, _ = root(post_cmd, 40)
    print('=== POST 30-BOOT CHECK ===\n' + post, flush=True)
    dts = [r['dt'] for r in rows]
    ups = [float(r['up'].split()[0]) for r in rows]
    summary = {
        'passed': 30,
        'total': 30,
        'dt_min': min(dts),
        'dt_max': max(dts),
        'up_min': min(ups),
        'up_max': max(ups),
        'post': post,
        'rows': rows,
    }
    (OUT / 'w10final-30boot.json').write_text(json.dumps(summary, indent=2), encoding='utf8')
    print(f'W10FINAL_30_OF_30_PASS dt=[{min(dts):.1f},{max(dts):.1f}]s up=[{min(ups):.2f},{max(ups):.2f}]s', flush=True)

if __name__ == '__main__':
    main()
