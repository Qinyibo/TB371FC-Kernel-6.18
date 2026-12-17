param([string]$Adb='E:\android-sdk\platform-tools\adb.exe',
[string]$Serial='TB371FC-LINUX618-DIAG',
[string]$Codec='D:\capture\TB371FC-QS-group-tfa.ko',
[string]$Card='D:\capture\TB371FC-QS-media-card.ko',[switch]$Apply)
$ErrorActionPreference='Stop'
function Ad([string]$cmd){
 $o=(& $Adb -s $Serial shell $cmd 2>&1 | Out-String).Trim()
 if($LASTEXITCODE){throw $o}
 $o
}
$boot='07adf92ecdb9034fd642c6ce5afa64cac2a171a29f91df5cb382c5d8ca6bc55a'
$hal='face6e04cbe4ae8d63b1d33562071e7e96ef2d2982cec12449da4fbe18d6532f'
$codecHash='5be8690704b972cd6e3950458a2d662b5ce7d709572288e8154fc0fa15aaf8aa'
$cardHash='e0047de72e9771cf1dbd9247eb64baae4f3bb798c2d83cd6d12b6a3f8b2c41a7'
if((Ad 'getprop sys.boot_completed') -ne '1' -or (Ad 'getprop ro.boot.slot_suffix') -ne '_a' -or (Ad 'sha256sum /dev/block/by-name/boot_a') -notmatch $boot -or (Ad 'sha256sum /vendor/lib/hw/audio.primary.kona.so') -notmatch $hal){throw 'Expected QS Android boot is not running'}
if((Get-FileHash -LiteralPath $Codec).Hash -ne $codecHash -or (Get-FileHash -LiteralPath $Card).Hash -ne $cardHash){throw 'Host module integrity error'}
$ready=@'
set -eu
test "$(cat /sys/module/snd_soc_tfa98xx/parameters/qs_group)" = Y
test "$(cat /sys/module/tb371fc_firstcard_listen/parameters/android_media)" = Y
for i in 34 35 36 37; do test -L "/sys/bus/i2c/devices/15-00$i/driver"; done
tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' | grep -q ': On$'
'@
try {Ad $ready; 'QS_AUDIO_ROUTE_ALREADY_READY'; return}
catch {if(!$Apply){throw 'QS route not ready; default mode is read-only'}}
$pre=@'
set -eu
test "$(cat /sys/module/tb371fc_tdm_diag/parameters/allow_pcm)" = N
test "$(sha256sum /vendor/firmware/tfa98xx_QS.cnt | cut -d' ' -f1)" = a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81
test ! -e /dev/snd/pcmC0D0p
test ! -d /sys/module/snd_soc_tfa98xx
test ! -d /sys/module/tb371fc_firstcard_listen
for i in 34 35 36 37; do test ! -L "/sys/bus/i2c/devices/15-00$i/driver"; done
'@
Ad $pre
$d='/data/local/tmp/tb371fc-qs-android-media'
Ad "mkdir -p $d"
foreach($x in @(@($Codec,'tfa.ko',$codecHash),@($Card,'card.ko',$cardHash))){
 $dst="$d/$($x[1])"
 & $Adb -s $Serial push $x[0] $dst
 if($LASTEXITCODE -or (Ad "sha256sum $dst") -notmatch $x[2]){throw 'Module transfer did not verify'}
}
$codecLoaded=$false;$cardLoaded=$false
try {
 Ad "insmod $d/tfa.ko fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1"; $codecLoaded=$true
 Ad "insmod $d/card.ko qs_group=1 permit_test_pcm=1 android_media=1"; $cardLoaded=$true
 Ad "tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' 1"
 Ad $ready
 'QS_AUDIO_ROUTE_RESTORED_NO_PLAYBACK'
} catch {
 try{if($cardLoaded){Ad 'rmmod tb371fc_firstcard_listen'}}
 finally{if($codecLoaded){Ad 'rmmod snd_soc_tfa98xx'}}
 throw
}
