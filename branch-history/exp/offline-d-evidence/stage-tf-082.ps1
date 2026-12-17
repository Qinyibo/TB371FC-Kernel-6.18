param(
    [string]$Transport = 'C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-082-diag-vendor',
    [string]$Candidate = 'C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-082-diag',
    [string]$Dest = 'T:\TB371FC-LOS23',
    [string]$Log = 'C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-d-evidence\verify-082\tf-stage-win.txt'
)
$ErrorActionPreference = 'Stop'
$wantRaw = 'ea088ba93f1425347368fd55592dfffb9f27313e989c75fbde92ad10f37868ea'

function Log($m) { Add-Content -LiteralPath $Log -Value ("{0} {1}" -f (Get-Date -Format 'HH:mm:ss'), $m) }

Set-Content -LiteralPath $Log -Value '' -Encoding UTF8
Log "dest=$Dest transport=$Transport"

if (-not (Test-Path $Dest)) { Log "FAIL: $Dest missing"; exit 2 }

$target = Join-Path $Dest 'vendor-graphics-v2.raw'
$backup = Join-Path $Dest 'vendor-graphics-v2-081r2.raw'

# 1. keep the 081 R2 vendor as the rollback copy
if ((Test-Path $target) -and -not (Test-Path $backup)) {
    Log "saving current vendor -> vendor-graphics-v2-081r2.raw"
    Copy-Item -LiteralPath $target -Destination $backup
    Log ("rollback copy sha=" + (Get-FileHash $backup -Algorithm SHA256).Hash.ToLower())
} else {
    Log "backup skipped (source missing or backup exists)"
}

# 2. decompress vendor.gz onto the card
$gz = Join-Path $Transport 'vendor.gz'
$tmp = Join-Path $Dest 'vendor-graphics-v2.raw.new'
if (Test-Path $tmp) { Remove-Item $tmp -Force }
Log ("decompressing {0} ({1:N0} B)" -f $gz, (Get-Item $gz).Length)
$in = [System.IO.File]::OpenRead($gz)
$gzStream = New-Object System.IO.Compression.GZipStream($in, [System.IO.Compression.CompressionMode]::Decompress)
$out = [System.IO.File]::Create($tmp)
$buf = New-Object byte[] (4MB)
$total = 0L
while (($n = $gzStream.Read($buf, 0, $buf.Length)) -gt 0) {
    $out.Write($buf, 0, $n)
    $total += $n
}
$out.Close(); $gzStream.Close(); $in.Close()
Log ("decompressed bytes={0:N0}" -f $total)

$sha = (Get-FileHash $tmp -Algorithm SHA256).Hash.ToLower()
Log "new raw sha=$sha"
Log "want       =$wantRaw"
if ($sha -eq $wantRaw) {
    if (Test-Path $target) { Remove-Item $target -Force }
    Move-Item -LiteralPath $tmp -Destination $target
    Log "REPLACED vendor-graphics-v2.raw"
} else {
    Remove-Item $tmp -Force
    Log "REFUSED: hash mismatch, old file kept"
}

# 3. image-list
Copy-Item -LiteralPath (Join-Path $Candidate 'image-list') -Destination (Join-Path $Dest 'image-list') -Force
Log "image-list copied"

# 4. report what is actually on the card
foreach ($f in 'vendor-graphics-v2.raw', 'system.raw', 'data.gz') {
    $p = Join-Path $Dest $f
    if (Test-Path $p) {
        $h = (Get-FileHash $p -Algorithm SHA256).Hash.ToLower()
        Log ("CARD {0,-28} {1,14:N0} {2}" -f $f, (Get-Item $p).Length, $h)
    } else {
        Log "CARD $f MISSING"
    }
}
Log "--- expected from image-list ---"
Get-Content (Join-Path $Candidate 'image-list') | ForEach-Object { Log $_ }
$d = Get-PSDrive T
Log ("T: free={0:N2} GB" -f ($d.Free / 1GB))
Log DONE

