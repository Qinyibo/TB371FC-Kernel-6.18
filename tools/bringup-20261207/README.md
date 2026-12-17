# TB371FC Android 16 + Linux 6.18.65 Bring-Up Sync Package (2026-12-07)

本目录打包了 TB371FC（Android 16 + Linux 6.18.65）最新一轮已验证与离线编过的所有驱动、补丁、构建脚本及小体积预编译产物（全部 <2 MB），方便协作者直接 drop-in 复现或基于源码重编。

This directory packages all verified and offline-compiled drivers, patches, build scripts, and compact prebuilt binaries (<2 MB each) for TB371FC (Android 16 + Linux 6.18.65) so collaborators can drop them in directly or rebuild from source.

---

## Status Overview / 状态总览

| Track / 目录 | Status / 状态 | Key Artifacts / 关键产物 |
| :--- | :--- | :--- |
| `fingerprint-gatekeeper-rpmb/` | **Live-verified on TB371FC** | `tb371fc_qseecom_compat.c/.ko`, `tb371fc_km64_hmac_init.c` + binary, `sg.c/.ko`, `step5_patch_build_sg_ufs.sh`, `step5_boot_to_desktop_fp_ready.lf.sh` |
| `camera-af-gt9772/` | **Live-verified on TB371FC** | `tb371fc_gt9772.ko`, `camera-dual-rear-color.qcom.so`, `tb371fc_gt9772_test(.c)`, `step6b_build_gt9772_vio.sh`, `step6d_build_af_camera_so.sh` |
| `pogo-keyboard-detach/` | **Live-verified on TB371FC** | `i2c-hid.ko`, `i2c-hid-of.ko`, `step7_build_pogo_i2c_hid.sh` |
| `torch-live-verified/` | **LIVE HARDWARE VERIFIED** *(physical LED optical check awaits user)* | `tb371fc_torch.c/.ko`, `camera-af-torch.qcom.so`, `step12_build_torch_oot.sh`, `step13_build_camera_af_torch_so.sh` |
| `pd-smb5-live-verified/` | **LIVE HARDWARE VERIFIED** *(real PD/PPS wall charger 9V/12V/PPS wattage test awaits user)* | `tb371fc_pmic2_pd.c/.ko`, `qcom_pmic_tcpm.ko`, `tb371fc_smb5_ro_extended.ko`, `pd-smb5-icl-v1-offline.patch`, `step11_build_smb5_ro.sh`, `step14_build_pd_oot.sh` |
| `torch-offline-v5/` | **Offline compile-verified** *(superseded for live drop-in by `torch-live-verified/`)* | `torch-qcom-review-v5-standalone.patch`, `torch-hal-conditional-v2.patch`, `step8_build_torch_v5_offline.sh` |
| `pd-smb5-icl-v1/` | **Offline compile-verified** *(superseded for live drop-in by `pd-smb5-live-verified/`)* | `pd-smb5-icl-v1-offline.patch`, `step9_build_pd_smb5_icl_offline.sh` |

---

## 1. `fingerprint-gatekeeper-rpmb/` (Live-Verified)

### Critical Findings / 关键踩坑记录

1. **Boot-Order & `frp` Symlink Requirement (`PersistentDataBlockService`)**:
   - Android 16 `PersistentDataBlockService` requires `/dev/block/bootdevice/by-name/frp -> /dev/block/loop50` to remain intact **before `sys.boot_completed=1`**.
   - If `/dev/block/bootdevice` is blindly replaced with a symlink to `/dev/block/platform/soc@0/1d84000.ufshc` (for `qseecomd` RPMB access) while `PersistentDataBlockService` is still starting, boot can stall or fail FRP initialization. Ensure `by-name/frp -> /dev/block/loop50` stays intact until after `sys.boot_completed=1` (or bind/preserve the `frp` symlink).
2. **`keymaster64` TA Poisoning (`km_configure()` MUST NOT be called)**:
   - Calling `km_configure()` on the stock `keymaster64` TA returns `-38` (`KM_ERROR_UNIMPLEMENTED` / invalid state) and **poisons the TA into `-1000` for subsequent calls** until reboot.
   - `tb371fc_km64_hmac_init` intentionally skips `km_configure()` and invokes only `get_hmac_sharing_parameters()` + `compute_shared_hmac()` on `libqtikeymaster4.so` so Gatekeeper/Fingerprint auth tokens share a valid HMAC key cleanly.
3. **UFS RPMB SCSI Generic (`sg.ko`)**:
   - `sg.c` / `sg.ko` provides `/dev/sg*` for `qseecomd` RPMB listener access against the UFS RPMB LUN.

### Drop-in Commands

