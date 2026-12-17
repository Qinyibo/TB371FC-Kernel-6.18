#!/system/bin/sh
set -u
PATH=/system/bin:/vendor/bin
export PATH
D=/vendor/etc/tb371fc-boot-media
LOG=/dev/tb371fc-boot-media.log
: > "$LOG" || exit 1
exec >> "$LOG" 2>&1
log(){ echo "TB371FC_BOOT_MEDIA $*"; echo "<6>TB371FC_BOOT_MEDIA $*" > /dev/kmsg 2>/dev/null || :; }
need(){ [ "$(sha256sum "$1" | cut -d ' ' -f1)" = "$2" ]; }
mod(){ timeout 9 insmod "$D/$1.ko"; }
waitfor(){ i=0; until "$@"; do i=$((i+1)); [ "$i" -lt 8 ] || return 1; sleep 1; done; }
audio(){
 set -e
 need /vendor/lib/hw/audio.primary.kona.so face6e04cbe4ae8d63b1d33562071e7e96ef2d2982cec12449da4fbe18d6532f
 need /vendor/firmware/tfa98xx_QS.cnt a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81
 [ "$(cat /sys/module/tb371fc_tdm_diag/parameters/allow_pcm)" = N ]
 if [ ! -d /sys/module/snd_soc_tfa98xx ]; then
   for i in 34 35 36 37; do [ ! -L "/sys/bus/i2c/devices/15-00$i/driver" ]; done
   timeout 9 insmod "$D/qs-tfa.ko" fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1
 fi
 [ "$(cat /sys/module/snd_soc_tfa98xx/parameters/qs_group)" = Y ]
 if [ ! -d /sys/module/tb371fc_firstcard_listen ]; then
   timeout 9 insmod "$D/qs-card.ko" qs_group=1 permit_test_pcm=1 android_media=1
 fi
 [ "$(cat /sys/module/tb371fc_firstcard_listen/parameters/android_media)" = Y ]
 for i in 34 35 36 37; do [ -L "/sys/bus/i2c/devices/15-00$i/driver" ]; done
 tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' 1
 tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1' | grep -q ': On$'
}
camera(){
 set -e
 B=/sys/firmware/devicetree/base/soc@0
 for n in clock-controller@ad00000 cci@ac4f000 camss@ac6a000; do
   [ "$(tr -d '\000' < "$B/$n/status")" = okay ]
 done
 [ "$(tr -d '\000' < "$B/cci@ac50000/status")" = disabled ]
 mod camcc
 waitfor test -L /sys/bus/platform/devices/ad00000.clock-controller/driver
 mod cci
 waitfor test -L /sys/bus/platform/devices/ac4f000.cci/driver
 for n in mc videodev v4l2-async v4l2-fwnode v4l2-cci s5k4h7; do mod "$n"; done
 waitfor test -L /sys/bus/i2c/devices/20-0010/driver
 case "$(readlink /sys/bus/i2c/devices/20-0010/driver)" in */drivers/s5k4h7) ;; *) return 1 ;; esac
 for n in videobuf2-common videobuf2-memops videobuf2-dma-sg videobuf2-v4l2 qcom-camss; do mod "$n"; done
 waitfor test -L /sys/bus/platform/devices/ac6a000.camss/driver
 waitfor test -c /dev/media0
 count=0
 for d in /sys/class/video4linux/*; do
   n=$(cat "$d/name")
   case "$n" in "s5k4h7 20-0010"|msm_csiphy0|msm_csid0|msm_vfe0_rdi0|msm_vfe0_video0)
     f=/dev/$(basename "$d")
     [ -c "$f" ]
     chown root:camera "$f"; chmod 0660 "$f"
     count=$((count+1))
   esac
 done
 [ "$count" -eq 5 ]
 chown root:camera /dev/media0; chmod 0660 /dev/media0
 HAL=/vendor/lib64/hw/camera.qcom.so
 EXE=/vendor/bin/hw/android.hardware.camera.provider@2.4-service_64
 nsenter -t 1 -m -- sha256sum "$HAL" | grep -q '^de179802f7b678b18121305b0bc5a838004740ae200d3b0c7fdbbf351729e400 '
 nsenter -t 1 -m -- sha256sum "$EXE" | grep -q '^79e94b93f33a16eacd32146e6b4abd06480edd9837a2fde915e68bd17be017f5 '
 R=/dev/tb371fc-boot-media
 mkdir -m 0700 "$R"
 cp "$D/camera.so" "$R/camera.so"; chmod 0644 "$R/camera.so"; chcon u:object_r:vendor_file:s0 "$R/camera.so"
 cp "$D/camera-provider" "$R/provider"; chmod 0755 "$R/provider"; chcon u:object_r:hal_camera_default_exec:s0 "$R/provider"
 good=0; stopped=0; mounted_hal=0; mounted_exe=0
 cleanup(){
   [ "$good" = 1 ] && return 0
   if [ "$stopped" = 1 ]; then setprop ctl.stop vendor.camera-provider-2-4 || :; fi
   if [ "$mounted_exe" = 1 ]; then nsenter -t 1 -m -- umount "$EXE" || :; fi
   if [ "$mounted_hal" = 1 ]; then nsenter -t 1 -m -- umount "$HAL" || :; fi
   if [ "$stopped" = 1 ]; then setprop ctl.start vendor.camera-provider-2-4 || :; fi
 }
 trap cleanup EXIT
 setprop ctl.stop vendor.camera-provider-2-4
 stopped=1
 sleep 1
 nsenter -t 1 -m -- mount --bind "$R/camera.so" "$HAL"; mounted_hal=1
 nsenter -t 1 -m -- mount --bind "$R/provider" "$EXE"; mounted_exe=1
 if [ -z "$(getprop ro.hardware.camera)" ]; then setprop ro.hardware.camera qcom; fi
 [ "$(getprop ro.hardware.camera)" = qcom ]
 setprop debug.tb371fc.camera.rgb_preview 1
 [ "$(getprop debug.tb371fc.camera.rgb_preview)" = 1 ]
 setprop ctl.start vendor.camera-provider-2-4
 camera_ready(){ timeout 3 dumpsys media.camera | grep -q '^Number of camera devices: 1'; }
 waitfor camera_ready
 good=1
}
release_boot_deadline(){
 [ "$(cat /sys/class/watchdog/watchdog0/state)" = active ] && pidof watchdogd >/dev/null || return 1
 timer=; relay=
 for f in /proc/[0-9]*/cmdline; do
   cmd=$(tr '\000' ' ' < "$f" 2>/dev/null) || continue
   case "$cmd" in
     '/bin/busybox sh /bin/tb371fc-media-timeout ')
       [ -z "$timer" ] || return 1
       timer=$(basename "$(dirname "$f")") ;;
     '/bin/tb371fc-android-guard relay ')
       [ -z "$relay" ] || return 1
       relay=$(basename "$(dirname "$f")") ;;
     */bin/tb371fc-android-guard*relay*) log DEADLINE_UNEXPECTED_RELAY; return 1 ;;
   esac
 done
 [ -n "$timer" ] || { log "DEADLINE_TARGET_MISSING timer=$timer relay=$relay"; return 1; }
 [ "$(tr '\000' ' ' < "/proc/$timer/cmdline")" = '/bin/busybox sh /bin/tb371fc-media-timeout ' ] || return 1
 if [ -n "$relay" ]; then
   [ "$(tr '\000' ' ' < "/proc/$relay/cmdline")" = '/bin/tb371fc-android-guard relay ' ] || return 1
   kill -TERM "$relay" || return 1
 fi
 kill -TERM "$timer" || return 1
 sleep 1
 for proc in "$timer" "$relay"; do
   [ -n "$proc" ] || continue
   if [ -r "/proc/$proc/stat" ]; then
     proc_stat=$(cat "/proc/$proc/stat")
     case "$proc_stat" in *') Z '*|*') X '*) ;; *) return 1 ;; esac
   fi
 done
 log DEADLINE_RELEASED_HARDWARE_WATCHDOG_ACTIVE
}

[ "$(id -u)" = 0 ] || exit 1
[ "$(getprop ro.boot.serialno)" = <DEVICE-SERIAL> ] || exit 1
[ "$(getprop ro.boot.slot_suffix)" = _a ] || exit 1
[ "$(getprop sys.boot_completed)" = 1 ] || exit 1
(cd "$D" && sha256sum -c SHA256SUMS) || { log INTEGRITY_FAILED; exit 1; }
(audio)
a=$?
log "AUDIO_RESULT=$a"
(camera)
c=$?
log "CAMERA_RESULT=$c"
if [ "$a" = 0 ] && [ "$c" = 0 ]; then
 release_boot_deadline || { log DEADLINE_NOT_RELEASED; exit 1; }
fi
exit "$c"
