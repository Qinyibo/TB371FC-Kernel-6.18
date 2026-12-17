[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $TracePath,
    [Parameter(Mandatory)] [scriptblock] $Capture
)

$ErrorActionPreference = 'Stop'
$trace = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($TracePath)
if ([IO.Path]::GetExtension($trace) -ine '.etl' -or (Test-Path -LiteralPath $trace)) {
    throw 'TracePath must name a new .etl file.'
}

$session = 'TB371FC-USB-' + [guid]::NewGuid().ToString('N')
$providerList = [IO.Path]::GetTempFileName()
try {
    @(
        'Microsoft-Windows-USB-USBHUB3 0x8401 5'
        'Microsoft-Windows-USB-UCX 0x8401 5'
    ) | Set-Content -LiteralPath $providerList -Encoding ascii

    & logman.exe start $session -pf $providerList -o $trace -f bincirc -max 64 -ets
    if ($LASTEXITCODE -ne 0) { throw 'USB ETW start failed.' }

    try {
        & $Capture
    } finally {
        & logman.exe stop $session -ets
        if ($LASTEXITCODE -ne 0) { Write-Warning "USB ETW session did not stop: $session" }
    }

    Get-Item -LiteralPath $trace
} finally {
    Remove-Item -LiteralPath $providerList
}
