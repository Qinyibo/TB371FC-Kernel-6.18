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

$capDir = 'D:\capture\test-124-nobootanim'
if ((Test-Path $capDir) -and ((Get-ChildItem -Force $capDir).Count -eq 0)) {
    Remove-Item -Force $capDir
}

& 'D:\capture\run-test-082.ps1' -Tag test-124-nobootanim -Reboot -Seconds 360 -PostLossSeconds 90 -AdbPort 5038
$m = Get-Content 'D:\capture\test-124-nobootanim-aux\run-manifest.json' | ConvertFrom-Json
$p = Get-Process -Id $m.pids.collector -ErrorAction SilentlyContinue

$env:ADB_LIBUSB = '1'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$scratchDir = '<HOST-HOME>\.gemini\antigravity\brain\b627741f-03c8-4bcf-be59-1dbb7a492eb0\scratch'
$didPre = $false
$pushedPost = $false
$did205 = $false
$did270 = $false
$did330 = $false

while ($p -and !$p.HasExited) {
    try {
        $st = (& $adb -P 5038 get-state 2>$null) -join ""
        if ($st.Trim() -eq 'device') {
            $upRaw = (& $adb -P 5038 shell 'cat /proc/uptime' 2>$null) -join ""
            $upSec = [double](($upRaw.Trim() -split '\s+')[0])
            if (-not $didPre -and $upSec -ge 115 -and $upSec -lt 175) {
                New-Item -ItemType Directory -Force -Path $capDir | Out-Null
                & $adb -P 5038 push "$scratchDir\pre185_nobootanim.sh" /data/local/tmp/pre185_nobootanim.sh 2>&1 | Out-Null
                $res = & $adb -P 5038 shell "sh /data/local/tmp/pre185_nobootanim.sh" 2>&1
                $res | Out-File -FilePath "$capDir\pre185-verify.txt" -Encoding utf8
                $didPre = $true
                Write-Output "PRE185_VERIFIED_OK uptime=$upSec"
            }
            if (-not $pushedPost -and $upSec -ge 180) {
                & $adb -P 5038 push "$scratchDir\post185_nobootanim.sh" /data/local/tmp/post185_nobootanim.sh 2>&1 | Out-Null
                $pushedPost = $true
            }
            if ($pushedPost -and -not $did205 -and $upSec -ge 205) {
                $res = & $adb -P 5038 shell "sh /data/local/tmp/post185_nobootanim.sh" 2>&1
                $res | Out-File -FilePath "$capDir\post185-t205.txt" -Encoding utf8
                $did205 = $true
                Write-Output "POST185_205_OK uptime=$upSec"
            }
            if ($pushedPost -and -not $did270 -and $upSec -ge 270) {
                $res = & $adb -P 5038 shell "sh /data/local/tmp/post185_nobootanim.sh" 2>&1
                $res | Out-File -FilePath "$capDir\post185-t270.txt" -Encoding utf8
                $did270 = $true
                Write-Output "POST185_270_OK uptime=$upSec"
            }
            if ($pushedPost -and -not $did330 -and $upSec -ge 330) {
                $res = & $adb -P 5038 shell "sh /data/local/tmp/post185_nobootanim.sh" 2>&1
                $res | Out-File -FilePath "$capDir\post185-t330.txt" -Encoding utf8
                $did330 = $true
                Write-Output "POST185_330_OK uptime=$upSec"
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
