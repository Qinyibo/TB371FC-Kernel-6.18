# ACK 6.18.65 (c22205f) board-patch compatibility probe.
# For every patch group in patches/, fetch the touched upstream files at the ACK
# commit and at Linux stable v6.18.64, then try to apply the patches in order.
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-e-ack'
$sha = 'c22205f6c5bc5c483d45ffd8d39340a505976a2a'
$ackBase = "https://raw.githubusercontent.com/aosp-mirror/kernel_common/$sha"
$stableBase = 'https://raw.githubusercontent.com/gregkh/linux/v6.18.64'
$work = Join-Path $root 'host-work\tmp\ack-patchcheck'
if (Test-Path $work) { Remove-Item -Recurse -Force $work }
New-Item -ItemType Directory -Force -Path $work | Out-Null

function Get-Remote([string]$url, [string]$dest) {
    $dir = Split-Path -Parent $dest
    if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
    curl.exe -sS -f -L --max-time 40 --retry 2 -o $dest $url 2>$null
    return ($LASTEXITCODE -eq 0 -and (Test-Path $dest))
}

$groups = Get-ChildItem (Join-Path $root 'patches') -Directory | Where-Object { $_.Name -ne 'r108' }
$summary = @()
foreach ($g in $groups) {
    $patches = Get-ChildItem $g.FullName -File -Filter *.patch | Sort-Object Name
    if (-not $patches) { continue }
    $files = @{}
    foreach ($p in $patches) {
        foreach ($line in [IO.File]::ReadAllLines($p.FullName)) {
            if ($line -match '^\+\+\+ b/(.+)$') { $files[$Matches[1]] = $true }
        }
    }
    $virtdir = Join-Path $work $g.Name
    $ackdir = Join-Path $virtdir 'ack'
    $stabledir = Join-Path $virtdir 'stable'
    New-Item -ItemType Directory -Force -Path $ackdir | Out-Null
    New-Item -ItemType Directory -Force -Path $stabledir | Out-Null
    $fileRows = @()
    foreach ($f in ($files.Keys | Sort-Object)) {
        $ackDest = Join-Path $ackdir $f
        $stableDest = Join-Path $stabledir $f
        $ackOk = Get-Remote "$ackBase/$f" $ackDest
        if ($ackOk -and (Get-Item $ackDest).Length -eq 0) { $ackOk = $false; Remove-Item $ackDest }
        $stableOk = Get-Remote "$stableBase/$f" $stableDest
        if ($stableOk -and (Get-Item $stableDest).Length -eq 0) { $stableOk = $false; Remove-Item $stableDest }
        $ackSha = if ($ackOk) { (Get-FileHash $ackDest -Algorithm SHA256).Hash } else { '' }
        $stableSha = if ($stableOk) { (Get-FileHash $stableDest -Algorithm SHA256).Hash } else { '' }
        $fileRows += [pscustomobject]@{
            group = $g.Name; file = $f
            ack = if ($ackOk) { 'present' } else { 'missing' }
            stable = if ($stableOk) { 'present' } else { 'missing' }
            same = if ($ackOk -and $stableOk) { $ackSha -eq $stableSha } else { $null }
            ack_sha = $ackSha; stable_sha = $stableSha
        }
    }
    $tree = Join-Path $virtdir 'tree'
    New-Item -ItemType Directory -Force -Path $tree | Out-Null
    Get-ChildItem $ackdir -Force | ForEach-Object { Copy-Item -Recurse -Force $_.FullName $tree }
    git -C $tree init -q
    foreach ($p in $patches) {
        $checkOut = & git -C $tree apply --check $p.FullName 2>&1
        $checkOk = $LASTEXITCODE -eq 0
        $applyOk = $false
        if ($checkOk) {
            & git -C $tree apply $p.FullName 2>&1 | Out-Null
            $applyOk = $LASTEXITCODE -eq 0
        }
        $summary += [pscustomobject]@{
            group = $g.Name; patch = $p.Name
            check = if ($checkOk) { 'ok' } else { 'FAIL' }
            apply = if ($applyOk) { 'ok' } else { 'not applied' }
            detail = if (-not $checkOk) { ($checkOut | Select-Object -First 4) -join ' | ' } else { '' }
        }
    }
    $fileRows | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $work "$($g.Name)-files.csv")
    $sameCount = ($fileRows | Where-Object { $_.same -eq $true }).Count
    $diffCount = ($fileRows | Where-Object { $_.same -eq $false }).Count
    $missCount = ($fileRows | Where-Object { $_.ack -eq 'missing' }).Count
    Write-Host "== $($g.Name): $($fileRows.Count) files ($sameCount same as 6.18.64, $diffCount differ, $missCount not in ACK), $($patches.Count) patches"
}
$summary | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $work 'patches.csv')
Write-Host ''
$summary | Format-Table -AutoSize | Out-String
