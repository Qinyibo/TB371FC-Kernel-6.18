param(
    [Parameter(Mandatory)][string]$VendorImage,
    [ValidateSet('072', '074', '077')][string]$TestNumber = '072',
    [ValidatePattern('^[a-fA-F0-9]{64}$')][string]$MinigbmSha256
)

$ErrorActionPreference = 'Stop'
$composerHash = 'c2c8500f6eae0211ae504116325a6c34207351709f4bc983b39366625ac84735'
$minigbmHash = 'c8ce4f4a80fb8b9cb93f25f020c8db72c1187ea1ce6c75b610f3fb0f6f111a26'
$candidateHash = $composerHash
$candidateName = "vendor-$TestNumber.raw"
$baselineHash = '547db99dc771f7e27af1ce813817555f18c6bf7875ed8c4183d580ac948a44f0'
$cardHash = 'beb4a2230f37a3e7276c5b743d5095528942f29eb918991da1962925cc46a495'

$source = Get-Item -LiteralPath $VendorImage
if ($TestNumber -eq '074') {
    if (!$MinigbmSha256 -or $source.Length -lt 500MB -or $source.Length -gt 550MB) {
        throw 'Test-074 requires its build manifest SHA-256 and a valid image size'
    }
    $candidateHash = $MinigbmSha256
} elseif ($TestNumber -eq '077') {
    if ($source.Length -ne 537059328) { throw 'Candidate vendor image size does not match test-077' }
    $candidateHash = 'b87183fc868efcbc9f1a5080cc9f8e76cc684a51baa28635fd660149079f0aa0'
    $candidateName = 'vendor-graphics-v1.raw'
} elseif ($source.Length -ne 528048128) {
    throw 'Candidate vendor image size does not match test-072'
}
if ((Get-FileHash -LiteralPath $source.FullName).Hash -ne $candidateHash) {
    throw "Candidate vendor image does not match test-$TestNumber"
}
$volumes = @(Get-Volume | Where-Object {
    $_.FileSystemLabel -eq 'TB371FC_SD' -and $_.FileSystem -eq 'FAT32'
})
if ($volumes.Count -ne 1) { throw 'Expected one TB371FC_SD FAT32 volume' }
$disks = @(Get-Disk | Where-Object { $_.Size -eq 62534975488 -and !$_.IsBoot -and !$_.IsSystem })
if ($disks.Count -ne 1) {
    throw 'Disk does not match the audited microSD'
}
$disk = $disks[0]

$raw = [IO.File]::Open("\\.\PhysicalDrive$($disk.Number)", 'Open', 'Read', 'ReadWrite')
try {
    $head = [byte[]]::new(1MB)
    $raw.ReadExactly($head)
    if ([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($head)) -ne $cardHash) {
        throw 'MicroSD partition-table fingerprint did not match'
    }
} finally {
    $raw.Dispose()
}

$partitions = @(Get-Partition -DiskNumber $disk.Number | Where-Object Size -eq 8GB)
if ($partitions.Count -ne 1) { throw 'Expected one 8 GiB microSD partition' }
$partition = $partitions[0]
if (!$partition.DriveLetter -or $partition.DriveLetter -eq [char]0) {
    Add-PartitionAccessPath -DiskNumber $disk.Number -PartitionNumber $partition.PartitionNumber -AssignDriveLetter
    $partition = Get-Partition -DiskNumber $disk.Number -PartitionNumber $partition.PartitionNumber
}
$letter = $partition.DriveLetter
$volume = Get-Volume -DriveLetter $letter
if ($volume.UniqueId -ne $volumes[0].UniqueId -or $volume.FileSystemLabel -ne 'TB371FC_SD') {
    throw 'Mounted partition does not match the audited microSD volume'
}

$root = "${letter}:\"
$folder = Join-Path $root 'TB371FC-LOS23'
$original = Join-Path $folder 'vendor.raw'
$destination = Join-Path $folder $candidateName
if ((Get-FileHash -LiteralPath $original).Hash -ne $baselineHash) {
    throw 'Original vendor image did not match the verified TF card baseline'
}
if ($TestNumber -eq '074' -and (Get-FileHash -LiteralPath (Join-Path $folder 'vendor-072.raw')).Hash -ne $composerHash) {
    throw 'Test-072 vendor image did not match the verified TF card baseline'
}
if ($TestNumber -eq '077' -and (Get-FileHash -LiteralPath (Join-Path $folder 'vendor-074.raw')).Hash -ne $minigbmHash) {
    throw 'Test-074 vendor image did not match the verified TF card baseline'
}
if (!(Test-Path -LiteralPath $destination)) {
    if ($volume.SizeRemaining -lt $source.Length) { throw 'Test card lacks space for the new vendor image' }
    $partial = "$destination.partial"
    $input = [IO.File]::OpenRead($source.FullName)
    try {
        $output = [IO.FileStream]::new($partial, 'CreateNew', 'Write', 'None', 1MB, 'WriteThrough')
        try {
            $input.CopyTo($output, 1MB)
            $output.Flush($true)
        } finally {
            $output.Dispose()
        }
    } finally {
        $input.Dispose()
    }
    if ((Get-FileHash -LiteralPath $partial).Hash -ne $candidateHash) {
        throw 'Copied vendor did not pass SHA-256 readback'
    }
    Move-Item -LiteralPath $partial -Destination $destination
}
if ((Get-FileHash -LiteralPath $destination).Hash -ne $candidateHash) {
    throw "Existing test-$TestNumber vendor did not match its pinned SHA-256"
}

& mountvol.exe $root /p
if ($LASTEXITCODE -ne 0) { throw 'Volume dismount failed. Keep the card in the reader' }
"Verified test-$TestNumber vendor SHA-256 $candidateHash and dismounted TB371FC_SD"
