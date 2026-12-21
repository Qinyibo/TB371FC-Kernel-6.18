param([ValidateSet("Download","Pictures")][string]$where,[int]$usb,[ValidateSet("start","check","remove")][string]$act,[string]$run)
$ErrorActionPreference='Stop'
if($run -notmatch '^TB35-[a-f0-9]{12}$'){throw 'Unknown sample'}
$adb="E:\android-sdk\platform-tools\adb.exe"
$serial=(& $adb -t $usb get-serialno).Trim()
if($LASTEXITCODE -or $serial.Length -lt 4){throw 'No wired unit'}
$pidPattern=if($where -eq 'Download'){'VID_18D1&PID_4EE2'}else{'VID_18D1&PID_4EE6'}
$wp=Get-PnpDevice -Class WPD -PresentOnly | Where-Object {$_.InstanceId -match $pidPattern -and $_.FriendlyName -match 'TB371FC'}
if(@($wp).Count -ne 1){throw 'No WPD interface'}
$parent=(Get-PnpDeviceProperty -InstanceId $wp.InstanceId -KeyName 'DEVPKEY_Device_Parent').Data
if(!($parent -like "*\$serial" -and $parent -match $pidPattern)){throw 'Unexpected unit'}
$ErrorActionPreference="Stop"; Add-Type -AssemblyName System.Runtime.WindowsRuntime; $null=[Windows.Storage.StorageFolder,Windows.Storage,ContentType=WindowsRuntime]; $null=[Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]; $null=[Windows.Devices.Enumeration.DeviceInformation,Windows.Devices.Enumeration,ContentType=WindowsRuntime]; $selector=[Windows.Devices.Portable.StorageDevice,Windows.Devices.Portable,ContentType=WindowsRuntime]::GetDeviceSelector(); $taskOne=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq "AsTask" -and $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -like 'IAsyncOperation?1'} | Select-Object -First 1; function Wait-WpdResult($op,[Type]$type){$t=$taskOne.MakeGenericMethod($type).Invoke($null,@($op));if(!$t.Wait(13000)){throw "timeout"};return $t.Result}; $devtype=[Windows.Devices.Enumeration.DeviceInformationCollection,Windows.Devices.Enumeration,ContentType=WindowsRuntime]; $rows=Wait-WpdResult ([Windows.Devices.Enumeration.DeviceInformation]::FindAllAsync($selector)) $devtype; $ids=@($rows|Where-Object {$_.Name -match 'TB371FC' -or $_.Id -match 'vid_18d1&pid_4ee[2561]'}); "WPD found="+$ids.Count; if($ids.Count -ne 1){throw "no unique device"}; $root=[Windows.Devices.Portable.StorageDevice]::FromId($ids[0].Id); $folders=Wait-WpdResult ($root.GetFoldersAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Storage.StorageFolder]]); "Storage count="+@($folders).Count; $internal=@($folders | Where-Object {$_.Name -eq "内部共享存储空间" -or $_.Name -eq "Internal shared storage"}); if($internal.Count -ne 1){throw "No single internal storage"}; $folderType=[Windows.Storage.StorageFolder]; $fileType=[Windows.Storage.StorageFile]; 
$top=Wait-WpdResult ($internal[0].GetFolderAsync($where)) $folderType
$name=if($where -eq 'Download'){"$run.bin"}else{"$run.jpg"}
$dir=Join-Path $PSScriptRoot $run
$local=Join-Path $dir $name
$path="/sdcard/$where/$run/$name"
function Assert-Sample {
 $s=(& $adb -t $usb shell "sha256sum $path").Split(' ')[0]
 if($LASTEXITCODE -or $s -ne (Get-FileHash -LiteralPath $local).Hash){throw 'Unknown remote file, no cleanup'}
 "Android SHA256=$s"
}
function Wait-WpdAction($op) {
 $method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq "AsTask" -and !$_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq "IAsyncAction"} | Select-Object -First 1
 $t=$method.Invoke($null,@($op))
 if(!$t.Wait(10000)){throw "Timeout"}
}
if($act -eq 'start'){
 if(Test-Path -LiteralPath $dir){throw "not a fresh run"}
 New-Item -Type Directory -Path $dir | Out-Null
 if($where -eq 'Download'){
  $bytes=New-Object byte[] (1048576+257)
  [Random]::new(37135).NextBytes($bytes)
  [IO.File]::WriteAllBytes($local,$bytes)
 } else {
  Add-Type -AssemblyName System.Drawing
  $canvas=[Drawing.Bitmap]::new(256,256)
  for($y=0;$y -lt 256;$y++){for($x=0;$x -lt 256;$x++){$canvas.SetPixel($x,$y,[Drawing.Color]::FromArgb($x,$y,($x -bxor $y)))}}
  $canvas.Save($local,[Drawing.Imaging.ImageFormat]::Jpeg)
  $canvas.Dispose()
 }
 $src=Wait-WpdResult ($fileType::GetFileFromPathAsync($local)) $fileType
 $dest=Wait-WpdResult ($top.CreateFolderAsync($run,[Windows.Storage.CreationCollisionOption]::FailIfExists)) $folderType
 $uploaded=Wait-WpdResult ($src.CopyAsync($dest,$name,[Windows.Storage.NameCollisionOption]::FailIfExists)) $fileType
 "Uploaded bytes="+(Get-Item -LiteralPath $local).Length
 Assert-Sample
} else {
 Assert-Sample
 $dest=Wait-WpdResult ($top.GetFolderAsync($run)) $folderType
 $src=Wait-WpdResult ($dest.GetFileAsync($name)) $fileType
 if($act -eq 'check'){
  $hostdir=Wait-WpdResult ($folderType::GetFolderFromPathAsync($dir)) $folderType
  $target='received-'+[guid]::NewGuid().ToString('N').Substring(0,6)+'-'+$name
  $received=Wait-WpdResult ($src.CopyAsync($hostdir,$target,[Windows.Storage.NameCollisionOption]::FailIfExists)) $fileType
  $copy=Join-Path $dir $target
  if((Get-FileHash -LiteralPath $copy).Hash -ne (Get-FileHash -LiteralPath $local).Hash){throw 'Download mismatch'}
  "PASS WPD roundtrip bytes="+(Get-Item -LiteralPath $copy).Length
 } else {
  Wait-WpdAction ($src.DeleteAsync([Windows.Storage.StorageDeleteOption]::PermanentDelete))
  $check=(& $adb -t $usb shell "test ! -e $path && rmdir /sdcard/$where/$run && echo EMPTY")
  if($check -ne 'EMPTY'){throw 'Not empty or folder unavailable'}
  'PASS removed only the verified sample and its empty folder'
 }
}
