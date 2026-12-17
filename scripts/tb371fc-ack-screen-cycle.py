import argparse
from datetime import datetime
from pathlib import Path
import subprocess
import time


ADB = ['E:/android-sdk/platform-tools/adb.exe', '-P', '5038', '-s', 'TB371FC-LINUX618-DIAG']
IDENTITY = r'''set -eu
test "$(id -u)" = 0
test "$(getprop ro.adb.secure)" = 1
test "$(getprop ro.boot.hardware)" = tb371fc
test "$(uname -r)" = 6.18.65-tb371fc-android16-firststage
case " $(cat /proc/cmdline) " in *" mem=4608M "*) ;; *) exit 3;; esac
grep -F ' / /data ' /proc/self/mountinfo | grep -F ' - ext4 /dev/block/loop2 ' >/dev/null
'''
PDB = IDENTITY + r'''b=/dev/block/bootdevice
d=$b/by-name
test -d "$b" && test ! -L "$b" && test -d "$d" && test ! -L "$d"
test -L "$d/frp"
x=$(readlink -f "$d/frp")
case "$x" in /dev/block/loop[0-9]*) ;; *) exit 3;; esac
test "$(stat -Lc %a:%u:%g "$x")" = 660:0:1000
f=$(cat "/sys/class/block/${x##*/}/loop/backing_file")
case "$f" in /data/local/tmp/tb371fc-pdb.*/pdb-test.raw) ;; *) exit 3;; esac
for n in /sys/class/block/sd*/ro; do read -r ro < "$n"; test "$ro" = 1; done
chmod 0755 "$b" "$d"
stat -c '%a %u %g %n' "$b" "$d"
'''
LIGHTS = IDENTITY + r'''p=$(readlink -f /sys/class/backlight/panel0-backlight)
case "$p" in /sys/devices/*/5-0011/backlight/panel0-backlight) ;; *) exit 3;; esac
test "$(cat "$p/max_brightness")" = 255
chown 0:1000 "$p/brightness" "$p/bl_power"
chmod 0664 "$p/brightness" "$p/bl_power"
stat -c '%a %u %g %n' "$p/brightness" "$p/bl_power"
'''
LOCK_NAME = 'tb371fc-display-cycle'
LOCK_PACKAGE = 'com.tb371fc.diag.screencycle'
ACTIVE_LOCK = f"timeout 3 dumpsys power | grep -F 'PARTIAL_WAKE_LOCK' | grep -F '{LOCK_NAME}'"
SNAPSHOT = r'''printf 'uptime='; cat /proc/uptime
printf 'boot_id='; cat /proc/sys/kernel/random/boot_id
printf 'completed=%s\n' "$(getprop sys.boot_completed)"
echo "system_server=$(pidof system_server) surfaceflinger=$(pidof surfaceflinger)"
timeout 3 dumpsys power | grep -E 'mWakefulness=|mLastSleepReason=|mScreenOffTimeoutSetting='
timeout 3 dumpsys display | grep -E 'mScreenState=|DisplayDeviceInfo.*Built-in|mDisplayState=' | head -8
for n in /sys/class/backlight/panel0-backlight/{brightness,actual_brightness,bl_power,max_brightness}; do
    printf '%s=' "${n##*/}"; cat "$n"
done
grep -F 'NVT-ts-spi' /proc/interrupts
grep -B 1 -A 5 'NVTCapacitiveTouchScreen' /proc/bus/input/devices
'''


