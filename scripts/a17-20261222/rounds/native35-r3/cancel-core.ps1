if($where -ne 'Download' -or $run -ne "TB35-871df407a951"){throw "wrong sample"}
if((Get-FileHash -LiteralPath $local).Hash -ne "87c46fdc715962e0b04bb8675be17219fed19f7fdf313a727e53e2ad6a97215a"){throw 'unexpected test data'}
$orig=Wait-WpdResult ($fileType::GetFileFromPathAsync($local)) $fileType
$dest=Wait-WpdResult ($top.CreateFolderAsync($run,[Windows.Storage.CreationCollisionOption]::FailIfExists)) $folderType
$uploaded=Wait-WpdResult ($orig.CopyAsync($dest,$name,[Windows.Storage.NameCollisionOption]::FailIfExists)) $fileType
Assert-Sample
$hostdir=Wait-WpdResult ($folderType::GetFolderFromPathAsync($dir)) $folderType
$cancelMethod=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 2 -and $_.GetParameters()[0].ParameterType.Name -like 'IAsyncOperation?1' -and $_.GetParameters()[1].ParameterType.Name -eq 'CancellationToken'} | Select-Object -First 1
$method=$cancelMethod.MakeGenericMethod($fileType)
$source=[Threading.CancellationTokenSource]::new()
$cancelled='cancel-'+[guid]::NewGuid().ToString('N')+'.bin'
$op=$uploaded.CopyAsync($hostdir,$cancelled,[Windows.Storage.NameCollisionOption]::FailIfExists)
$task=$method.Invoke($null,@($op,$source.Token))
$source.Cancel()
try {if(!$task.Wait(12000)){throw 'timeout'}} catch {if(!$task.IsCanceled){throw}}
"Cancel requested result="+$task.Status
$source.Dispose()
Assert-Sample
$target='after-cancel-'+$name
$src=Wait-WpdResult ($dest.GetFileAsync($name)) $fileType
$done=Wait-WpdResult ($src.CopyAsync($hostdir,$target,[Windows.Storage.NameCollisionOption]::FailIfExists)) $fileType
if((Get-FileHash -LiteralPath (Join-Path $dir $target)).Hash -ne (Get-FileHash -LiteralPath $local).Hash){throw 'retry mismatch'}
"PASS after cancel readback"
