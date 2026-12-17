# AOSP 17 Wi-Fi on TB371FC

The kernel drives QCA6390 with ath11k_pci. In BoardConfig.mk the AOSP
key BOARD_WLAN_DEVICE := emulator selects the Goldfish nl80211 source
in frameworks/opt/net/wifi/libwifi_hal/Android.bp. Soong links the
device/generic/goldfish:libwifi-hal-emu archive into libwifi-hal.so.
The service checks this linked entry point before reading XML descriptors.
Use the AIDL service and supplicant packages in device.mk. Both provide
their own init and VINTF declarations. The upstream init service name
vendor.wifi_hal_legacy still refers to the AIDL executable.

## Rebuild and inspect

With the TB371FC product selected, build these targets in a fresh output.
Check the inputs before reusing any incremental build.

    m -j4 android.hardware.wifi-service wpa_supplicant
    cd "$ANDROID_PRODUCT_OUT/vendor"
    readelf -dW bin/hw/android.hardware.wifi-service | grep 'android.hardware.wifi-V4-ndk.so'
    nm -D --defined-only lib64/libwifi-hal.so | grep -w init_wifi_vendor_hal_func_table
    nm -DC --defined-only lib64/libwifi-hal.so | grep 'NetlinkMessage::sequence'
    cat etc/vintf/manifest/android.hardware.wifi{-service,.supplicant}.xml

Verify the selected Soong wifi.board_wlan_device as well. A library
exporting the entry point alone can still return WIFI_ERROR_NOT_SUPPORTED.
The AIDL versions in this QPR2 tree are Wi-Fi V4 and Supplicant V6.

## Migration boundary

C208 has an older private library whose initializer returns -3. Its second
DSO and descriptor are necessary on that image. Keep C208 intact. On a
clean build use only the platform dependency chain. Do not transplant
individual libraries to C208, relink the archive by hand, or copy its
vendor_hals XML or legacy init files into the product. For any comparison
build made with additional explicit targets, discard that output before
building a shipping image.

After boot verify a single IWifi/default and ISupplicant/default,
the actual process maps, fresh scan results, association, address
assignment and a new validated default network after each Wi-Fi toggle.
Repeat with the screen off. A successful build does not verify reconnection.

## Screen-off suspend on SS03 with UG01

Removing the USB data wake source during a gadget reset let the tablet
enter s2idle. With WoWLAN disabled, the kernel logged DEAUTH_LEAVING
between suspend entry and the firmware reload. Android then reported
five failed PNO starts with reason -3. One explicit scan restored the
connection without turning on the screen. This was assisted recovery.

Check the two paths separately. In the tested kernel, wiphy_suspend in
net/wireless/sysfs.c calls cfg80211_leave_all when no WoWLAN request
exists or the driver declines it. A successful ath11k suspend with a
disconnect wake trigger takes the associated-station path. This does
not implement scheduled scanning or restore an already lost association.

In the temporary trigger experiment, compare the station association
timestamp in CLOCK_BOOTTIME, BSSID and IPv4 address, excluding the
decreasing lease lifetime. Confirm rdev_suspend reports disconnect=1
and count only complete machine_suspend pairs. Two windows of 8.27 s
and 8.23 s retained the same association timestamp and address. Only
the first also passed the full USB test. In the second the host test
helper tried to reconnect while no gadget driver was bound. A third
12.89 s window retained the timestamp but the control transport
disconnected. All temporary triggers were removed. No long-idle,
unplugged, genuine AP-loss recovery or production boot result follows
from these measurements.

The AIDL supplicant reads /vendor/etc/wifi/wpa_supplicant_overlay.conf.
Test wowlan_triggers=disconnect together with wowlan_disconnect_on_deinit=1.
The second setting retains explicit disconnect on interface teardown.
Verify both through the native service before adopting the configuration.
Do not replace this with a startup command or enable Android PNO by
declaration alone. See D:/capture/TB371FC-20261215-P0/USB3/Link01/
under cmd-1g, wow-b, wow-c and wow-d.

### Runtime PNO prerequisites on SS03 + UG01

The running ath11k build ID is `bc22c2b457cb4fd234ed2e342f2daef62d6f1d96`.
`iw phy phy0 info` reports 16 scan SSIDs, 16 match sets and network
detection during WoWLAN. Its supported command list omits scheduled
scan start. The driver sets the limits in ath11k/mac.c for firmware
NLO, but does not set max_sched_scan_reqs or supply sched_scan_start
and sched_scan_stop. The WMI match and scan-complete IDs in wmi.h
also have no runtime result handlers in this build.

On the Android side, the two Wi-Fi resource lookups returned false
and dumpsys wifi reported `mSoftwarePnoEnabled = false`. In this QPR2
source, WificondScannerImpl.isHwPnoScanRequired checks disconnected
state and config_wifi_background_scan_support. WifiScanningServiceImpl
requires both config_wifiSwPnoEnabled and DeviceConfigFacade's
software_pno_enabled for its separate alarm-based path. With neither
path enabled it returns REASON_INVALID_REQUEST before wificond can
issue NL80211_CMD_START_SCHED_SCAN. Keep the board resources unchanged.

