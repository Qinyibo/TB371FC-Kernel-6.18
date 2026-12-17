& 'D:\capture\run-test-082.ps1' -Tag test-118b -Recovery 'D:\capture\test-118-img\tb371fc-android16-firststage.img' -Reboot -Seconds 280 -PostLossSeconds 90 -AdbPort 5038
$m = Get-Content 'D:\capture\test-118b-aux\run-manifest.json' | ConvertFrom-Json
$p = Get-Process -Id $m.pids.collector -ErrorAction SilentlyContinue
if ($p) { $p.WaitForExit() }
foreach ($k in @('usbMonitor','descriptor','adbWatch')) {
    $id = $m.pids.$k
    if ($id) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}
Write-Output 'COLLECTOR_DONE'
