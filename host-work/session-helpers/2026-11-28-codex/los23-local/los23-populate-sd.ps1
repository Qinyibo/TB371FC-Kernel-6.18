param(
    [Parameter(Mandatory)][string]$Payload,
    [Parameter(Mandatory)][string]$Capture,
    [Parameter(Mandatory)][UInt64]$ExpectedSectors,
    [switch]$Resume
)

$ErrorActionPreference = 'Stop'
$usb = 'USB\VID_1D6B&PID_0107\TB371FC-SD-PREP'
$capacity = $ExpectedSectors * 512

function Test-ExportedCard([string]$Instance) {
    for ($depth = 0; $depth -lt 8 -and $Instance; $depth++) {
        if ($Instance -eq $usb) { return $true }
        $parent = Get-PnpDeviceProperty -InstanceId $Instance -KeyName 'DEVPKEY_Device_Parent' -ErrorAction SilentlyContinue
        $Instance = $parent.Data
    }
    return $false
}

function Get-ExportedCard {
    $matches = @(Get-CimInstance -ClassName Win32_DiskDrive | Where-Object {
        $_.PNPDeviceID -match '^USBSTOR\\' -and (Test-ExportedCard $_.PNPDeviceID)
    })
    if ($matches.Count -eq 0) { return }
    if ($matches.Count -ne 1) { throw 'Multiple disks descend from the TB371FC SD gadget' }
    $disk = Get-Disk -Number $matches[0].Index
    if ($disk.BusType -ne 'USB' -or $disk.IsBoot -or $disk.IsSystem -or $disk.Size -ne $capacity) {
        throw 'Windows disk safety checks did not match the measured SDCC2 card'
    }
    return $disk
}

$manifest = @{}
foreach ($line in Get-Content -LiteralPath (Join-Path $Payload 'SHA256SUMS')) {
    if ($line -notmatch '^([0-9a-f]{64})  (system\.raw|vendor\.raw|data\.gz)$') {
        throw 'Malformed SD payload hash list'
    }
    if ($manifest.ContainsKey($Matches[2])) { throw 'Duplicate SD payload entry' }
    $manifest[$Matches[2]] = $Matches[1]
}
if ($manifest.Count -ne 3) { throw 'Expected exactly three SD payload images' }
$bytes = 0
foreach ($name in $manifest.Keys) {
    $path = Join-Path $Payload $name
    if ((Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant() -ne $manifest[$name]) {
        throw "Host payload does not match its pinned digest: $name"
    }
    $bytes += (Get-Item -LiteralPath $path).Length
}

$deadline = (Get-Date).AddMinutes(4)
do {
    $started = Select-String -LiteralPath (Join-Path $Capture 'stage2-cdc.log') -SimpleMatch "TB371FC_NATIVE_SD_EXPORT_READY sectors=$ExpectedSectors" -Quiet -ErrorAction SilentlyContinue
    $disk = if ($started) { Get-ExportedCard }
    if ($disk) { break }
    Start-Sleep -Seconds 1
} while ((Get-Date) -lt $deadline)
if (!$disk) { throw 'The named SD gadget did not offer the measured card' }
$target = $disk.Number
$partitionBytes = [long]([Math]::Floor([Math]::Min(8GB, $disk.Size - 4MB) / 1MB)) * 1MB
if ($partitionBytes -lt $bytes + 128MB) { throw 'SD card is too small for the pinned payloads' }
Write-Output "Using TB371FC SD card disk $target, $capacity bytes"

if ($Resume) {
    if ($disk.NumberOfPartitions -ne 1) { throw 'Resume requires the previously prepared SD partition' }
    $partition = Get-Partition -DiskNumber $target -PartitionNumber 1
    $volume = Get-Volume -Partition $partition
    if ($volume.FileSystemLabel -ne 'TB371FC_SD') { throw 'Resume volume label did not match' }
    if (!$partition.DriveLetter) {
        Add-PartitionAccessPath -DiskNumber $target -PartitionNumber 1 -AssignDriveLetter
        $partition = Get-Partition -DiskNumber $target -PartitionNumber 1
        $volume = Get-Volume -Partition $partition
    }
} else {
    if ($disk.NumberOfPartitions -gt 0) {
        $disk | Clear-Disk -RemoveData -RemoveOEM -Confirm:$false
    }
    $disk = Get-ExportedCard
    if (!$disk -or $disk.Number -ne $target -or $disk.NumberOfPartitions -ne 0) {
        throw 'The exported card is not in the expected state after clearing'
    }
    if ($disk.PartitionStyle -eq 'RAW') {
        $disk | Initialize-Disk -PartitionStyle MBR -Confirm:$false
    }
    $disk = Get-ExportedCard
    if (!$disk -or $disk.Number -ne $target) { throw 'SD disk changed before partitioning' }
    $partition = New-Partition -DiskNumber $target -Size $partitionBytes -AssignDriveLetter
    $volume = Format-Volume -Partition $partition -FileSystem FAT32 -NewFileSystemLabel TB371FC_SD -Confirm:$false
}
if ($partition.DiskNumber -ne $target -or !$partition.DriveLetter) { throw 'No confirmed partition drive letter' }
$letter = $partition.DriveLetter
if ($volume.FileSystem -ne 'FAT32' -or $volume.DriveLetter -ne $letter) { throw 'Unexpected formatted SD volume' }

function Confirm-CardMount {
    $liveDisk = Get-ExportedCard
    $livePartition = Get-Partition -DriveLetter $letter
    if (!$liveDisk -or $liveDisk.Number -ne $target -or
        $livePartition.DiskNumber -ne $target -or $livePartition.PartitionNumber -ne 1) {
        throw 'The SD volume is no longer attached at the confirmed drive letter'
    }
}

$drive = "${letter}:\"
$destination = Join-Path $drive 'TB371FC-LOS23'
Confirm-CardMount
New-Item -ItemType Directory -Path $destination -Force | Out-Null
foreach ($name in @('data.gz','vendor.raw','system.raw')) {
    Confirm-CardMount
    $targetFile = Join-Path $destination $name
    if ($Resume -and (Test-Path -LiteralPath $targetFile)) {
        $expectedSize = (Get-Item -LiteralPath (Join-Path $Payload $name)).Length
        if ((Get-Item -LiteralPath $targetFile).Length -eq $expectedSize -and
            (Get-FileHash -LiteralPath $targetFile).Hash.ToLowerInvariant() -eq $manifest[$name]) {
            Write-Output "$($manifest[$name])  $name (already verified)"
            continue
        }
    }
    Write-Output "Copying $name"
    & robocopy.exe $Payload $destination $name /Z /IS /IT /R:2 /W:1 /NFL /NDL /NJH /NJS /NP
    if ($LASTEXITCODE -ge 8) { throw "Failed to copy $name" }
    Confirm-CardMount
    $hash = (Get-FileHash -LiteralPath $targetFile).Hash.ToLowerInvariant()
    if ($hash -ne $manifest[$name]) { throw "SD readback checksum mismatch: $name" }
    Write-Output "$hash  $name"
}
Confirm-CardMount
Copy-Item -LiteralPath (Join-Path $Payload 'SHA256SUMS') -Destination $destination -Force
Write-VolumeCache -DriveLetter $letter
& mountvol.exe $drive /P
if ($LASTEXITCODE -ne 0) { throw 'Could not dismount the formatted SD volume' }
Set-Content -LiteralPath (Join-Path $Capture 'sd-card-populated') -Value 'FAT32 readback passed and volume dismounted'