To qualify runtime offload, verify firmware command acceptance, delivery
of fresh results to mac80211, explicit stop and a subsequent restart.
Check the suspend boundary separately. net/mac80211/pm.c cancels
scheduled scans unless the WoWLAN `any` trigger is set. The tested
`disconnect` trigger preserves an existing connection, and alone cannot
search for a network after the connection is lost. Capture a genuine
loss followed by a fresh match, wake, association, address and HTTPS
without initiating a scan from the host.

Local evidence in `D:/capture/TB371FC-20261215-P0/WiFi-NLO01/` includes
capabilities.txt and associated-cache.txt. The latter came from
NL80211_CMD_GET_SCAN. AP TSF was 52544.83 s versus 7749.30 s uptime,
so the AP-clock-behind case is still open.

### Screen-on loss on SS03 + UG01 during AnTuTu 12.0.4

Keep the loss of transport, firmware crash and recovery failure separate.
Times below are seconds since boot on the tablet. The last wireless
sample at 1758.69 reported wlan0 up. The owner still saw the test moving
after wireless ADB stopped responding. Wired ADB later showed the same
system_server and SurfaceFlinger PIDs, with uptime matching the elapsed
host time within one second.

| Time | Observation |
|---|---|
| 1879.237 | AnTuTu reached its results activity. |
| 1928.867 | Local deauthentication, reason 3. Android recorded screenOn=true. |
| 1937.597 | QCA6390 reported MHI_CB_EE_RDDM. The firmware dump contained the partial assertion name `whal_umac_tcl_srng_suspe`. |
| 1947.109 | The WMI peer-create command timed out. |
| 1947.902 | The firmware init handler logged the per-CE interrupt dump. |
| 1957.349 | PMF QoS setup returned -108. mac80211 warned that restart failed. |
| 2149.833 | Authentication still timed out after a normal Wi-Fi toggle. |
| 2218.978 | A one-time PCI driver reprobe with Wi-Fi disabled followed by Wi-Fi enable restored association on channel 149. |

IPv4, Android validation, two HTTP 200 responses and same-session wireless
ADB were verified. ICMP received 0/2 replies. The benchmark process
survived. Do not automate reprobe or count it as autonomous recovery.
The initial transport loss predates the recorded firmware crash.

The 6.18.65 reset path waits up to ten seconds with `ar->conf_mutex`
held in `ath11k_mac_op_start`. A thermal sysfs read takes that mutex in
`ath11k_thermal_get_cur_throttle_state`. Reconfiguration unregisters the
cooling device before clearing CRASH_FLUSH, while the register path skips
already registered radios. The board thermal HAL invoked the getter at
3623.592, 3625.591 and 3627.591 in a later isolated trace. This confirms
a real reader. There is no blocked-reader stack from the failed restart.
On a natural recurrence correlate the restart worker, thermal unregister,
reconfigure completion and first PMF command. Do not inject a firmware
crash. Verify the cooling device link and readings after recovery.

Local evidence under USB3/Link01/Antutu01 includes wifi-crash-kernel.txt,
wifi-stage-reasons.txt, wifi-reprobe-assoc.txt, wifi-thermal-trace.txt,
wifi-trace-cleared.txt and wifi-after90.txt. The temporary probe was
removed. No user network identifiers or raw dumps are required here.

### WR01 boot and normal lifetime check, 2026-12-15

The WR01 control rebuilt SS03 byte for byte. On the test device the only
changed boot archive entry was lib/modules/ath11k.ko (Build ID
c98bbd0dde92b882f6bd07531379a299e7692686). The device readback of the
31,649,792-byte image matched SHA-256
35ca16aed81b68a85f05187cad5a6e361c0f6e399719e8f0ff26e97129158c44.
UG01 was unchanged. All 119 running module IDs matched the selected
files, with 6,832 imports checked. Live VINTF was compatible.

The device associated at uptime 13.694 s before the first user unlock.
In an isolated trace with the screen on, the driver returned success for
90 TX submissions and mac80211 reported 90 ACK flags. After a controlled
Wi-Fi disable and normal PCI detach/attach, the cooling device count
went 5 to 4 to 5, with only ath11k_thermal removed and restored. The
thermal service PID was unchanged. Reassociation, IPv4, DNS and HTTPS
200 were verified. The USB-connected screen-off sample recorded 45 TX
successes and 45 ACK flags with the link still up. These are aggregate
counts. Neither sample recorded a firmware crash or exercised system
suspend. Neither proves recovery from the original failure.

Local evidence is in WiFi-Recovery01/on-device and USB3/Link01/Antutu01
(wr01-*). Keep the recovery candidate distinct from the shipping series
until the recovery boundary has been validated.