```sh
adb push fingerprint-gatekeeper-rpmb/sg.ko /data/local/tmp/
adb push fingerprint-gatekeeper-rpmb/tb371fc_qseecom_compat.ko /data/local/tmp/
adb push fingerprint-gatekeeper-rpmb/tb371fc_km64_hmac_init /data/local/tmp/
adb push fingerprint-gatekeeper-rpmb/step5_boot_to_desktop_fp_ready.lf.sh /data/local/tmp/
adb shell chmod +x /data/local/tmp/tb371fc_km64_hmac_init /data/local/tmp/step5_boot_to_desktop_fp_ready.lf.sh
# Load qseecom compat (if not built-in), then run the bring-up script after FRP/bootdevice order is respected:
adb shell su -c "insmod /data/local/tmp/tb371fc_qseecom_compat.ko 2>/dev/null || true; sh /data/local/tmp/step5_boot_to_desktop_fp_ready.lf.sh"
```

---

## 2. `camera-af-gt9772/` (Live-Verified)

### Root Cause / 根因

Three fixes are required together for rear GT9772 VCM autofocus to work reliably on Linux 6.18.65:
1. **Missing `vio-supply`**: The CCI I2C bus / GT9772 actuator requires `vio-supply = <0x117>` in the `focus@c` DT overlay, enabled before `vaf` (`ldo7`, 2.8 V) in `tb371fc_gt9772.c`.
2. **DTBO Alignment**: `static const u8 af_dtbo[] __aligned(8)` is required so `of_overlay_fdt_apply()` receives an 8-byte aligned FDT buffer on arm64.
3. **Matching Camera HAL**: `camera-dual-rear-color.qcom.so` must match commit `ef97d2f` (SHA-256 `acfce987698c253f4a9e47c8a498862061c412e5ac6dfb42412579aa97a024eb`) which exports the `TB371FC_GT9772` focus control path.

### Drop-in Commands

```sh
adb push camera-af-gt9772/tb371fc_gt9772.ko /data/local/tmp/
adb push camera-af-gt9772/tb371fc_gt9772_test /data/local/tmp/
adb push camera-af-gt9772/camera-dual-rear-color.qcom.so /data/local/tmp/
adb shell su -c "insmod /data/local/tmp/tb371fc_gt9772.ko"
# Smoke test VCM actuator directly:
adb shell su -c "chmod +x /data/local/tmp/tb371fc_gt9772_test && /data/local/tmp/tb371fc_gt9772_test"
# Bind-mount matching HAL (or install to /vendor/lib64/hw/camera.qcom.so per target layout):
adb shell su -c "mount -o bind /data/local/tmp/camera-dual-rear-color.qcom.so /vendor/lib64/hw/camera.qcom.so && stop vendor.camera-provider-2-4 && start vendor.camera-provider-2-4"
```

---

## 3. `pogo-keyboard-detach/` (Live-Verified)

### Protocol & Implementation / 协议与实现

- **Hardware**: Lenovo Pogo keyboard MCU on I2C `13-0060` (`VID:PID 17EF:6175` / `17EF:6127`).
- **Event Format**: MCU emits HID Report ID `0x06` (`inbuf[2] == 0x06`), where `inbuf[3] & 0x01` indicates physical keyboard state (`1` = attached/online, `0` = detached/offline).
- **Driver Hook**: `i2c_hid_get_input()` intercepts Report ID `0x06` for `17EF:6175`/`6127`, updates `atomic_t pogo_kb_online`, and schedules `struct work_struct pogo_kb_work` to call `hidinput_disconnect(hid)` on detach and `hidinput_connect(hid, 0)` on re-attach (safely cancelled in `i2c_hid_core_remove()`).

### Drop-in Commands

```sh
adb push pogo-keyboard-detach/i2c-hid.ko /data/local/tmp/
adb push pogo-keyboard-detach/i2c-hid-of.ko /data/local/tmp/
adb shell su -c "rmmod i2c_hid_of i2c_hid 2>/dev/null || true; insmod /data/local/tmp/i2c-hid.ko && insmod /data/local/tmp/i2c-hid-of.ko"
# Verify on detach/attach:
adb shell su -c "dmesg | grep 'tb371fc pogo'"
```

---

## 4. `torch-live-verified/` (**LIVE HARDWARE VERIFIED**)

### Live Hardware Verification Summary / 实机验证记录

- **Hardware / 硬件**: `PM8150L` SPMI `SID5` base `0xd300`, `PERPH_TYPE = 0x18`, `PERPH_SUBTYPE = 0x04`.
- **Kernel & Sysfs Verification**: `tb371fc_torch.ko` probes cleanly against PM8150L flash peripheral and exercises `tb371fc_torch_sync` (`0 -> 1 -> 0`) without fault.
- **Camera HAL Verification**: Updated `camera-af-torch.qcom.so` (~1.4 MB, combining GT9772 AF + Torch support) reports `android.flash.info.available = TRUE` to Android Camera2 / Flashlight service.
- **Pending User Physical Check**: Physical LED optical check (visual confirmation of LED emission on the rear housing) awaits user physical verification.

### Drop-in Commands

