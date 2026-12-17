# Apply the board patch stack on the ACK 6.18.65 snapshot in the real build order.
$ErrorActionPreference = 'Continue'
$root = 'C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-e-ack'
$w = Join-Path $root 'host-work\tmp\ack-patchcheck'
$tree = Join-Path $w 'combined'
if (Test-Path $tree) { Remove-Item -Recurse -Force $tree }
New-Item -ItemType Directory -Force -Path $tree | Out-Null
Get-ChildItem (Join-Path $w '*\ack') -Directory | ForEach-Object {
    Get-ChildItem $_.FullName -Force | ForEach-Object { Copy-Item -Recurse -Force $_.FullName $tree }
}
git -C $tree init -q
# order from scripts/build-tb371fc-linux618-source.sh (display profile)
$order = @(
    'patches\platform\0001-*.patch','patches\platform\0002-*.patch','patches\platform\0003-*.patch',
    'patches\platform\0004-*.patch','patches\platform\0005-*.patch','patches\platform\0006-*.patch',
    'patches\display\0001-*.patch','patches\display\0002-*.patch','patches\display\0003-*.patch',
    'patches\display\0004-*.patch','patches\display\0005-*.patch','patches\display\0006-*.patch',
    'patches\display\0007-*.patch',
    'patches\touch\0001-*.patch',
    'patches\prototype\0001-*.patch','patches\prototype\0002-*.patch','patches\prototype\0003-*.patch',
    'patches\peripherals\0001-*.patch','patches\peripherals\0002-*.patch','patches\peripherals\0003-*.patch',
    'patches\peripherals\0004-*.patch','patches\peripherals\0005-*.patch',
    'patches\diagnostic\0001-*.patch','patches\diagnostic\0003-*.patch','patches\diagnostic\0004-*.patch'
)
$rows = @()
foreach ($pat in $order) {
    $file = Get-ChildItem (Join-Path $root (Split-Path $pat)) -Filter (Split-Path $pat -Leaf) | Select-Object -First 1
    if (-not $file) { Write-Host "SKIP $pat"; continue }
    $out = & git -C $tree apply --check $file.FullName 2>&1
    $ok = $LASTEXITCODE -eq 0
    if ($ok) { & git -C $tree apply $file.FullName 2>&1 | Out-Null }
    $rows += [pscustomobject]@{ patch = $file.Name; applies = if ($ok) { 'ok' } else { 'FAIL' }; detail = if ($ok) { '' } else { ($out | Select-Object -First 2) -join ' | ' } }
}
$rows | Format-Table -AutoSize -Wrap | Out-String
$rows | Export-Csv -NoTypeInformation -Encoding UTF8 (Join-Path $w 'combined-order.csv')
