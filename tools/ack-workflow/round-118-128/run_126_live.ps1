$ErrorActionPreference = 'Continue'
$env:ADB_LIBUSB = '1'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$scratch = '<HOST-HOME>\.gemini\antigravity\brain\b627741f-03c8-4bcf-be59-1dbb7a492eb0\scratch'
$cap = 'D:\capture\test-126-live'

$st = (& $adb -P 5038 get-state 2>&1) -join ''
Write-Output "INITIAL_ADB_STATE=$st"
if ($st.Trim() -ne 'device') {
    Write-Output 'DEVICE_NOT_ON_ADB'
    exit 2
}

New-Item -ItemType Directory -Force -Path $cap | Out-Null

Write-Output '=== STEP 1: E1 IO PROBE ==='
& $adb -P 5038 push "$scratch\live_probe_e1_io.sh" /data/local/tmp/live_probe_e1_io.sh 2>&1 | Out-Null
$e1Out = & $adb -P 5038 shell "sh /data/local/tmp/live_probe_e1_io.sh" 2>&1
$e1Out | Out-File -FilePath "$cap\e1-io.txt" -Encoding utf8
$e1Text = ($e1Out | ForEach-Object { "$_" }) -join "`n"
$stAfterE1 = (& $adb -P 5038 get-state 2>$null) -join ''
if ($e1Text -notmatch 'E1_IO_SURVIVED_OK' -or $stAfterE1.Trim() -ne 'device') {
    Write-Output "E1_FROZE_DEVICE state=$stAfterE1"
    exit 3
}
Write-Output "E1_IO_SURVIVED_OK state=$stAfterE1"

Write-Output '=== STEP 2: E2 HAL-STOP + START ZYGOTE ==='
$pLog = Start-Process -FilePath $adb -ArgumentList @('-P', '5038', 'logcat', '-v', 'threadtime', '-T', '1') -RedirectStandardOutput "$cap\e2-logcat.txt" -RedirectStandardError "$cap\e2-logcat.err.txt" -NoNewWindow -PassThru
$pKmsg = Start-Process -FilePath $adb -ArgumentList @('-P', '5038', 'shell', 'dmesg -w') -RedirectStandardOutput "$cap\e2-dmesg.txt" -RedirectStandardError "$cap\e2-dmesg.err.txt" -NoNewWindow -PassThru

& $adb -P 5038 push "$scratch\live_probe_e2_halstop_zygote.sh" /data/local/tmp/live_probe_e2_halstop_zygote.sh 2>&1 | Out-Null
& $adb -P 5038 push "$scratch\live_poll.sh" /data/local/tmp/live_poll.sh 2>&1 | Out-Null
& $adb -P 5038 push "$scratch\live_desk.sh" /data/local/tmp/live_desk.sh 2>&1 | Out-Null
$e2Start = & $adb -P 5038 shell "sh /data/local/tmp/live_probe_e2_halstop_zygote.sh" 2>&1
$e2Start | Out-File -FilePath "$cap\e2-start.txt" -Encoding utf8

$pollLog = @()
$failCount = 0
for ($i = 1; $i -le 24; $i++) {
    Start-Sleep -Seconds 5
    $stPoll = (& $adb -P 5038 get-state 2>$null) -join ''
    if ($stPoll.Trim() -ne 'device') {
        $failCount++
        $line = "poll=$i adb_state=$($stPoll.Trim()) fail=$failCount"
        Write-Output $line
        $pollLog += $line
        if ($failCount -ge 3) {
            Write-Output 'E2_DEVICE_FROZE'
            break
        }
        continue
    }
    $res = (& $adb -P 5038 shell "sh /data/local/tmp/live_poll.sh" 2>$null) -join ''
    if ([string]::IsNullOrWhiteSpace($res)) {
        $failCount++
        $line = "poll=$i shell_empty fail=$failCount"
        Write-Output $line
        $pollLog += $line
        if ($failCount -ge 3) {
            Write-Output 'E2_DEVICE_FROZE'
            break
        }
        continue
    }
    $failCount = 0
    $line = "poll=$i $res"
    Write-Output $line
    $pollLog += $line
    if ($res -match 'bc=1\b') {
        $desk = & $adb -P 5038 shell "sh /data/local/tmp/live_desk.sh" 2>&1
        $desk | Out-File -FilePath "$cap\e2-desktop-ok.txt" -Encoding utf8
        Write-Output 'E2_BOOT_COMPLETED_OK'
        break
    }
}
$pollLog | Out-File -FilePath "$cap\e2-poll.txt" -Encoding utf8

foreach ($proc in @($pLog, $pKmsg)) {
    if ($proc -and !$proc.HasExited) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
}
Write-Output 'LIVE_PROBE_DONE'
