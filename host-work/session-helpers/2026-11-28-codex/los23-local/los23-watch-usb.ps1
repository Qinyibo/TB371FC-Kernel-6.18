param(
    [Parameter(Mandatory)][string]$Adb,
    [Parameter(Mandatory)][string]$Serial,
    [Parameter(Mandatory)][string]$Log,
    [string]$Stage2Log
)

$ErrorActionPreference = 'Stop'
$watch = [Diagnostics.Stopwatch]::StartNew()
$previous = $null
$tabletId = [regex]::Escape($Serial)
while ($true) {
    try {
        $usb = @(Get-PnpDevice -PresentOnly | Where-Object {
            $_.InstanceId -match '^USB\\VID_1D6B&PID_010[4567]' -or
            $_.InstanceId -match ('^USB\\VID_[^\\]+\\' + $tabletId + '$') -or
            $_.FriendlyName -match 'Android (Bootloader|ADB)|USB NCM'
        } | Sort-Object InstanceId | Select-Object Class,FriendlyName,InstanceId,Status)
        $adbRows = @(& $Adb devices -l 2>&1 | ForEach-Object { "$_".Trim() })
        if ($LASTEXITCODE -ne 0) { throw "ADB enumeration failed: $($adbRows -join ' ')" }
        $adbRows = @($adbRows | Where-Object { $_ -ne 'List of devices attached' -and $_ })
        $state = [ordered]@{ usb = $usb; adb = $adbRows }
    } catch {
        $state = [ordered]@{ error = $_.Exception.Message }
    }
    if ($Stage2Log) {
        $capture = Get-Item -LiteralPath $Stage2Log -ErrorAction SilentlyContinue
        if ($capture) { $state['stage2_bytes'] = $capture.Length }
    }
    $key = $state | ConvertTo-Json -Depth 5 -Compress
    if ($key -ne $previous) {
        $state['utc'] = [DateTimeOffset]::UtcNow.ToString('o')
        $state['elapsed_ms'] = $watch.ElapsedMilliseconds
        Add-Content -LiteralPath $Log -Encoding utf8 -Value ($state | ConvertTo-Json -Depth 5 -Compress)
        $previous = $key
    }
    Start-Sleep -Milliseconds 750
}
