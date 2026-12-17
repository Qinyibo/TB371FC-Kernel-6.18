param(
    [Parameter(Mandatory)][string]$PlatformTools,
    [Parameter(Mandatory)][string]$Serial
)

$ErrorActionPreference = 'Stop'
$fastboot = Join-Path $PlatformTools 'fastboot.exe'
$deadline = (Get-Date).AddSeconds(105)
$hostAddr = '<LAN-IP>'
$hostMac = '02-37-1F-C0-00-01'

while ((Get-Date) -lt $deadline) {
    $adapters = @(Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object {
        $_.MacAddress -eq $hostMac -and $_.InterfaceDescription -match 'NCM' -and $_.Status -eq 'Up'
    })
    if ($adapters.Count -gt 1) {
        throw 'Ambiguous TB371FC USB NCM adapters'
    }
    if ($adapters.Count -eq 1) {
        $index = $adapters[0].InterfaceIndex
        $existing = @(Get-NetIPAddress -AddressFamily IPv4 -IPAddress $hostAddr -ErrorAction SilentlyContinue)
        if ($existing | Where-Object InterfaceIndex -ne $index) {
            throw 'The test address belongs to another Windows interface'
        }
        if ($existing.Count -eq 0) {
            New-NetIPAddress -InterfaceIndex $index -IPAddress $hostAddr -PrefixLength 30 -AddressFamily IPv4 -PolicyStore ActiveStore | Out-Null
        }
        for ($attempt = 0; $attempt -lt 12; $attempt++) {
            $address = Get-NetIPAddress -IPAddress $hostAddr -InterfaceIndex $index
            if ($address.AddressState -eq 'Preferred') {
                $address | Select-Object InterfaceIndex,IPAddress,PrefixLength,AddressState
                return
            }
            Start-Sleep -Milliseconds 300
        }
        throw 'The TB371FC test address did not become usable'
    }
    if (& $fastboot devices | Where-Object { ($_ -split '\s+')[0] -eq $Serial }) {
        Start-Sleep -Milliseconds 500
    } else {
        Start-Sleep -Milliseconds 250
    }
}
throw 'The tablet USB NCM interface did not enumerate'
