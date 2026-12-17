# SPDX-License-Identifier: GPL-2.0
<#
.SYNOPSIS
  Independent TB371FC USB enumeration monitor for Windows.

.DESCRIPTION
  Polls the PnP device tree and appends one JSON line per sample to its own
  file, so USB evidence does not depend on the Python collector or on pnputil
  output parsing.

  Backends, in order:
    1. Get-PnpDevice -PresentOnly            (PnpDevice module, reliable here)
    2. Get-CimInstance Win32_PnPEntity       (WMI/CIM fallback)

  A failed query never produces an empty device list: the sample is written
  with "sample_failed": true and the last known state is kept.  The error text
  is part of the line, so a permanently failing query is visible instead of
  being reported as "no device".

  Device classes follow the collector:
    android_usb  1D6B:0104..0107 without an R108 marker
    r108_stage1  1D6B:0104..0107 with R108/STAGE1 in the instance ID
    fastboot     18D1:D00D

  No device command is issued: this only reads the local PnP tree.

.PARAMETER OutFile
  JSONL file to append to.  Defaults to usb-monitor-<timestamp>.jsonl in the
  current directory.

.PARAMETER IntervalSeconds
  Delay between samples.  The query itself takes ~0.8 s, so values below 1 s
  are clamped to 1 s.

.PARAMETER DurationSeconds
  0 runs until Ctrl-C.  Otherwise the monitor stops after this many seconds.

