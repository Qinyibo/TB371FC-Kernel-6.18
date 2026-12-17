# Strip CRLF -> LF on both shell scripts first
foreach ($f in @('pre185_staticfb.sh', 'post185_staticfb.sh')) {
    $fp = Join-Path '<HOST-HOME>\.gemini\antigravity\brain\b627741f-03c8-4bcf-be59-1dbb7a492eb0\scratch' $f
    $txt = [System.IO.File]::ReadAllText($fp) -replace "`r`n", "`n"
    [System.IO.File]::WriteAllText($fp, $txt, (New-Object System.Text.UTF8Encoding($false)))
}

& 'D:\capture\run-test-082.ps1' -Tag test-122-staticfb -Reboot -Seconds 360 -PostLossSeconds 90 -AdbPort 5038
$m = Get-Content 'D:\capture\test-122-staticfb-aux\run-manifest.json' | ConvertFrom-Json
$p = Get-Process -Id $m.pids.collector -ErrorAction SilentlyContinue

$env:ADB_LIBUSB = '1'
$adb = 'E:\android-sdk\platform-tools\adb.exe'
$pre185Sh = '<HOST-HOME>\.gemini\antigravity\brain\b627741f-03c8-4bcf-be59-1dbb7a492eb0\scratch\pre185_staticfb.sh'
$post185Sh = '<HOST-HOME>\.gemini\antigravity\brain\b627741f-03c8-4bcf-be59-1dbb7a492eb0\scratch\post185_staticfb.sh'

$donePre = $false
$done205 = $false
$done270 = $false

while ($p -and !$p.HasExited) {
    try {
        $st = (& $adb -P 5038 get-state 2>$null) -join ""
        if ($st.Trim() -eq 'device') {
            $upRaw = (& $adb -P 5038 shell 'cat /proc/uptime' 2>$null) -join ""
            $upSec = 0.0
            if ($upRaw -match '([0-9]+\.[0-9]+)') { $upSec = [double]$Matches[1] }

            if (-not $donePre -and $upSec -ge 115 -and $upSec -lt 175) {
                & $adb -P 5038 push $pre185Sh /data/local/tmp/pre185.sh 2>&1 | Out-Null
                $res = & $adb -P 5038 shell 'sh /data/local/tmp/pre185.sh' 2>&1
                $res | Out-File -FilePath 'D:\capture\test-122-staticfb\pre185-verify.txt' -Encoding utf8
                $donePre = $true
                Write-Output "PRE185_STATICFB_OK uptime=$upSec"
            } elseif ($donePre -and -not $done205 -and $upSec -ge 205) {
                & $adb -P 5038 push $post185Sh /data/local/tmp/post185.sh 2>&1 | Out-Null
                $res = & $adb -P 5038 shell 'sh /data/local/tmp/post185.sh' 2>&1
                $res | Out-File -FilePath 'D:\capture\test-122-staticfb\post185-t205.txt' -Encoding utf8
                $done205 = $true
                Write-Output "POST185_T205_OK uptime=$upSec"
            } elseif ($donePre -and -not $done270 -and $upSec -ge 270) {
                $res = & $adb -P 5038 shell 'sh /data/local/tmp/post185.sh' 2>&1
                $res | Out-File -FilePath 'D:\capture\test-122-staticfb\post185-t270.txt' -Encoding utf8
                $done270 = $true
                Write-Output "POST185_T270_OK uptime=$upSec"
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
