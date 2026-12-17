# Host-side continuous drain for TB371FC route-2 traces.
# Does not flash, reboot, or change kernel. Intended to be started by the
# main executor BEFORE ctl.start zygote, and left running until USB drop.
param(
  [Parameter(Mandatory = $true)][string]$Tag,
  [int]$AdbPort = 5038,
  [string]$CaptureRoot = "D:\capture",
  [string]$Adb = "E:\android-sdk\platform-tools\adb.exe"
)

$ErrorActionPreference = "Stop"
$outDir = Join-Path $CaptureRoot $Tag
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$pipePath = Join-Path $outDir "route2-trace.pipe"
$logPath = Join-Path $outDir "route2-drain.log"
$adbArgsBase = @("-P", "$AdbPort")

function Log($msg) {
  $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss.fff"
  $line = "[$ts Asia/Shanghai] $msg"
  Add-Content -Path $logPath -Value $line -Encoding UTF8
  Write-Output $line
}

Log "drain start tag=$Tag adb=$Adb port=$AdbPort pipe=$pipePath"

# Stream trace_pipe until adb dies (expected at hang). Use exec-out to avoid TTY.
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $Adb
$psi.Arguments = "-P $AdbPort exec-out cat /sys/kernel/tracing/trace_pipe"
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true
# Some images mount tracing at debug/tracing; the enable script prints the path.
# Try primary first; if it fails immediately, retry alternate.
$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi
try {
  [void]$proc.Start()
} catch {
  Log "failed to start adb: $_"
  exit 1
}

$out = [System.IO.File]::Open($pipePath, 'Create', 'Write', 'Read')
$buf = New-Object byte[] 65536
$total = [int64]0
try {
  while (-not $proc.HasExited) {
    $n = $proc.StandardOutput.BaseStream.Read($buf, 0, $buf.Length)
    if ($n -le 0) { break }
    $out.Write($buf, 0, $n)
    $out.Flush()
    $total += $n
  }
} finally {
  $out.Close()
  if (-not $proc.HasExited) { try { $proc.Kill() } catch {} }
  $proc.WaitForExit()
  $err = $proc.StandardError.ReadToEnd()
  Log "drain stop exit=$($proc.ExitCode) bytes=$total err=$err"
}

# Optional 2B snapshot poller can be added later:
#   adb -P $AdbPort exec-out cat /sys/kernel/debug/tb371fc_route2/snap
# at 50-100ms. Do not add synchronous console prints.
