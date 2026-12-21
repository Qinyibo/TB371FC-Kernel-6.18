import sys
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import rows, root, sh, gpt, power, kernel_id

rs = rows()
print("ADB_ROWS:", rs)
t = [tid for _, st, tid in rs if st == 'device'][0]
print("USING:", t)

out = root(t, r"""
echo "=== SLOT & OS ==="
bootctl get-current-slot; bootctl get-active-boot-slot; bootctl is-slot-marked-successful 0; bootctl is-slot-bootable 0
getprop ro.boot.verifiedbootstate; getprop sys.boot_completed; getprop ro.build.id; uname -r
echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
echo "UPTIME=$(cat /proc/uptime)"
echo "BOOTREASON=$(getprop ro.boot.bootreason)"
echo "KERNEL_ID=$(od -An -tx1 -j16 /sys/kernel/notes 2>/dev/null || true)"

echo "=== PARTITION READBACKS ==="
echo "BOOT_W01_LEN=$(dd if=/dev/block/by-name/boot_a bs=4096 count=$((31670272/4096)) 2>/dev/null | sha256sum)"
echo "BOOT_K2_LEN=$(dd if=/dev/block/by-name/boot_a bs=4096 count=$((31666176/4096)) 2>/dev/null | sha256sum)"
echo "VENDOR_V11=$(dd if=/dev/block/mapper/vendor_a bs=4096 count=$((111747072/4096)) 2>/dev/null | sha256sum)"
echo "SYSTEM_S03=$(dd if=/dev/block/mapper/system_a bs=4096 count=$((1329352704/4096)) 2>/dev/null | sha256sum)"

echo "=== ATH11K & DTB WAKEUP ==="
for m in ath11k ath11k_pci cfg80211 mac80211; do
  if [ -e "/sys/module/$m/notes/.note.gnu.build-id" ]; then
    echo "MOD_$m=$(od -An -tx1 -j16 /sys/module/$m/notes/.note.gnu.build-id | tr -d ' \n')"
  fi
done
ls -la /proc/device-tree/soc@0/pcie@1c00000/pcie@0/wifi@0/ 2>&1 || true
find /proc/device-tree -name 'wakeup-source' 2>/dev/null | grep -iE 'wifi|pcie@1c00000|wlan' || true
echo "PCIE_WAKEUP=$(cat /sys/bus/pci/devices/0000:01:00.0/power/wakeup /sys/bus/pci/devices/0000:01:00.0/power/control 2>/dev/null | tr '\n' ' ')"
echo "WLAN0_IP=$(ip -4 addr show wlan0 2>/dev/null | grep inet || true)"
echo "TLS_SETTING=$(settings get global adb_wifi_enabled)"
echo "ADBD_LISTEN=$(ss -tlnp 2>/dev/null | grep adbd || true)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>&1 | tail -n 1 || true)"
echo "WAKE=$(dumpsys power | grep -m1 mWakefulness=)"
echo "TOMBSTONES=$(ls -t /data/tombstones | head -n 5 | tr '\n' ' ')"
echo "WOWLAN_SHOW:"
iw phy phy0 wowlan show 2>&1 || true
echo "DMESG_ATH:"
dmesg | grep -iE 'ath11k|mhi|wow|pcie@1c00000|PM: suspend|PM: resume|qcom-pcie' | tail -n 30 || true
""", 120)
print(out)
gpt(t, True)
power(t)
print("KERNEL_BUILD_ID:", kernel_id(t))
svc = sh(t, "service list")
names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
print("SERVICES_MISSING:", [n for n in names if n not in svc])
