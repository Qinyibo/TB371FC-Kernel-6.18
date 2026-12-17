#!/system/bin/sh
set +e

mkdir -p /data/vendor/tzstorage
chmod 0770 /data/vendor/tzstorage
chown system:system /data/vendor/tzstorage

if [ -d /dev/block/bootdevice ] && [ ! -L /dev/block/bootdevice ]; then
    rm -rf /dev/block/bootdevice
fi
ln -sfn /dev/block/platform/soc@0/1d84000.ufshc /dev/block/bootdevice

if ! lsmod | grep -q '^sg '; then
    insmod /data/local/tmp/sg.ko
fi
sleep 1
chmod 0666 /dev/sg* 2>/dev/null

setprop vendor.gatekeeper.disable_spu true
/vendor/bin/qseecomd </dev/null >/data/local/tmp/qseecomd_live.log 2>&1 &
sleep 2
if [ "$(getprop vendor.sys.listeners.registered)" != "true" ]; then
    setprop vendor.sys.listeners.registered true
fi

LD_LIBRARY_PATH=/system/lib64:/vendor/lib64:/apex/com.android.vndk.v30/lib64 /data/local/tmp/tb371fc_km64_hmac_init
echo "HMAC_RC=$?"

i=0
while [ $i -lt 45 ]; do
    if [ "$(getprop sys.boot_completed)" = "1" ]; then
        echo "DESKTOP_READY_AT=${i}s"
        break
    fi
    sleep 1
    i=$((i + 1))
done

stop vendor.fps_hal
sleep 1
start vendor.fps_hal
sleep 2

echo "boot_completed=$(getprop sys.boot_completed) bootanim=$(getprop init.svc.bootanim)"
dumpsys fingerprint | grep -E 'sensorId|HAL deaths'
