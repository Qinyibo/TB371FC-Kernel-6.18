[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $TracePath,
    [Parameter(Mandatory)] [string] $EventsPath
)

$ErrorActionPreference='Stop'
$reboots=@(
    Get-Content -LiteralPath $EventsPath | ConvertFrom-Json |
        Where-Object { $_.event -eq 'fastboot' -and $_.args.Count -ge 3 -and $_.args[2] -eq 'reboot' }
)
if ($reboots.Count -ne 1) { throw 'Expected one fastboot reboot acknowledgement.' }
$start = ([DateTimeOffset]$reboots[0].utc).UtcDateTime

$events = Get-WinEvent -Path $TracePath -Oldest | Where-Object {
    $_.ProviderName -eq 'Microsoft-Windows-USB-USBHUB3' -and $_.Id -eq 43
}
foreach ($event in $events) {
    [xml]$xml = $event.ToXml()
    $fields = @{}
    foreach ($field in $xml.Event.EventData.Data) {
        if ($field.Name -in @('fid_HubDevice','fid_PortNumber','fid_DeviceInterfacePath')) {
            $fields[$field.Name] = [string]$field.'#text'
        }
    }
    $path = $fields['fid_DeviceInterfacePath']
    if ($path -notmatch '(?i)VID_([a-f\d]{4})&PID_([a-f\d]{4})#(<DEVICE-SERIAL>|TB371FC-LINUX618-DIAG)#') { continue }
    $utc = $event.TimeCreated.ToUniversalTime()
    [pscustomobject]@{
        Utc = $utc.ToString('o')
        SecondsAfterRebootAck = [Math]::Round(($utc-$start).TotalSeconds,3)
        Hub = $fields['fid_HubDevice']
        Port = $fields['fid_PortNumber']
        VID = $Matches[1].ToLowerInvariant()
        PID = $Matches[2].ToLowerInvariant()
        DeviceId = $Matches[3]
    }
}
