import argparse
from datetime import datetime
from pathlib import Path
import subprocess
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--seconds', type=int, default=850)
    parser.add_argument('--screen-timeout-ms', type=int)
    args = parser.parse_args()
    adb = ['E:/android-sdk/platform-tools/adb.exe', '-P', '5038', '-s', 'TB371FC-LINUX618-DIAG']
    fastboot = ['D:/TB371FC/platform-tools/fastboot.exe', 'devices']
    with (args.output / 'snapshot-runtime.txt').open('x', encoding='utf-8') as log:
        def note(message):
            print(datetime.now().astimezone().isoformat(), message, file=log, flush=True)

        def invoke(command, timeout=5):
            try:
                return subprocess.run(command, capture_output=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                return None

        def shell(command, timeout=5):
            result = invoke(adb + ['shell', '-n', '-T', command], timeout)
            if result and result.returncode == 0:
                return result.stdout.decode('utf-8', errors='replace').strip()
            if result:
                note(f'failed shell ({result.returncode}) {result.stderr.decode(errors="replace").strip()}')
            return None

        guard = '''set -eu
test "$(id -u)" = 0
test "$(getprop ro.adb.secure)" = 1
test "$(getprop ro.boot.hardware)" = tb371fc
case " $(cat /proc/cmdline) " in *" mem=4608M "*) ;; *) exit 3;; esac
case "$(uname -r)" in 6.18.65-tb371fc-android16-firststage) ;; *) exit 3;; esac
'''
        pdb = guard + '''b=/dev/block/bootdevice
test -d "$b" && test ! -L "$b"
test -d "$b/by-name" && test ! -L "$b/by-name"
test -L "$b/by-name/frp"
x=$(readlink -f "$b/by-name/frp")
case "$x" in /dev/block/loop[0-9]*) ;; *) exit 3;; esac
test "$(stat -Lc %a:%u:%g "$x")" = 660:0:1000
f=$(cat "/sys/class/block/${x##*/}/loop/backing_file")
case "$f" in /data/local/tmp/tb371fc-pdb.*/pdb-test.raw) ;; *) exit 3;; esac
grep -F ' / /data ' /proc/self/mountinfo | grep -F ' - ext4 /dev/block/loop2 '
for node in /sys/class/block/sd*/ro; do IFS= read -r value < "$node"; test "$value" = 1; done
chmod 0755 "$b" "$b/by-name"
stat -c '%a %u %g %n' "$b" "$b/by-name"
printf 'PDB_READY\n'
'''
        lights = guard + '''p=$(readlink -f /sys/class/backlight/panel0-backlight)
case "$p" in /sys/devices/*/5-0011/backlight/panel0-backlight) ;; *) exit 3;; esac
test -f "$p/brightness" && test -f "$p/bl_power"
chown 0:1000 "$p/brightness" "$p/bl_power"
chmod 0664 "$p/brightness" "$p/bl_power"
stat -c '%a %u %g %n' "$p/brightness" "$p/bl_power"
printf 'LIGHTS_READY\n'
'''
        probe = guard + '''read -r up _ < /proc/uptime
printf 'uptime=%s\n' "$up"
printf 'boot=%s\n' "$(getprop sys.boot_completed)"
printf 'pids=%s\n' "$(pidof system_server surfaceflinger)"
'''
        seen_guest = pdb_ready = lights_ready = timeout_ready = False
        boot_uptime = None
        desktop = args.output / 'desktop.png'
        post_boot = args.output / 'desktop-after-120s.png'

        def screenshot(path):
            image = invoke(adb + ['exec-out', 'screencap', '-p'], 6)
            if image and image.returncode == 0 and image.stdout.startswith(b'\x89PNG\r\n\x1a\n'):
                path.write_bytes(image.stdout)
                note(f'captured {path.name}')

        end = time.monotonic() + args.seconds
        while time.monotonic() < end:
            sample = shell(probe)
            if sample and sample.startswith('uptime='):
                seen_guest = True
                note(sample.replace('\n', ' '))
                up = float(sample.splitlines()[0].split('=', 1)[1])
                if up >= 105 and not pdb_ready:
                    response = shell(pdb, 12)
                    pdb_ready = bool(response and response.endswith('PDB_READY'))
                    note(f'pdb ready={pdb_ready} {response}')
                if args.screen_timeout_ms is not None and up >= 400 and pdb_ready and not timeout_ready:
                    ms = args.screen_timeout_ms
                    timeout_cmd = '''service check settings | grep -F 'Service settings: found' || exit 4
settings get system screen_off_timeout
settings put system screen_off_timeout ''' + str(ms) + ''' || exit 4
printf 'SCREEN_TIMEOUT=%s\\n' "$(settings get system screen_off_timeout)"
'''
                    timeout_response = shell(guard + timeout_cmd)
                    timeout_ready = bool(timeout_response and timeout_response.endswith(f'SCREEN_TIMEOUT={ms}'))
                    if timeout_ready:
                        note(f'screen timeout changed {timeout_response}')
                if up >= 420 and pdb_ready and not lights_ready and (args.screen_timeout_ms is None or timeout_ready or up >= 430):
                    response = shell(lights, 12)
                    lights_ready = bool(response and response.endswith('LIGHTS_READY'))
                    note(f'lights ready={lights_ready} {response}')
                if 'boot=1' in sample.splitlines():
                    if boot_uptime is None:
                        boot_uptime = up
                    if not desktop.exists():
                        screenshot(desktop)
                    if up >= boot_uptime + 120 and not post_boot.exists():
                        screenshot(post_boot)
                        state = shell('timeout 3 dumpsys activity activities | grep -E "topResumedActivity|mResumedActivity"; timeout 3 dumpsys window | grep -E "mCurrentFocus|mFocusedApp" | head -8', 8)
                        note(f'desktop state {state}')
                        if post_boot.exists():
                            note(f'120 second observation complete; boot first seen at {boot_uptime}')
                            return
            elif seen_guest:
                result = invoke(fastboot)
                if result and b'HA1W0JA3' in result.stdout:
                    note('same device returned to Fastboot')
                    return
            time.sleep(3)
        note('observation timeout')


if __name__ == '__main__':
    main()
