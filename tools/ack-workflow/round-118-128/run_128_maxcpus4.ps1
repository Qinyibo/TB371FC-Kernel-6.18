$ErrorActionPreference = 'Continue'
$fb = 'E:\android-sdk\platform-tools\fastboot.exe'

Write-Output '=== FASTBOOT PREFLIGHT ==='
$devs = (& $fb devices 2>&1 | ForEach-Object { "$_" }) -join "`n"
Write-Output $devs
if ($devs -notmatch '<DEVICE-SERIAL>\s+fastboot') { throw "<DEVICE-SERIAL> not in fastboot" }

foreach ($gv in @('product', 'current-slot', 'unlocked', 'partition-size:recovery_a')) {
    $out = (& $fb getvar $gv 2>&1 | ForEach-Object { "$_" }) -join ' '
    Write-Output "$gv -> $out"
    if ($gv -eq 'product' -and $out -notmatch 'product:\s*spinel') { throw "unexpected product: $out" }
    if ($gv -eq 'current-slot' -and $out -notmatch 'current-slot:\s*a') { throw "unexpected slot: $out" }
    if ($gv -eq 'unlocked' -and $out -notmatch 'unlocked:\s*yes') { throw "not unlocked: $out" }
    if ($gv -eq 'partition-size:recovery_a' -and $out -notmatch 'partition-size:recovery_a:\s*0x6400000') { throw "unexpected recovery_a size: $out" }
}

$capDir = 'D:\capture\test-128-maxcpus4'
if ((Test-Path $capDir) -and ((Get-ChildItem -Force $capDir).Count -eq 0)) {
    Remove-Item -Force $capDir
}

& 'D:\capture\run-test-082.ps1' -Tag test-128-maxcpus4 -Recovery 'D:\capture\test-128-maxcpus4-img\tb371fc-android16-firststage.img' -Reboot -Seconds 420 -PostLossSeconds 90 -AdbPort 5038
$m = Get-Content 'D:\capture\test-128-maxcpus4-aux\run-manifest.json' | ConvertFrom-Json
$p = Get-Process -Id $m.pids.collector -ErrorAction SilentlyContinue

$env:ADB_LIBUSB = '1'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$scratchDir = '<HOST-HOME>\.gemini\antigravity\brain\b627741f-03c8-4bcf-be59-1dbb7a492eb0\scratch'
$didPre = $false
$did205 = $false
$didDesk = $false
$lastPollUp = -100.0
$pollLines = @()

while ($p -and !$p.HasExited) {
    try {
        $st = (& $adb -P 5038 get-state 2>$null) -join ""
        if ($st.Trim() -eq 'device') {
            $upRaw = (& $adb -P 5038 shell 'cat /proc/uptime' 2>$null) -join ""
            $upSec = [double](($upRaw.Trim() -split '\s+')[0])
            if (-not $didPre -and $upSec -ge 115 -and $upSec -lt 175) {
                New-Item -ItemType Directory -Force -Path $capDir | Out-Null
                foreach ($sh in @('pre185_ro.sh', 'post185_60hz.sh', 'live_poll.sh', 'live_desk.sh')) {
                    & $adb -P 5038 push "$scratchDir\$sh" "/data/local/tmp/$sh" 2>&1 | Out-Null
                }
                $res = & $adb -P 5038 shell 'sh /data/local/tmp/pre185_ro.sh; echo === CPU_ONLINE ===; cat /sys/devices/system/cpu/online' 2>&1
                $res | Out-File -FilePath "$capDir\pre185-verify.txt" -Encoding utf8
                $didPre = $true
                Write-Output "PRE185_VERIFIED_OK uptime=$upSec"
            }
            if ($didPre -and -not $did205 -and $upSec -ge 205) {
                $res = & $adb -P 5038 shell 'sh /data/local/tmp/post185_60hz.sh' 2>&1
                $res | Out-File -FilePath "$capDir\post185-t205.txt" -Encoding utf8
                $did205 = $true
                $lastPollUp = $upSec
                Write-Output "POST185_205_OK uptime=$upSec"
            }
            if ($did205 -and ($upSec - $lastPollUp) -ge 15) {
                $lastPollUp = $upSec
                $pl = (& $adb -P 5038 shell 'sh /data/local/tmp/live_poll.sh' 2>&1) -join ''
                Write-Output "POLL $pl"
                $pollLines += $pl
                $pollLines | Out-File -FilePath "$capDir\poll.txt" -Encoding utf8
                if (-not $didDesk -and $pl -match 'bc=1\b') {
                    $desk = & $adb -P 5038 shell 'sh /data/local/tmp/live_desk.sh' 2>&1
                    $desk | Out-File -FilePath "$capDir\desktop-ok.txt" -Encoding utf8
                    $didDesk = $true
                    Write-Output 'DESKTOP_BOOT_COMPLETED_OK'
                }
            }
        }
    } catch {}
    Start-Sleep -Seconds 2
}

foreach ($k in @('usbMonitor','descriptor','adbWatch')) {
    $id = $m.pids.$k
    if ($id) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}
Write-Output 'COLLECTOR_DONE'
