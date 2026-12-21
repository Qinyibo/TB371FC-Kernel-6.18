# TB371FC Read-Only Live Probe (Playing Audio + Spatializer UUID + HDR Props)
# Usage: powershell -ExecutionPolicy Bypass -File .\probe-audio-and-hdr-live.ps1
# Strictly read-only: no push, no remount, no setprop, no reboot.

param(
    [string]$TargetArgs = ""
)

$ErrorActionPreference = "Continue"
$OutDir = "E:\TB371FC-Repair-1219\native-stage1\live-probe"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Invoke-Adb {
    param([string[]]$Cmd)
    if ($TargetArgs) {
        $parts = $TargetArgs -split '\s+'
        & adb @parts @Cmd
    } else {
        & adb @Cmd
    }
}

Write-Host "== 1. Checking ADB device =="
adb devices -l | Tee-Object -FilePath "$OutDir\adb-devices.txt"

Write-Host "== 2. Live PCM hw_params (make sure audio is PLAYING right now!) =="
Invoke-Adb @("shell", "cat /proc/asound/card0/pcm0p/sub0/hw_params") | Tee-Object -FilePath "$OutDir\pcm0p-hw_params-playing.txt"
Invoke-Adb @("shell", "cat /proc/asound/card0/pcm0p/sub0/status") | Tee-Object -FilePath "$OutDir\pcm0p-status-playing.txt"

Write-Host "== 3. TFA9894 mixer state (tinymix) =="
Invoke-Adb @("shell", "which tinymix >/dev/null 2>&1 && tinymix || echo TINYM_NOT_FOUND") | Out-File -Encoding utf8 "$OutDir\tinymix.txt"

Write-Host "== 4. Locate libspatializersw.so & libdynamicsprocessingaidl.so =="
Invoke-Adb @("shell", "find /vendor /apex -name 'libspatializersw.so' 2>/dev/null") | Tee-Object -FilePath "$OutDir\spatializer-paths.txt"
Invoke-Adb @("shell", "find /vendor /apex -name 'libdynamicsprocessingaidl.so' 2>/dev/null") | Tee-Object -FilePath "$OutDir\dp-paths.txt"

Write-Host "== 5. Active audio effects & policy snippet =="
Invoke-Adb @("shell", "dumpsys media.audio_flinger | grep -iE 'Effect|Spatializer|Dynamics|Device|Sample rate|Format|Channel' | head -n 120") | Out-File -Encoding utf8 "$OutDir\audio-flinger-summary.txt"

Write-Host "== 6. HDR / ColorMgmt snapshot =="
Invoke-Adb @("shell", "dumpsys SurfaceFlinger | grep -iE 'HWC Support|ColorMode|hdrOutputType|wideColor'") | Tee-Object -FilePath "$OutDir\sf-hdr-summary.txt"
Invoke-Adb @("shell", "dumpsys display | grep -iE 'mSupportedColorModes|mHdrBrightnessData|mBrightnessNits|supportedHdrTypes' | head -n 40") | Out-File -Encoding utf8 "$OutDir\display-hdr-summary.txt"

Write-Host "== DONE. Output saved to $OutDir =="
