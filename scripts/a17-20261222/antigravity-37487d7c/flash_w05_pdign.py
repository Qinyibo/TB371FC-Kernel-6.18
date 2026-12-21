"""Flash a W05 diagnostic boot_a image via fastboot, stop watchdog0 immediately on boot, verify readback."""
import json, subprocess as sp, sys, time
from pathlib import Path

ADB = r'E:\android-sdk\platform-tools\adb.exe'
FB = r'E:\android-sdk\platform-tools\fastboot.exe'
SERIAL = '<DEVICE_SERIAL>'
HANG = Path(r'E:\TB371FC-Repair-1219\live-1221-01a2965a-w08\hang-diag')

def run(cmd, timeout=30):
    p = sp.run(cmd, capture_output=True, text=True, timeout=timeout, errors='replace')
    return p.returncode, (p.stdout + p.stderr).replace('\r', '').strip()

def root(cmd, timeout=30):
    p = sp.run([ADB, '-s', SERIAL, 'shell', 'su 0 sh'],
               input=cmd.replace('\r\n', '\n'), text=True, capture_output=True, timeout=timeout, errors='replace')
    return p.returncode, p.stdout.replace('\r', '').strip(), p.stderr.replace('\r', '').strip()

def main():
    img_path = Path(sys.argv[1])
    exp_sha = sys.argv[2]
    exp_bytes = img_path.stat().st_size
    assert img_path.exists()
    import hashlib
    h = hashlib.sha256(img_path.read_bytes()).hexdigest()
    assert h == exp_sha, f'local sha mismatch {h} != {exp_sha}'

    rc, pre_id, _ = root('cat /proc/sys/kernel/random/boot_id; printf V > /dev/watchdog0 2>/dev/null || true')
    print(f'pre_boot_id={pre_id[:8]} rc={rc}', flush=True)

    run([ADB, '-s', SERIAL, 'reboot', 'bootloader'], 15)
    t0 = time.monotonic(); fb_ok = False
    while time.monotonic() - t0 < 45:
        _, out = run([FB, 'devices'], 10)
        if f'{SERIAL}\t' in out or f'{SERIAL} ' in out:
            fb_ok = True; break
        time.sleep(0.5)
    assert fb_ok, 'fastboot not detected in 45s'
    rc, out = run([FB, '-s', SERIAL, 'flash', 'boot_a', str(img_path)], 60)
    print(f'flash rc={rc}\n{out}', flush=True)
    assert rc == 0, 'fastboot flash failed'
    rc, out = run([FB, '-s', SERIAL, 'reboot'], 15)
    print(f'reboot rc={rc} {out}', flush=True)
    assert rc == 0, 'fastboot reboot failed'

    t0 = time.monotonic(); booted = False
    time.sleep(4)
    while time.monotonic() - t0 < 120:
        _, devs = run([ADB, 'devices'], 10)
        if f'{SERIAL}\tdevice' in devs:
            try:
                rc, out, _ = root('cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed; cat /proc/uptime; printf V > /dev/watchdog0 2>/dev/null && echo WDT_STOPPED || echo WDT_NA', 10)
                ls = out.splitlines()
                if rc == 0 and len(ls) >= 4 and ls[0] and ls[0] != pre_id and ls[1] == '1':
                    print(f'BOOTED dt={time.monotonic()-t0:.1f}s id={ls[0][:8]} up={ls[2]} {ls[3]}', flush=True)
                    booted = True; break
            except Exception:
                pass
        time.sleep(0.8)
    assert booted, 'device did not boot in 120s'

    # Readback exact sha256 + cmdline + genpd message
    cmd = f"""set -o pipefail
dd if=/dev/block/by-name/boot_a bs=4096 count={exp_bytes//4096} 2>/dev/null | sha256sum
cat /proc/cmdline
echo ---GENPD---
dmesg | grep -E "genpd:|clk:.*unused|TB371FC_WDT" | head -n 10
echo ---WDT---
cat /sys/class/watchdog/watchdog0/state 2>/dev/null || true
"""
    rc, out, err = root(cmd, 60)
    print(out, flush=True)
    assert rc == 0 and out.splitlines()[0].split()[0] == exp_sha, f'readback failed rc={rc} err={err}'
    print('FLASH_VERIFY_PASS', exp_sha, flush=True)

if __name__ == '__main__':
    main()