```sh
adb push torch-live-verified/tb371fc_torch.ko /data/local/tmp/
adb push torch-live-verified/camera-af-torch.qcom.so /data/local/tmp/
adb shell su -c "insmod /data/local/tmp/tb371fc_torch.ko"
# Smoke test torch sync 0 -> 1 -> 0:
adb shell su -c "echo 1 > /sys/class/leds/tb371fc_torch_sync/brightness && sleep 1 && echo 0 > /sys/class/leds/tb371fc_torch_sync/brightness"
# Bind-mount combined AF + Torch Camera HAL:
adb shell su -c "mount -o bind /data/local/tmp/camera-af-torch.qcom.so /vendor/lib64/hw/camera.qcom.so && stop vendor.camera-provider-2-4 && start vendor.camera-provider-2-4"
```

---

## 5. `pd-smb5-live-verified/` (**LIVE HARDWARE VERIFIED**)

### Live Hardware Verification Summary / 实机验证记录

- **Hardware / 硬件**: `pmic@2` (`0-02`) Type-C / PD controller paired with SMB5 charger (`PERPH_TYPE 0x1004 == 0x02`).
- **TCPM & Type-C Port**: `tb371fc_pmic2_pd.ko` + `qcom_pmic_tcpm.ko` bring up `/sys/class/typec/port0` with 4 advertised sink PDOs (`5V`, `9V`, `12V`, `PPS`).
- **SMB5 ICL Safe Floor Fix (`req_ma == 0 -> 500 mA`)**: Updated `pd-smb5-icl-v1-offline.patch` ensures TCPM `TYPEC_CC_RP_DEF` (`req_ma == 0`) maps to the 500 mA safe floor instead of 0 mA. Verified live on PC USB with `SMB5 0x1370` (`USBIN_ICL_CFG`) / `0x1108` (`AICL_ICL_STATUS`) = `500 mA` and **zero ADB drop**.
- **Diagnostics**: `tb371fc_smb5_ro_extended.ko` provides read-only SMB5 register inspection (`step11_build_smb5_ro.sh`), and `step14_build_pd_oot.sh` rebuilds the OOT PD stack.
- **Pending User Physical Check**: Real PD/PPS wall charger 9V/12V/PPS wattage test awaits user physical verification.

### Drop-in Commands

```sh
adb push pd-smb5-live-verified/qcom_pmic_tcpm.ko /data/local/tmp/
adb push pd-smb5-live-verified/tb371fc_pmic2_pd.ko /data/local/tmp/
adb push pd-smb5-live-verified/tb371fc_smb5_ro_extended.ko /data/local/tmp/
adb shell su -c "insmod /data/local/tmp/qcom_pmic_tcpm.ko && insmod /data/local/tmp/tb371fc_pmic2_pd.ko"
# Verify Type-C port0 and SMB5 ICL registers:
adb shell su -c "ls -la /sys/class/typec/port0"
```

---

## 6. `torch-offline-v5/` (Offline Compile-Verified Archive)

- `torch-qcom-review-v5-standalone.patch`: Standalone `leds-qcom-flash.c` patch adding `tb371fc_torch_sync` sysfs interface (50 mA safe sync current), 15-minute `delayed_work` safety timeout (`TB371FC_TORCH_MAX_MS`), `torch_fault_latched` fault gate, and forced torch-off on shutdown/suspend.
- `torch-hal-conditional-v2.patch`: Conditional camera/torch HAL integration patch.
- `step8_build_torch_v5_offline.sh`: Reproducible offline build script for Linux 6.18.65.

```sh
git apply torch-offline-v5/torch-qcom-review-v5-standalone.patch
```

---

## 7. `pd-smb5-icl-v1/` (Offline Compile-Verified Archive)

- `pd-smb5-icl-v1-offline.patch`: Initial board-scoped (`lenovo,tb371fc` + SMB5 `PERPH_TYPE 0x1004 == 0x02`) patch for `drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c` (see `pd-smb5-live-verified/pd-smb5-icl-v1-offline.patch` for the live-verified revision with the `req_ma == 0 -> 500 mA` safe floor fix):
  - Implements `set_current_limit` writing `USBIN_ICL_CFG (0x1370)` in 50 mA steps (500 mA safe / 3000 mA max, optional `lenovo,fixed-5v-test-only` 500 mA cap) with readback verification and `AICL_ICL_STATUS (0x1108)` logging.
  - Wires `USBIN_CMD_IL (0x1340)` suspend bit (`BIT(0)`) into `qcom_pmic_typec_port_set_vbus()` with readback verification.
- `step9_build_pd_smb5_icl_offline.sh`: Reproducible offline build script for Linux 6.18.65.

```sh
git apply pd-smb5-live-verified/pd-smb5-icl-v1-offline.patch
```

---

## Checksums / 校验和

See [`SHA256SUMS`](./SHA256SUMS) for SHA-256 hashes of all packaged files. Verify with:

```sh
cd tools/bringup-20261207
sha256sum -c SHA256SUMS
```
