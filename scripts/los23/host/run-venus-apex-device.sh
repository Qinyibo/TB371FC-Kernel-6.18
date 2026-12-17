#!/system/bin/sh
# Run from adb shell as root inside the staged test directory.
set -eu

mode=${1:-both}
case "$mode" in
    avc|hevc|both) ;;
    *) echo "Usage: $0 [avc|hevc|both]" >&2; exit 2 ;;
esac

work=$(pwd -P)
case "$work" in
    /data/local/tmp/tb371fc-venus-source-*) ;;
    *) echo "Unexpected Venus staging directory: $work" >&2; exit 2 ;;
esac

apex=/apex/com.android.hardware.media.c2.v4l2
apex_info=/apex/apex-info-list.xml
vintf=/vendor/etc/vintf/manifest
codec_xml=/vendor/etc/media_codecs_c2.xml
component_store=android.hardware.media.c2.IComponentStore/v4l2
service_binary=android.hardware.media.c2-service-v4l2

test "$(getprop ro.product.vendor.device)" = TB371FC
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(id -u)" -eq 0
test "$(getprop media.c2.hal.selection)" = aidl
if service check "$component_store" | grep -q ': found$'; then
    echo "A V4L2 store is already active" >&2
    exit 2
fi

apex_dir_created=0
apex_bound=0
vintf_bound=0
apex_info_bound=0
codec_xml_bound=0
media_restart_needed=0
service_pid=
cleanup() {
    status=$?
    trap - EXIT HUP INT TERM
    set +e
    if [ -n "$service_pid" ]; then
        kill "$service_pid" 2>/dev/null
        wait "$service_pid" 2>/dev/null
    fi
    if [ "$codec_xml_bound" = 1 ]; then umount "$codec_xml" || status=1; fi
    if [ "$vintf_bound" = 1 ]; then umount "$vintf" || status=1; fi
    if [ "$apex_info_bound" = 1 ]; then umount "$apex_info" || status=1; fi
    if [ "$apex_bound" = 1 ]; then umount "$apex" || status=1; fi
    if [ "$apex_dir_created" = 1 ]; then rmdir "$apex" || status=1; fi
    if [ "$media_restart_needed" = 1 ]; then setprop ctl.restart media || status=1; fi
    service check "$component_store"
    exit "$status"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

test -x "$work/payload/bin/hw/$service_binary"
test -f "$work/media_codecs_c2.test.xml"
mkdir -p "$work/service-libs"
for library in "$work"/payload/lib64/*.so; do
    # The GSI's libmedia and libstagefright_foundation share a private ABI.
    if [ "${library##*/}" = libstagefright_foundation.so ]; then continue; fi
    ln -sf "$library" "$work/service-libs/${library##*/}"
done
mkdir -p "$work/vintf"
cp -a "$vintf/." "$work/vintf/"
cp "$work/payload/etc/vintf/android.hardware.media.c2-service-v4l2.xml" \
    "$work/vintf/android.hardware.media.c2-test-v4l2.xml"
cp "$apex_info" "$work/apex-info-list.test.xml"
chmod 0644 "$work/apex-info-list.test.xml" "$work/media_codecs_c2.test.xml" \
    "$work/vintf/android.hardware.media.c2-test-v4l2.xml"
if [ ! -d "$apex" ]; then
    mkdir "$apex"
    apex_dir_created=1
fi
mount --bind "$work/payload" "$apex"
apex_bound=1
mount --bind "$work/vintf" "$vintf"
vintf_bound=1
mount --bind "$work/apex-info-list.test.xml" "$apex_info"
apex_info_bound=1
mount --bind "$work/media_codecs_c2.test.xml" "$codec_xml"
codec_xml_bound=1

kernel_start=$(cut -d ' ' -f1 /proc/uptime)
log_start=$(date '+%m-%d %H:%M:%S.000')
echo "Venus IRQ before playback"
grep -i ' venus$' /proc/interrupts || true
LD_LIBRARY_PATH="$work/service-libs:/system/lib64:/vendor/lib64" \
    MESA_GLSL_CACHE_DISABLE=1 "$work/payload/bin/hw/$service_binary" \
    > "$work/service.log" 2>&1 &
service_pid=$!
for attempt in $(seq 1 15); do
    if service check "$component_store" | grep -q ': found$'; then break; fi
    if ! kill -0 "$service_pid" 2>/dev/null; then break; fi
    sleep 1
done
if ! service check "$component_store" | grep ': found$'; then
    cat "$work/service.log"
    logcat -d -T "$log_start" | grep -Ei 'v4l2|minijail|CANNOT LINK|vintf' || true
    exit 1
fi

# Codec enumeration is cached by the media service.
media_pid=$(pidof mediaserver32 || true)
test -n "$media_pid"
setprop ctl.restart media
media_restart_needed=1
for attempt in $(seq 1 15); do
    current_pid=$(pidof mediaserver32 || true)
    if [ -n "$current_pid" ] && [ "$current_pid" != "$media_pid" ] &&
        service check media.player | grep -q ': found$'; then
        break
    fi
    sleep 1
done
test -n "$current_pid"
test "$current_pid" != "$media_pid"
service check media.player | grep ': found$'

decode() {
    codec=$1
    fixture=$2
    width=$3
    height=$4
    CLASSPATH="$work/venus-mediacodec-probe.jar" timeout -k 5 75 app_process \
        /system/bin VenusMediaCodecProbe "$codec" --elementary \
        "$work/$fixture" "$width" "$height" 240
}
avc_status=0
hevc_status=0
if [ "$mode" = avc ] || [ "$mode" = both ]; then
    decode c2.v4l2.avc.decoder avc-1080p.h264 1920 1080 || avc_status=$?
    echo "Venus IRQ after 1080p AVC (probe exit $avc_status)"
    grep -i ' venus$' /proc/interrupts || true
fi
if [ "$mode" = hevc ] || [ "$mode" = both ]; then
    decode c2.v4l2.hevc.decoder hevc-2160p.hevc 3840 2160 || hevc_status=$?
    echo "Venus IRQ after 4K HEVC (probe exit $hevc_status)"
    grep -i ' venus$' /proc/interrupts || true
fi
cat "$work/service.log"
logcat -d -T "$log_start" | grep -Ei 'V4L2|CCodec|VCODEC|minijail|CANNOT LINK' || true
dmesg | awk -v start="$kernel_start" '
    /^\[/ { current=$0; sub(/^\[ */, "", current); sub(/\].*/, "", current) }
    current+0 >= start+0 && tolower($0) ~ /venus|vcodec|smmu|iommu|dqbuf|hfi|watchdog/ { print }
' > "$work/kernel.log"
cat "$work/kernel.log"
if grep -Eqi 'VCODEC.*(access|translation) fault|Unhandled context fault' "$work/kernel.log"; then
    echo "Kernel fault detected during Venus playback" >&2
    exit 1
fi
test "$avc_status" -eq 0 && test "$hevc_status" -eq 0
