[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^test-[a-z0-9-]+$')][string]$Tag,
    [Parameter(Mandatory)][string]$BuildPath,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedHash,
    [string]$BaselineReadback = '\\wsl.localhost\Ubuntu-24.04\var\tmp\tb371fc-codex-ack-149-readback',
    [ValidateRange(600, 1800)][int]$CaptureSeconds = 825,
    [switch]$GuardOnly
)

$ErrorActionPreference = 'Stop'
$fb = 'D:/TB371FC/platform-tools/fastboot.exe'
$serial = 'HA1W0JA3'
$backup = 'C:/Users/Administrator/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img'
$destination = "D:/capture/$Tag-img"

function Assert-FastbootDevice {
    $devices = @(& $fb devices -l | Where-Object { $_ -match '\bfastboot\b' })
    if ($LASTEXITCODE -or $devices.Count -ne 1 -or $devices[0] -notmatch '^HA1W0JA3\s') {
        throw 'The same TB371FC must be the only Fastboot device'
    }
}

if (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object CommandLine -match 'los23-evidence-collect|test-firststage') {
    throw 'Another capture owns the serial port'
}
Assert-FastbootDevice
$expected = [ordered]@{product='spinel';serialno=$serial;'current-slot'='a';unlocked='yes';'is-userspace'='no';'partition-size:recovery_a'='0x6400000'}
foreach ($key in $expected.Keys) {
    $lines = (& $fb -s $serial getvar $key 2>&1 | ForEach-Object { "$_" }) -join "`n"
    $pattern = '(?m)^' + [regex]::Escape($key) + ':\s*' + [regex]::Escape($expected[$key]) + '\s*$'
    if ($LASTEXITCODE -or $lines -notmatch $pattern) { throw "Device identity check failed for $key" }
}
if ((Get-Item -LiteralPath $backup).Length -ne 104857600 -or
    (Get-FileHash -LiteralPath $backup).Hash -ne '2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7') {
    throw 'Same-device rollback image does not match'
}
$samePayload = if ($GuardOnly) { 'Image', 'board.dtb', 'cmdline' } else { 'board.dtb', 'initramfs.cpio.gz', 'cmdline' }
foreach ($name in $samePayload) {
    if ((Get-FileHash -LiteralPath "$BuildPath/readback/$name").Hash -ne
        (Get-FileHash -LiteralPath "$BaselineReadback/$name").Hash) { throw "Changed $name" }
}
New-Item -ItemType Directory -Path $destination | Out-Null
Copy-Item -LiteralPath "$BuildPath/tb371fc-android16-firststage.img" -Destination $destination
$image = "$destination/tb371fc-android16-firststage.img"
if ((Get-Item -LiteralPath $image).Length -ge 104857600 -or (Get-FileHash -LiteralPath $image).Hash -ne $ExpectedHash) {
    throw 'Candidate failed capacity or hash check'
}
$expected | ConvertTo-Json | Set-Content "$destination/preflight.json"
& 'D:/capture/run-test-082.ps1' -Tag $Tag -Seconds $CaptureSeconds -PostLossSeconds 90 -MonitorSeconds ($CaptureSeconds + 10)
if (!(Test-Path "D:/capture/$Tag-aux/run-manifest.json")) { throw 'Could not start capture' }
Assert-FastbootDevice
$ErrorActionPreference = 'Continue'
& $fb -s $serial flash recovery_a $image 2>&1 | ForEach-Object { "$_" } | Tee-Object "$destination/flash.log"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& $fb -s $serial reboot recovery 2>&1 | ForEach-Object { "$_" } | Tee-Object "$destination/reboot.log"
exit $LASTEXITCODE
