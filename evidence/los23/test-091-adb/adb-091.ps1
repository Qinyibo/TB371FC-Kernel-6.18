# test-091: authenticated ADB first, then the two 085 DAC fixes with read-back,
# then a watchdog identity/timeout probe.  Everything is logged with timestamps.
[CmdletBinding()]
param(
    [string]$Out = 'D:\capture\test-091\adb-091.log',
    [int]$Port = 5038,
    [int]$Seconds = 900
)
$ErrorActionPreference = 'Continue'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$env:ANDROID_ADB_SERVER_PORT = "$Port"
$env:ADB_LIBUSB = '1'

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null
function Log($m) { Add-Content -LiteralPath $Out -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) }
function Sh($cmd) { return ((& $adb -P $Port shell $cmd 2>&1) -join ' ') }

Log "watch start port=$Port"
$deadline = (Get-Date).AddSeconds($Seconds)
$seen = $false; $done = $false; $lastSample = Get-Date; $lastAlive = Get-Date

while ((Get-Date) -lt $deadline) {
    $devs = & $adb -P $Port devices 2>&1
    $hit = @($devs | Where-Object { $_ -match '\t(device|unauthorized|offline)$' })

    if ($hit.Count -gt 0) {
        if (-not $seen) { $seen = $true; Log ("ADB SIGHT: " + ($hit -join ' | ')) }
        $state = ($hit[0] -split '\t')[-1]

        if ($state -eq 'device' -and -not $done) {
            $done = $true
            Log 'SETUP BEGIN'
            Log ('uptime=' + (Sh 'cat /proc/uptime'))
            Log ('whoami=' + (Sh 'id -u') + ' secure=' + (Sh 'getprop ro.adb.secure') + ' boot_completed=' + (Sh 'getprop sys.boot_completed'))

            Log '-- DAC before --'
            Log (Sh "stat -Lc '%a %u %g %n' /sys/class/backlight /dev/block/bootdevice /dev/block/bootdevice/by-name")
            Sh 'chmod 0755 /sys/class/backlight' | Out-Null
            Sh 'chmod 0711 /dev/block/bootdevice' | Out-Null
            Sh 'chmod 0711 /dev/block/bootdevice/by-name' | Out-Null
            Log '-- DAC after --'
            Log (Sh "stat -Lc '%a %u %g %n' /sys/class/backlight /dev/block/bootdevice /dev/block/bootdevice/by-name")

            Log '-- watchdog inventory --'
            Log ('classes=' + (Sh 'ls /sys/class/watchdog 2>&1'))
            foreach ($w in @('watchdog0','watchdog1')) {
                Log ("$w identity=" + (Sh "cat /sys/class/watchdog/$w/identity 2>&1"))
                Log ("$w state=" + (Sh "cat /sys/class/watchdog/$w/state 2>&1") + ' timeout=' + (Sh "cat /sys/class/watchdog/$w/timeout 2>&1") + ' pretimeout=' + (Sh "cat /sys/class/watchdog/$w/pretimeout 2>&1") + ' timeleft=' + (Sh "cat /sys/class/watchdog/$w/timeleft 2>&1") + ' bootstatus=' + (Sh "cat /sys/class/watchdog/$w/bootstatus 2>&1"))
            }
            Log ('cmdline=' + (Sh 'cat /proc/cmdline'))
            Log ('dmesg-wd=' + (Sh "dmesg | grep -iE 'watchdog' | tail -12"))

            Log '-- adjust effective timeout (probe only, read back) --'
            Log ('write timeout=40 rc: ' + (Sh 'echo 40 > /sys/class/watchdog/watchdog0/timeout 2>&1; echo rc=$?'))
            Log ('readback timeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/timeout 2>&1'))
            Log ('write pretimeout=15 rc: ' + (Sh 'echo 15 > /sys/class/watchdog/watchdog0/pretimeout 2>&1; echo rc=$?'))
            Log ('readback pretimeout=' + (Sh 'cat /sys/class/watchdog/watchdog0/pretimeout 2>&1'))
            Log 'SETUP END'
        }

        if (((Get-Date) - $lastSample).TotalSeconds -ge 5) {
            $lastSample = Get-Date; $lastAlive = Get-Date
            Log ("sample up=" + (Sh 'cat /proc/uptime') +
                 " boot_completed=" + (Sh 'getprop sys.boot_completed') +
                 " bootanim=" + (Sh 'getprop init.svc.bootanim') +
                 " sf=" + (Sh 'getprop init.svc.surfaceflinger') +
                 " powerctl=" + (Sh 'getprop sys.powerctl') +
                 " wd_timeleft=" + (Sh 'cat /sys/class/watchdog/watchdog0/timeleft 2>&1') +
                 " dpu_to=" + (Sh "dmesg | grep -c 'frame done timeout'"))
        }
    } elseif ($seen) {
        if (((Get-Date) - $lastAlive).TotalSeconds -gt 10) { Log 'DEVICE GONE'; break }
    }
    Start-Sleep -Milliseconds 900
}
Log "watch end seen=$seen done=$done"
