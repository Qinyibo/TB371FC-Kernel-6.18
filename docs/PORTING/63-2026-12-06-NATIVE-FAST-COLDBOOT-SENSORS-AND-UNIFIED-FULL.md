# 63 · UNIFIED-FULL 全栈融合 + 原生快速冷启动（`StartNativeSensorService = 10ms`，零软重启）

- **日期**：2026-12-06 20:10 CST（UTC+8）
- **设备**：`<DEVICE-SERIAL>` / `TB371FC-LINUX618-DIAG`（Lenovo TB371FC / SM8250，A 槽）
- **内核**：`Linux 6.18.65-tb371fc-android16-firststage #2 SMP PREEMPT Sun Dec 6 18:35:17 CST 2026 aarch64`（`ABI-AGAINST-144.diff` 为 `0` 行，`MODULE_AUDIT checked=97 bad_ver=0 missing=0 crc_mismatch=0`）
- **新增补丁**：`patches/sensors/0002-hexagonrpcd-support-fast-rw-persist-registry.patch`（基于 `linux-msm/hexagonrpc@3702396f` + `0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch`）
- **更新脚本**：`scripts/los23/native/pack-ack618-ufs-cloud.sh`、`tools/sensors/build-hexagonrpcd.sh`、`tools/sensors/apply-fast-coldboot-offline.sh`、`tools/sensors/verify-unified-full.sh`
- **实机验证日志**：`evidence/android/2026-12-06-tb371fc-unified-full-native-coldboot.txt`

---

## 一、两处关键根因与修复

1. **彻底消除 SLPI 传感器冷启动 ~63s 阻塞（移除 72s 软重启脚本）**：
   - **根因**：`hexagonrpcd`（`apps_std_fopen_with_env`）原实现拒绝 `'w'`/`'a'` 写模式，且 `listener.c` 输入监听缓冲仅 `256` B；SLPI 启动时会对约 283 个 registry 组逐一写入 `/mnt/vendor/persist/sensors/registry/registry/../temp.json`，每次失败后 `sns_registry_osa.c` 休眠 20ms 并重试 10 次（实测产生 `2,830` 条写拒绝错误，共阻塞约 58–63 秒），拖超时 `StartNativeSensorService`（`17.5s–19.6s` 失败）。
   - **修复**：
     - 合入 `patches/sensors/0002-hexagonrpcd-support-fast-rw-persist-registry.patch`：按原厂 `libsdsprpc.so` 协议补全 `apps_std_fopen`/`fopen_with_env`（支持 `r`/`w`/`a`/`+`）、`apps_std_fwrite`（`msg_id=5`）、`apps_std_fremove`（`msg_id=24`）、`apps_std_mkdir`（`msg_id=29`，修正上游 `HRPC_ARG_BLOB_SEQ` 缺陷）、`apps_std_rmdir`（`msg_id=30`）、`apps_std_ftrunc`（`msg_id=32`）与 `apps_std_frename`（`msg_id=33`）；`listener.c` 监听缓冲扩至 `65536` B；`iobuffer.c` 支持 0 字节写入；虚拟目录与 sysfs 仍严格只读。
     - `init.tb371fc.adsp.rc` 在 `on fs` 保持物理 `/dev/block/by-name/persist` 只读（`ro`）挂载，将其下 `sensors/registry/`（334 个文件）复制到纯内存 `tmpfs` `/dev/sns_reg_rw/`，并将 `/vendor/etc/hexagonrpcd-root/sensors/registry` 指向 `/dev/sns_reg_rw`。
     - `mkfs.erofs -zlz4hc -T 1230768000` 对齐 `/vendor/etc/sensors/config/*.json` 时间戳；完全移除 `tb371fc-sensors-coldboot.sh` 72s 软重启绕过。

2. **修复 `adsp.b11` `-ENOENT` 切根竞态**：
   - 早期 init 在加载 `qcom_q6v5_pas.ko` 后若立即 `handoff` 切根，会打断 ADSP 19 段固件加载并报 `Direct firmware load for qcom/sm8250/adsp.b11 failed with error -2`。
   - 在切根前以 100ms 间隔轮询 `remoteproc` 直到 `adsp` 与 `slpi` 均进入 `state=running` 再继续（实机仅等待 `ticks=2`，约 ~200ms）。

---

## 二、真机原生冷启动验收结果（`boot_a-unified-full.img` 单刷验证）

- **`boot_a-unified-full.img`**：原始载荷 `53,723,136` B（`51.23 MiB`），填充后 `100,663,296` B，SHA-256 `594451a64eea6dfcdd81d6eceebb55ff752dd98243460ea4f789ba1a6b5eaa04`
- **首次 `sys.boot_completed=1`（无 72s 等待、无软重启）**：开机 `46s` 完成全系统就绪（`ro.boottime.vendor.tb371fc_hexagonrpcd_sdsp=5.811s`，`ro.boottime.vendor.sensors-hal-2-0-multihal=14.858s`）
- **`StartNativeSensorService`**：**`10ms`**（对比此前 `17,489ms–19,605ms` 超时失败，提速 >1,700×）
- **`hexagonrpcd` I/O**：`syscw=337`、`wchar=78150`（零失败重试；`/dev/sns_reg_rw/registry` 共 `334` 个文件；物理 `/mnt/vendor/persist` 确认 `ro,seclabel,nosuid,nodev,noatime`）
- **全硬件状态**：
  - **传感器与霍尔盖**：`Total 41 h/w sensors, 41 running 0 disabled`、`bu52053nvx Hall Effect Sensor Wakeup (connections=1)` + `TB371FC Hall Lid Switch`（`SW_LID`）、实时加速度计与霍尔事件
  - **ADSP / 音频**：`TB371FC_RPROC_READY adsp=running slpi=running ticks=2`、`remoteproc0: slpi running` + `remoteproc1: adsp running`、4×TFA9894 QS `TB371FCFirstTFA`、`PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1: On`、`AUDIO_RESULT=0`
  - **相机 / 看门狗**：`Number of camera devices: 1`、`CAMERA_RESULT=0`、`DEADLINE_RELEASED_HARDWARE_WATCHDOG_ACTIVE`
  - **视频硬解 / 蓝牙 / Wi-Fi / 屏幕外设 / 电源**：`IComponentStore/v4l2: found`（`c2.v4l2.avc.decoder`、`c2.v4l2.hevc.decoder`）、`btlinux` `state: ON`（`Bluetooth crashed 0 times`）、`wlan0 UP`、`144.00 Hz` 显示 + 触控 + AP500U 手写笔 + POGO 键盘触控板、`cpufreq` 3 簇 `schedutil` + `cpuidle` `psci_idle`、单实例 `pd-mapper`、零崩溃服务
