& 'D:\capture\run-test-082.ps1' -Tag test-121b -Recovery 'D:\capture\test-121b-img\tb371fc-android16-firststage.img' -Reboot -Seconds 360 -PostLossSeconds 90 -AdbPort 5038
$m = Get-Content 'D:\capture\test-121b-aux\run-manifest.json' | ConvertFrom-Json
$p = Get-Process -Id $m.pids.collector -ErrorAction SilentlyContinue

$env:ADB_LIBUSB = '1'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$verified = $false
$verifyOut = 'D:\capture\test-121b\pre185-verify.txt'

while ($p -and !$p.HasExited) {
    if (-not $verified) {
        try {
            $st = (& $adb -P 5038 get-state 2>$null) -join ""
            if ($st.Trim() -eq 'device') {
                $upRaw = (& $adb -P 5038 shell 'cat /proc/uptime' 2>$null) -join ""
                $upSec = [double](($upRaw.Trim() -split '\s+')[0])
                if ($upSec -ge 115 -and $upSec -lt 175) {
                    $cmd = @'
echo "=== PRE185 VERIFY uptime=$(cat /proc/uptime) ==="
echo "=== CMDLINE ==="
cat /proc/cmdline
echo "=== WDT_PROBE_DMESG ==="
dmesg | grep -iE "pseudo-NMI|GICv3|NMI watchdog|TB371FC_WDT_PROBE|armv8_pmuv3|hardlockup|ramoops|pstore" | head -n 40
echo "=== INTERRUPTS_T0 ==="
grep -iE "NMI|PMU|wdt_bark|IPI|arch_timer" /proc/interrupts
sleep 3
echo "=== INTERRUPTS_T3 ==="
grep -iE "NMI|PMU|wdt_bark|IPI|arch_timer" /proc/interrupts
echo "=== WATCHDOG0_SYSFS ==="
echo "pidof_watchdogd=$(pidof watchdogd)"
for f in state timeout pretimeout pretimeout_governor available_governors identity bootstatus; do
  [ -r "/sys/class/watchdog/watchdog0/$f" ] && echo "  $f=$(tr '\n' ' ' < /sys/class/watchdog/watchdog0/$f)"
done
echo "=== SYSCTL_PARAMS ==="
for p in /proc/sys/kernel/watchdog_thresh /proc/sys/kernel/nmi_watchdog /proc/sys/kernel/soft_watchdog /proc/sys/kernel/panic_on_rcu_stall /sys/module/rcupdate/parameters/rcu_cpu_stall_timeout; do
  [ -r "$p" ] && echo "  $p=$(cat $p)"
done
echo "=== PSTORE_AND_BACKLIGHT ==="
ls -la /sys/fs/pstore/ 2>&1
for f in brightness actual_brightness max_brightness bl_power; do
  [ -r "/sys/class/backlight/5-0011/$f" ] && echo "  5-0011/$f=$(cat /sys/class/backlight/5-0011/$f)"
done
'@
                    $cmdUnix = ($cmd -replace "`r", "")
                    $res = & $adb -P 5038 shell $cmdUnix 2>&1
                    $res | Out-File -FilePath $verifyOut -Encoding utf8
                    $verified = $true
                    Write-Output "PRE185_VERIFIED_OK uptime=$upSec"
                }
            }
        } catch {}
    }
    Start-Sleep -Seconds 2
}

foreach ($k in @('usbMonitor','descriptor','adbWatch')) {
    $id = $m.pids.$k
    if ($id) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}
Write-Output 'COLLECTOR_DONE'
