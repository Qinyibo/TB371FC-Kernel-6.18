# Bind a fresh WPD directory to the same approved sample. The launcher supplies verified USB id, local path and WPD API definitions.
$ErrorActionPreference="Stop"
$token=$run
$local=[IO.Path]::GetFullPath((Join-Path $PWD.Path "stream01\$token.bin"))
$rootLocal=[IO.Path]::GetFullPath((Join-Path $PWD.Path "stream01"))
if([IO.Path]::GetDirectoryName($local) -ne $rootLocal -or $token -notmatch '^TB01-[0-9a-f]{14}$'){throw 'test file scope'}
$sha='8c87d7ea99f27740b433dc2a73ac123f0af2f5c45ac492e98b87128abf8461d7'
if((Get-FileHash -LiteralPath $local).Hash -ne $sha -or (Get-Item -LiteralPath $local).Length -ne 1073741824){throw 'input'}
$remote="/sdcard/Download/$token/$token.bin"
$check=(& $adb -t $usb shell "test ! -e /sdcard/Download/$token && echo absent")
if($LASTEXITCODE -or $check -ne 'absent'){throw 'first clean verified ADB test directory'}
function Test-RemoteSample {
 $digest=(& $adb -t $usb shell "test ! -L /sdcard/Download/$token && test ! -L $remote && sha256sum $remote")
 if($LASTEXITCODE -or !$digest -or $digest.Split(' ')[0] -ne $sha){throw 'Unexpected Android file'}
 'Android hash verified '+$sha
}
function Wait-OneCopy($op,[string]$label) {
 $sw=[diagnostics.stopwatch]::StartNew()
 $task=$taskOne.MakeGenericMethod($fileType).Invoke($null,@($op))
 while(!$task.Wait(4000)){
  if($sw.Elapsed.TotalSeconds -ge 195){$op.Cancel();throw "Copy timed out; preserve results"}
  $status=(& $adb -t $tls shell "su 0 sh -c 'grep -w dwc3 /proc/interrupts | cut -c 1-20; cat /sys/class/udc/*/current_speed /sys/kernel/debug/usb/a600000.usb/link_state'")
  Write-Host "$label elapsed_s=$([Math]::Round($sw.Elapsed.TotalSeconds,1)) $($status -join ' ')"
 }
 $sw.Stop()
 $script:secs=$sw.Elapsed.TotalSeconds
 return $task.Result
}
$destName="$token.bin"
$src=Wait-WpdResult ($fileType::GetFileFromPathAsync($local)) $fileType
$dest=Wait-WpdResult ($top.CreateFolderAsync($token,[Windows.Storage.CreationCollisionOption]::FailIfExists)) $folderType
$uploaded=Wait-OneCopy ($src.CopyAsync($dest,$destName,[Windows.Storage.NameCollisionOption]::FailIfExists)) 'WPD-OUT'
"Host to tablet bytes=1073741824 seconds=$secs MiB/s=$([Math]::Round(1024/$secs,2))"
Test-RemoteSample
$remoteDir=Wait-WpdResult ($top.GetFolderAsync($token)) $folderType
$remoteFile=Wait-WpdResult ($remoteDir.GetFileAsync($destName)) $fileType
$localDir=Wait-WpdResult ($folderType::GetFolderFromPathAsync($rootLocal)) $folderType
$target="WPD-received-$destName"
$received=Wait-OneCopy ($remoteFile.CopyAsync($localDir,$target,[Windows.Storage.NameCollisionOption]::FailIfExists)) 'WPD-IN'
"Tablet to host bytes=1073741824 seconds=$secs MiB/s=$([Math]::Round(1024/$secs,2))"
$copy=Join-Path $rootLocal $target
if((Get-Item -LiteralPath $copy).Length -ne 1073741824 -or (Get-FileHash -LiteralPath $copy).Hash -ne $sha){throw 'WPD receive mismatch'}
Test-RemoteSample
'PASS Windows WPD file transfer round trip 1 GiB'
Wait-WpdAction ($remoteFile.DeleteAsync([Windows.Storage.StorageDeleteOption]::PermanentDelete))
$cleaned=(& $adb -t $usb shell "test ! -e $remote && rmdir /sdcard/Download/$token && test ! -e /sdcard/Download/$token && echo absent")
if($LASTEXITCODE -or $cleaned -ne 'absent'){throw 'check sample cleanup'}
'PASS WPD test file and empty directory removed'
