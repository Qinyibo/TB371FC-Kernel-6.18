import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run_case(source, mode, cli_args):
    with tempfile.TemporaryDirectory(prefix=f'kexec-check-{mode}-') as temp:
        fixture = Path(temp)
        (fixture / 'payload').mkdir()
        (fixture / 'payload/cmdline').write_text('rdinit=/init\n')
        (fixture / 'loaded').write_text('1\n' if mode == 'occupied' else '0\n')
        (fixture / 'gadget').mkdir()
        (fixture / 'gadget/UDC').write_text('a600000.dwc3\n')
        udc_dir = fixture / 'udc_class/a600000.dwc3'
        udc_dir.mkdir(parents=True)
        initial_state = (
            'configured\n'
            if mode in ('handoff-exec-fails', 'handoff-disconnect-lost', 'handoff-no-watchdog',
                        'handoff-cmdline-off')
            else 'not attached\n'
        )
        (udc_dir / 'state').write_text(initial_state)
        wdt_root = fixture / 'wdt'
        wdt_root.mkdir()
        if mode not in ('handoff-no-watchdog', 'handoff-cmdline-off'):
            (wdt_root / '17c10000.qcom,wdt').mkdir()
            (wdt_root / '17c10000.qcom,wdt/disable').write_text('0\n')
        cmdline = 'rdinit=/init panic=0'
        if mode == 'handoff-cmdline-off':
            cmdline += ' watchdog_v2.enable=0'
        (fixture / 'proc_cmdline').write_text(cmdline + '\n')

        busybox = fixture / 'mock-busybox'
        busybox.write_text('''#!/bin/sh
read_udc() {
    tr -d '\\r\\n' < "$FIXTURE/gadget/UDC" 2>/dev/null || true
}
case "$1" in
    sha256sum)
        [ "$MODE" != bad-checksum ]
        ;;
    sleep)
        dur=${2:-0}
        udc=$(read_udc)
        printf 'sleep %s|udc=%s\\n' "$dur" "$udc" >> "$FIXTURE/trace"
        if [ "$dur" = 1 ] && [ "$MODE" = handoff-exec ]; then
            ticks=0
            if [ -r "$FIXTURE/ticks" ]; then
                read -r ticks < "$FIXTURE/ticks"
            fi
            ticks=$((ticks + 1))
            printf '%s\\n' "$ticks" > "$FIXTURE/ticks"
            if [ "$ticks" -ge 2 ]; then
                printf 'configured\\n' > "$FIXTURE/udc_class/a600000.dwc3/state"
            fi
        elif [ "$dur" = 12 ] && [ "$MODE" = handoff-disconnect-lost ]; then
            printf 'suspended\\n' > "$FIXTURE/udc_class/a600000.dwc3/state"
        elif [ "$dur" = 2 ]; then
            if [ -n "$udc" ]; then
                printf 'ERROR: UDC not cleared before sleep 2 (%s)\\n' "$udc" >> "$FIXTURE/trace"
                exit 91
            fi
        fi
        exit 0
        ;;
    grep)
        shift
        exec grep "$@"
        ;;
    tail)
        shift
        exec tail "$@"
        ;;
    dmesg)
        printf 'msm_watchdog 17c10000.qcom,wdt: Failed to deactivate secure wdog\n'
        ;;
    *)
        exit 1
        ;;
esac
''')

        kexec = fixture / 'mock-kexec'
        kexec.write_text('''#!/bin/sh
udc=$(tr -d '\\r\\n' < "$FIXTURE/gadget/UDC" 2>/dev/null || true)
printf '%s\\n' "$*" >> "$FIXTURE/actions"
printf 'kexec %s|udc=%s\\n' "$*" "$udc" >> "$FIXTURE/trace"
case "$*" in
    '-c -l ./Image --dtb=./board.dtb --initrd=./initramfs.cpio.gz --append=rdinit=/init')
        if [ "$MODE" = load-fails ]; then
            exit 1
        fi
        printf '1\\n' > "$FIXTURE/loaded"
        ;;
    '-u')
        printf '0\\n' > "$FIXTURE/loaded"
        ;;
    '-e')
        if [ -n "$udc" ]; then
            printf 'ERROR: UDC still bound at kexec -e (%s)\\n' "$udc" >> "$FIXTURE/trace"
            exit 92
        fi
        if [ "$MODE" = handoff-exec-fails ]; then
            exit 7
        fi
        exit 0
        ;;
    *)
        exit 1
        ;;
esac
''')

        for file in (busybox, kexec):
            file.chmod(0o755)

        replacements = {
            '/bin/busybox': str(busybox),
            '/sys/kernel/kexec_loaded': str(fixture / 'loaded'),
            '/payload': str(fixture / 'payload'),
            '/sys/kernel/config/usb_gadget/tb371fc-diag': str(fixture / 'gadget'),
            '/sys/class/udc': str(fixture / 'udc_class'),
            '/sys/bus/platform/drivers/msm_watchdog': str(wdt_root),
            '/proc/cmdline': str(fixture / 'proc_cmdline'),
            '/dev/kmsg': str(fixture / 'log'),
            '/sbin/kexec': str(kexec),
        }
        script = source.replace('> /dev/kmsg', '>> /dev/kmsg')
        for original, replacement in replacements.items():
            script = script.replace(original, replacement)
        entry = fixture / 'loader.sh'
        entry.write_text(script)

        result = subprocess.run(
            ['dash', str(entry), *cli_args],
            capture_output=True,
            text=True,
            timeout=5,
            env={**os.environ, 'FIXTURE': temp, 'MODE': mode},
        )
        log = (fixture / 'log').read_text() if (fixture / 'log').exists() else ''
        actions = (
            (fixture / 'actions').read_text().splitlines()
            if (fixture / 'actions').exists()
            else []
        )
        trace = (
            (fixture / 'trace').read_text().splitlines()
            if (fixture / 'trace').exists()
            else []
        )
        udc_final = (fixture / 'gadget/UDC').read_text().strip()
        loaded_final = (fixture / 'loaded').read_text().strip()
        wdt_file = wdt_root / '17c10000.qcom,wdt/disable'
        wdt_final = wdt_file.read_text().strip() if wdt_file.exists() else None
        load_cmd = '-c -l ./Image --dtb=./board.dtb --initrd=./initramfs.cpio.gz --append=rdinit=/init'

        if mode in ('load-unload', 'default-load-unload'):
            assert result.returncode == 0, (mode, result.returncode, result.stderr, log)
            assert actions == [load_cmd, '-u'], actions
            assert 'kexec_loaded=1' in log and 'kexec_loaded=0 after unload' in log, log
            assert udc_final == 'a600000.dwc3', udc_final
            assert loaded_final == '0', loaded_final
            assert not any(line.startswith('kexec -e') for line in trace), trace
        elif mode in ('bad-checksum', 'occupied', 'load-fails'):
            assert result.returncode == 1, (mode, result.returncode, log)
            assert actions == ([load_cmd] if mode == 'load-fails' else []), actions
            assert 'kexec_loaded=1' not in log, log
            assert not any(line.startswith('kexec -e') for line in trace), trace
        elif mode in ('handoff-exec', 'handoff-exec-fails'):
            assert result.returncode == 1, (mode, result.returncode, result.stderr, log)
            assert actions == [load_cmd, '-e', '-u'], actions
            expected_status = 0 if mode == 'handoff-exec' else 7
            assert '6.18 diagnostic kexec_loaded=1' in log, log
            assert '6.18 handoff armed: disconnecting USB and executing kexec in 12 seconds' in log, log
            assert f'6.18 handoff returned unexpectedly (kexec status {expected_status})' in log, log
            assert wdt_final == '1', wdt_final
            assert log.index('MSM apps watchdog disabled') < log.index('6.18 handoff armed'), log
            assert '6.18 diagnostic kexec_loaded=0 after unload' in log, log
            assert udc_final == 'a600000.dwc3', udc_final
            assert loaded_final == '0', loaded_final
            expected_sequence = [
                f'kexec {load_cmd}|udc=a600000.dwc3',
                'sleep 12|udc=a600000.dwc3',
                'sleep 2|udc=',
                'kexec -e|udc=',
                'kexec -u|udc=a600000.dwc3',
            ]
            filtered = [line for line in trace if not line.startswith('sleep 1|')]
            assert filtered == expected_sequence, (filtered, trace)
        elif mode == 'handoff-host-timeout':
            assert result.returncode == 1, (mode, result.returncode, log)
            assert actions == [load_cmd, '-u'], actions
            assert '6.18 handoff cancelled: USB host did not configure CDC ACM' in log, log
            assert '6.18 diagnostic kexec_loaded=0 after unload' in log, log
            assert udc_final == 'a600000.dwc3', udc_final
            assert loaded_final == '0', loaded_final
            assert trace.count('sleep 1|udc=a600000.dwc3') >= 45, len(trace)
            assert wdt_final == '0', wdt_final
        elif mode == 'handoff-cmdline-off':
            assert result.returncode == 1, (mode, result.returncode, log)
            assert actions == [load_cmd, '-e', '-u'], actions
            assert 'MSM apps watchdog not started (watchdog_v2.enable=0)' in log, log
            assert log.index('watchdog not started') < log.index('6.18 handoff armed'), log
            assert udc_final == 'a600000.dwc3', udc_final
        elif mode == 'handoff-no-watchdog':
            assert result.returncode == 1, (mode, result.returncode, log)
            assert actions == [load_cmd, '-u'], actions
            assert '6.18 handoff cancelled: MSM apps watchdog could not be disabled' in log, log
            assert '4.19 log: msm_watchdog 17c10000.qcom,wdt: Failed to deactivate secure wdog' in log, log
            assert '6.18 handoff armed' not in log, log
            assert udc_final == 'a600000.dwc3', udc_final
            assert loaded_final == '0', loaded_final
        elif mode == 'handoff-disconnect-lost':
            assert result.returncode == 1, (mode, result.returncode, log)
            assert actions == [load_cmd, '-u'], actions
            assert '6.18 handoff armed: disconnecting USB and executing kexec in 12 seconds' in log, log
            assert '6.18 handoff cancelled: could not disconnect the configured USB gadget' in log, log
            assert '6.18 diagnostic kexec_loaded=0 after unload' in log, log
            assert udc_final == 'a600000.dwc3', udc_final
            assert loaded_final == '0', loaded_final
        elif mode == 'invalid-mode':
            assert result.returncode == 2, (mode, result.returncode)
            assert actions == [], actions
            assert log == '', log
        else:
            raise AssertionError(f'Unknown test mode {mode}')
        print(f'PASS {mode}')


def main():
    source = Path(sys.argv[1]).read_text()
    cases = [
        ('default-load-unload', []),
        ('load-unload', ['--load-only']),
        ('bad-checksum', ['--load-only']),
        ('occupied', ['--load-only']),
        ('load-fails', ['--load-only']),
        ('handoff-exec', ['--handoff']),
        ('handoff-exec-fails', ['--handoff']),
        ('handoff-host-timeout', ['--handoff']),
        ('handoff-disconnect-lost', ['--handoff']),
        ('handoff-no-watchdog', ['--handoff']),
        ('handoff-cmdline-off', ['--handoff']),
        ('invalid-mode', ['--bogus']),
    ]
    for mode, cli_args in cases:
        run_case(source, mode, cli_args)


if __name__ == '__main__':
    main()