def shell(cmd, timeout=6):
    try:
        result = subprocess.run(ADB + ['shell', '-n', '-T', cmd], capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    if result.returncode:
        return None
    return result.stdout.decode('utf-8', errors='replace').replace('\r', '').rstrip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('out', type=Path, help='Existing test evidence directory')
    parser.add_argument('--wake-lock-apk', type=Path, required=True)
    parser.add_argument('--seconds', type=int, default=620)
    args = parser.parse_args()
    if not args.wake_lock_apk.is_file():
        parser.error('--wake-lock-apk must point to the signed test app')
    end = time.monotonic() + args.seconds
    with (args.out / 'screen-cycle.txt').open('x', encoding='utf-8') as evidence:
        def note(label, result):
            print(datetime.now().astimezone().isoformat(), label, file=evidence, flush=True)
            print(result or '(no response)', file=evidence, flush=True)

        pdb_ready = lights_ready = False
        while time.monotonic() < end:
            state = shell(IDENTITY + 'cat /proc/uptime; getprop sys.boot_completed')
            if state:
                rows = state.splitlines()
                uptime = float(rows[0].split()[0])
                if not pdb_ready:
                    result = shell(PDB)
                    pdb_ready = bool(result)
                    if pdb_ready:
                        note('verified disposable PDB and UFS read-only', result)
                if not lights_ready and uptime >= 190:
                    result = shell(LIGHTS)
                    lights_ready = bool(result)
                    if lights_ready:
                        note('verified 255-step panel and backlight permissions', result)
                if len(rows) > 1 and rows[1] == '1' and pdb_ready and lights_ready:
                    before = shell(SNAPSHOT, 9)
                    note('before sleep', before)
                    if not before or 'mWakefulness=Awake' not in before or 'NVTCapacitiveTouchScreen' not in before:
                        time.sleep(4)
                        continue
                    run_display_cycle(note, args.wake_lock_apk, args.out, before)
                    return
            time.sleep(4)
        note('test deadline elapsed before the screen cycle', None)
        raise SystemExit(2)


def run_display_cycle(note, apk, out, before):
    installed = subprocess.run(ADB + ['install', '--no-streaming', str(apk)], capture_output=True,
                               text=True, errors='replace', timeout=30)
    note('install temporary wake-lock test app', installed.stdout + installed.stderr)
    if installed.returncode or 'Success' not in installed.stdout:
        raise SystemExit('Wake-lock test app installation failed. Screen state was left alone.')

    try:
        with (out / 'wake-lock-app.txt').open('xb') as log:
            cmd = f'am instrument -w {LOCK_PACKAGE}/.WakeLockInstrumentation'
            guard = subprocess.Popen(ADB + ['shell', '-n', '-T', cmd], stdout=log,
                                     stderr=subprocess.STDOUT)
            try:
                for _ in range(10):
                    held = shell(ACTIVE_LOCK)
                    if held or guard.poll() is not None:
                        break
                    time.sleep(0.5)
                note('verify partial wake lock before turning display off', held)
                if not held:
                    raise SystemExit('Wake lock could not be verified. Screen state was left alone.')
                cycle_and_verify(note, before)
            finally:
                if guard.poll() is None:
                    guard.terminate()
    finally:
        note('remove test app from RAM-backed Android data', shell(f'pm uninstall {LOCK_PACKAGE}'))


def cycle_and_verify(note, before):
    boot_id = next(line for line in before.splitlines() if line.startswith('boot_id='))
    try:
        note('request KEYCODE_SLEEP', shell('input keyevent 223 && echo sent'))
        time.sleep(4)
        asleep = shell(SNAPSHOT, 9)
        note('sleep snapshot', asleep)
    finally:
        note('request KEYCODE_WAKEUP', shell('input keyevent 224 && echo sent'))

    time.sleep(4)
    awake = shell(SNAPSHOT, 9)
    note('wake snapshot', awake)
    note('touch firmware after wake', shell("dmesg | grep -E 'nvt_panel_|NVT-ts-spi.*(touch ready|resume|fw_reset)' | tail -30"))
    if not (asleep and boot_id in asleep and 'mScreenState=OFF' in asleep
            and awake and boot_id in awake
            and 'mWakefulness=Awake' in awake and 'mScreenState=ON' in awake):
        raise SystemExit('The OFF to ON display transition was not observed.')


if __name__ == '__main__':
    main()