.PARAMETER Quiet
  Suppress the per-transition console line (the JSONL file is always written).

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File .\los23-usb-monitor.ps1 `
      -OutFile "D:\capture\test-081\usb-monitor.jsonl" -IntervalSeconds 1

.NOTES
  Exit codes: 0 normal stop, 2 the output file could not be opened,
  3 the monitor ran but every query failed.
#>
[CmdletBinding()]
param(
    [string]$OutFile = ("usb-monitor-{0}.jsonl" -f (Get-Date -Format 'yyyyMMdd-HHmmss')),
    [double]$IntervalSeconds = 1.0,
    [int]$DurationSeconds = 0,
    [switch]$Quiet
)

$ErrorActionPreference = 'Continue'
$script:usbPattern = '^USB\\VID_(?<vid>[0-9A-F]{4})&PID_(?<pid>[0-9A-F]{4})\\(?<inst>.*)$'
$script:tabletVids = @('1D6B', '18D1')

function Get-Sample {
    <# Returns @{ Ok = $true/$false; Ids = @(); Backend = '...'; Error = '...'; Ms = n } #>
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $devices = Get-PnpDevice -PresentOnly -ErrorAction Stop
        $ids = @()
        foreach ($device in $devices) {
            if ($device.InstanceId -and $device.InstanceId -match '^USB\\') {
                $ids += $device.InstanceId
            }
        }
        $sw.Stop()
        return @{ Ok = $true; Ids = $ids; Backend = 'get-pnpdevice'; Error = ''; Ms = $sw.ElapsedMilliseconds }
    } catch {
        $firstError = $_.Exception.Message
    }
    try {
        $entities = Get-CimInstance -ClassName Win32_PnPEntity -ErrorAction Stop |
            Where-Object { $_.PNPDeviceID -and $_.PNPDeviceID -match '^USB\\' }
        $ids = @()
        foreach ($entity in $entities) { $ids += $entity.PNPDeviceID }
        $sw.Stop()
        return @{ Ok = $true; Ids = $ids; Backend = 'cim'; Error = $firstError; Ms = $sw.ElapsedMilliseconds }
    } catch {
        $sw.Stop()
        return @{ Ok = $false; Ids = @(); Backend = ''; Error = ("$firstError / " + $_.Exception.Message); Ms = $sw.ElapsedMilliseconds }
    }
}

function Get-Classes {
    param([string[]]$Ids)
    $classes = @{}
    foreach ($instance in $Ids) {
        if ($instance -notmatch $script:usbPattern) { continue }
        $vendorId = $Matches['vid'].ToUpperInvariant()
        $productId = $Matches['pid'].ToUpperInvariant()
        $instanceSuffix = $Matches['inst']
        $class = $null
        if ($vendorId -eq '18D1' -and $productId -eq 'D00D') {
            $class = 'fastboot'
        } elseif ($vendorId -eq '1D6B' -and $productId -match '^010[4567]$') {
            if ($instanceSuffix -match 'R108|STAGE1') { $class = 'r108_stage1' } else { $class = 'android_usb' }
        }
        if (-not $class) { continue }
        if (-not $classes.ContainsKey($class)) { $classes[$class] = @() }
        $classes[$class] += $instance
    }
    return $classes
}

function ConvertTo-JsonLine {
    param([hashtable]$Record)
    return ($Record | ConvertTo-Json -Compress -Depth 6)
}

$writer = $null
try {
    $writer = New-Object System.IO.StreamWriter($OutFile, $true, (New-Object System.Text.UTF8Encoding($false)))
    $writer.AutoFlush = $true
} catch {
    Write-Error "cannot open $OutFile : $($_.Exception.Message)"
    exit 2
}

$interval = [Math]::Max(0.5, $IntervalSeconds)
$started = Get-Date
$clock = [System.Diagnostics.Stopwatch]::StartNew()
$samples = 0
$failures = 0
$lastKey = $null
$lastOkUtc = $null
$lastTablet = @()
$stopping = $false
$criticalPath = ''

try {
    while (-not $stopping) {
        if ($DurationSeconds -gt 0 -and $clock.Elapsed.TotalSeconds -ge $DurationSeconds) { break }
        $sample = Get-Sample
        $now = Get-Date
        $samples++
        if ($sample.Ok) {
            $lastOkUtc = $now.ToString('o')
            $classes = Get-Classes -Ids $sample.Ids
            $tablet = @()
            foreach ($name in $classes.Keys) { $tablet += $classes[$name] }
            $lastTablet = $tablet
            $key = ($tablet | Sort-Object) -join '|'
            $record = @{
                utc = $now.ToString('o')
                mono_s = [Math]::Round($clock.Elapsed.TotalSeconds, 3)
                event = 'usb_sample'
                backend = $sample.Backend
                ok = $true
                ms = $sample.Ms
                matching_interfaces = $tablet
                classes = $classes
                usb_count = $sample.Ids.Count
            }
            $writer.WriteLine((ConvertTo-JsonLine $record))
            if ($null -eq $lastKey -or $key -ne $lastKey) {
                $changed = @{
                    utc = $now.ToString('o')
                    mono_s = [Math]::Round($clock.Elapsed.TotalSeconds, 3)
                    event = 'usb_changed'
                    backend = $sample.Backend
                    present = ($tablet.Count -gt 0)
                    matching_interfaces = $tablet
                    classes = $classes
                    previous = $lastKey
                }
                $writer.WriteLine((ConvertTo-JsonLine $changed))
                if (-not $Quiet) {
                    Write-Host ("{0} usb_changed present={1} classes={2}" -f
                        $now.ToString('HH:mm:ss'), ($tablet.Count -gt 0),
                        (($classes.Keys | Sort-Object) -join ','))
                }
                $lastKey = $key
            }
        } else {
            $failures++
            $record = @{
                utc = $now.ToString('o')
                mono_s = [Math]::Round($clock.Elapsed.TotalSeconds, 3)
                event = 'usb_sample_failed'
                ok = $false
                ms = $sample.Ms
                error = $sample.Error
                stale = $true
                last_ok_utc = $lastOkUtc
                last_matching_interfaces = $lastTablet
                note = 'query failed; previous USB state kept, nothing written as empty'
            }
            $writer.WriteLine((ConvertTo-JsonLine $record))
            if (-not $Quiet) {
                Write-Host ("{0} usb_sample_failed: {1}" -f $now.ToString('HH:mm:ss'), $sample.Error)
            }
        }
        Start-Sleep -Milliseconds ([int]($interval * 1000))
    }
    $criticalPath = 'stopped'
} catch {
    $criticalPath = $_.Exception.Message
} finally {
    $clock.Stop()
    $summary = @{
        utc = (Get-Date).ToString('o')
        event = 'usb_monitor_finished'
        samples = $samples
        failures = $failures
        elapsed_s = [Math]::Round($clock.Elapsed.TotalSeconds, 1)
        started_utc = $started.ToString('o')
        last_ok_utc = $lastOkUtc
        last_matching_interfaces = $lastTablet
        out_file = $(try { (Resolve-Path -LiteralPath $OutFile).Path } catch { $OutFile })
        reason = $(if ($criticalPath) { $criticalPath } else { 'stopped' })
    }
    if ($writer) {
        $writer.WriteLine((ConvertTo-JsonLine $summary))
        $writer.Flush()
        $writer.Close()
    }
    if (-not $Quiet) {
        Write-Host ("monitor finished: {0} samples, {1} failed, {2} s" -f $samples, $failures, [Math]::Round($clock.Elapsed.TotalSeconds, 1))
    }
}

if ($samples -gt 0 -and $failures -eq $samples) { exit 3 }
exit 0
