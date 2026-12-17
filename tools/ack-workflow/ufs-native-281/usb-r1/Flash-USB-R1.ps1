#Requires -Version 5.1
[CmdletBinding()]
param(
    [string]$Serial,
    [string]$BaselineBootReadback,
    [string]$BaselineDtboReadback,
    [string]$RecoveryReadback,
    [switch]$PreflightOnly
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$bootHash = 'ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112'
$dtboHash = 'c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372'
$r1Hash = '36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f'
$bootSize = 100663296
$dtboSize = 25165824
$recoverySize = 104857600

function Read-ExactFile([string]$Path, [long]$Size, [string]$Digest = '') {
    $f = Get-Item -LiteralPath $Path -ErrorAction Stop
    if ($f.PSIsContainer -or $f.Length -ne $Size) { throw "Invalid image size: $Path (expected $Size)" }
    $hash = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($Digest -and $hash -cne $Digest) { throw "Unexpected SHA-256: $Path" }
    [pscustomobject]@{Path=$f.FullName; Hash=$hash; Length=$f.Length}
}
function Input-Path([string]$Value, [string]$Prompt) {
    if (-not $Value) { $Value = (Read-Host $Prompt).Trim().Trim('"') }
    if (-not $Value) { throw "No path supplied: $Prompt" }
    $Value
}
function Fastboot([string[]]$ArgsList) {
    $lines = @(& $script:fastbootExe @ArgsList 2>&1 | ForEach-Object { $_.ToString() })
    $code = $LASTEXITCODE
    $result = $lines -join [Environment]::NewLine
    if ($code -ne 0 -or $result -match '(?im)^\s*(FAILED|fastboot:\s*error:|< waiting for)') {
        throw "Fastboot failed ($code): $($ArgsList -join ' ') -- $result"
    }
    $result
}
function Read-FastbootVar([string]$Name) {
    $out = Fastboot @('-s',$script:Serial,'getvar',$Name)
    $pattern = '(?im)^\s*(?:\(bootloader\)\s*)?' + [regex]::Escape($Name) + ':\s*(\S.*?)\s*$'
    $match = [regex]::Match($out,$pattern)
    if (-not $match.Success) { throw "Fastboot did not provide $Name" }
    $match.Groups[1].Value.Trim()
}
function PartSize([string]$Name) {
    $v = Read-FastbootVar ('partition-size:'+$Name)
    if ($v -match '^0x[0-9A-Fa-f]+$') { return [Convert]::ToInt64($v.Substring(2),16) }
    if ($v -match '^\d+$') { return [long]$v }
    throw "Cannot parse size of $Name"
}
function Check-Device {
    $found = @( (Fastboot @('devices')) -split '\r?\n' | Where-Object { $_ -match '^\S+\s+fastboot(?:\s|$)' } )
    if ($found.Count -ne 1 -or ($found[0] -split '\s+')[0] -cne $script:Serial) { throw 'Connect only the intended tablet in real bootloader Fastboot.' }
    if ((Read-FastbootVar 'product') -cne 'spinel' -or (Read-FastbootVar 'current-slot') -cne 'a' -or (Read-FastbootVar 'is-userspace') -cne 'no' -or (Read-FastbootVar 'unlocked') -cne 'yes') { throw 'Unexpected product, slot, unlock status or mode.' }
    if ((Read-FastbootVar 'snapshot-update-status') -cne 'none') { throw 'OTA snapshot is active or unverified.' }
    if ((PartSize 'boot_a') -ne $script:bootSize -or (PartSize 'dtbo_a') -ne $script:dtboSize -or (PartSize 'recovery_a') -ne $script:recoverySize) { throw 'Unexpected partition layout.' }
    $raw = Read-FastbootVar 'battery-voltage'
    if ($raw -match '^(0x[0-9A-Fa-f]+)$') { $mv = [Convert]::ToInt64($raw.Substring(2),16) }
    elseif ($raw -match '^(\d{4})(?:\s*mV)?$') { $mv = [int]$Matches[1] }
    elseif ($raw -match '^([3-5]\.\d{1,4})(?:\s*V)?$') { $mv = [int]([double]::Parse($Matches[1],[Globalization.CultureInfo]::InvariantCulture)*1000) }
    else { throw 'Cannot confirm battery voltage; no write.' }
    if ($mv -lt 3700 -or $mv -gt 5000) { throw "Unsafe or invalid battery voltage: $mv mV." }
    Write-Host "Preflight: $($script:Serial) spinel A unlocked, battery $mv mV."
}

$cmd = Get-Command fastboot.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1
$script:fastbootExe = $cmd.Source
$null = Fastboot @('--version')
if (-not $Serial) { $Serial = (Read-Host 'Exact serial from fastboot devices').Trim() }
if ($Serial -notmatch '^[A-Za-z0-9][A-Za-z0-9._:-]{2,63}$') { throw 'Invalid exact serial' }
$script:Serial = $Serial
$candidate = Read-ExactFile (Join-Path $PSScriptRoot 'test-281-usb-udc-r1-boot-a.img') $bootSize $r1Hash
$null = Read-ExactFile (Join-Path $PSScriptRoot 'test-281-native-fast-persistent.img') $bootSize $bootHash
$null = Read-ExactFile (Join-Path $PSScriptRoot 'dtbo-274-entry2-for-281.img') $dtboSize $dtboHash
Check-Device
$b = Read-ExactFile (Input-Path $BaselineBootReadback 'Fresh same-device TWRP boot_a readback path') $bootSize $bootHash
$d = Read-ExactFile (Input-Path $BaselineDtboReadback 'Fresh same-device TWRP dtbo_a readback path') $dtboSize $dtboHash
$r = Read-ExactFile (Input-Path $RecoveryReadback 'Verified same-device TWRP recovery_a readback path') $recoverySize
foreach ($f in @($b,$d,$r)) {
    if ([IO.Path]::GetDirectoryName($f.Path) -ieq $PSScriptRoot) { throw 'Use actual readbacks outside the download directory, not packaged images.' }
}
Write-Host "Verified baseline backup SHA-256: $($b.Hash)"
Write-Host "Verified DTBO backup SHA-256:     $($d.Hash)"
Write-Host "Recovery backup SHA-256:          $($r.Hash)"
if ($PreflightOnly) { Write-Host 'Read-only preflight complete. No flash or reboot performed.'; return }
Write-Host 'Proceed only for a dedicated test unit that already booted 281 and whose same-device recovery path you exercised.'
Write-Host 'This writes only boot_a and then reboots. It cannot prove your backups came from this device.'
if ((Read-Host "Type CONFIRM-$Serial to flash only boot_a") -cne "CONFIRM-$Serial") { throw 'Not confirmed; nothing flashed.' }
Check-Device
$null = Read-ExactFile $candidate.Path $bootSize $r1Hash
Write-Host (Fastboot @('-s',$Serial,'flash','boot_a',$candidate.Path))
Write-Host (Fastboot @('-s',$Serial,'reboot'))
Write-Host 'Fastboot accepted boot_a and reboot. This is not a successful Android or USB test.'
