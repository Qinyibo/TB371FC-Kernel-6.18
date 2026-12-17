# Host guard: keep the SDK adb server as the only adb server, so it can claim
# the device's MI_02 (WinUSB) interface before Oppo Connect's daemon does.
#
# Background: Oppo Connect runs its own adb (36.0.1) which respawns on 5037 and
# grabs the WinUSB interface first; the SDK server on 5038 then enumerates
# nothing at all.  084's evidence shows the same shape (Oppo saw the device as
# unauthorized, the authorized SDK session got no shell).
[CmdletBinding()]
param(
    [string]$Log = 'D:\capture\test-091\host-guard.log',
    [int]$Seconds = 1200,
    [int]$Port = 5038
)
$ErrorActionPreference = 'Continue'
$sdk = 'E:\android-sdk\platform-tools\adb.exe'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Log) | Out-Null
function Log($m) { Add-Content -LiteralPath $Log -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss.fff'), $m) }

Log "guard start port=$Port"
$deadline = (Get-Date).AddSeconds($Seconds)
$killed = 0
$started = $false

while ((Get-Date) -lt $deadline) {
    # 1. kill any adb that is not the SDK binary
    $foreign = Get-CimInstance Win32_Process -Filter "Name='adb.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.ExecutablePath -and $_.ExecutablePath -ne $sdk }
    foreach ($p in $foreign) {
        Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue
        $killed++
        Log ("killed foreign adb pid={0} path={1}" -f $p.ProcessId, $p.ExecutablePath)
    }

    # 2. make sure the SDK server is up on our port
    $listen = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if (-not $listen) {
        $env:ANDROID_ADB_SERVER_PORT = "$Port"
        & $sdk -P $Port start-server 2>&1 | Out-Null
        if (-not $started) { $started = $true; Log 'sdk server started' }
    }

    Start-Sleep -Seconds 2
}

Log "guard end killed=$killed"
