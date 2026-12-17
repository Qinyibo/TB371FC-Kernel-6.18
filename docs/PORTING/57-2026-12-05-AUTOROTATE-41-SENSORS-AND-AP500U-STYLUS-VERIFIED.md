# 57 · AP500U 手写笔联想原厂 4 字节 `0x7B` 协议修复与 41 项传感器 / 自动旋转实机验收

- **日期**：2026-12-05 20:35–20:48 CST（UTC+8）
- **设备**：`device01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **内核**：`6.18.65-tb371fc-android16-firststage+ #7 SMP PREEMPT Sat Dec 5 11:07:46 CST 2026 aarch64`（增量重编 `nt36523_ts.ko`）
- **基线提交**：`9201482d735b66650ccfcf9438ae84376bf3f9c6`（`collab/ack618-usb-bugfix`）
- **新增补丁**：[0007-input-nt36523-lenovo-tb371fc-4byte-0x7b-pen-enable.patch](../../patches/ack-61865/0007-input-nt36523-lenovo-tb371fc-4byte-0x7b-pen-enable.patch)
- **更新脚本**：[pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)
- **脱敏原始证据**：[2026-12-05-autorotate-and-ap500u-stylus-verified.txt](../../evidence/android/2026-12-05-autorotate-and-ap500u-stylus-verified.txt)

---

## 一、实机验收结果汇总

| 验证项目 | 验证等级 | 关键实机证据 |
| --- | --- | --- |
| AP500U 主动手写笔落笔书写（`NVTCapacitivePen`） | `DEVICE_VERIFIED` | 按反汇编原厂 ZUI 内核还原的 4 字节命令 `{0x50, 0x7B, 0x01, 0x00}` 启用后，天马 NT36532 一次应答成功（`send Cmd 0x7B 0x01 0x00 success, tried 1 times (ENABLE pen)`）；用户实机划笔书写响应正常，`NVT-ts-spi` 中断从 `0` 升至 `2848` |
| 全套 41 项传感器与自动旋转屏幕 | `DEVICE_VERIFIED` | `slpi=running`、`adsp=running`，`dumpsys sensorservice` 报告 `Total 41 h/w sensors, 41 running 0 disabled`（`bmi3x0 Accelerometer` 实时事件 50 条、`Device Orientation Wakeup` 实时事件激活），用户实测开启自动旋转正常旋转且桌面流畅不卡死 |
| SLPI 热恢复固件与冲突服务清理 | `DEVICE_VERIFIED` | 将 `slpi.*` / `adsp.*` 同步投放至 `/vendor/firmware/qcom/sm8250/` 并禁用不兼容的旧 `sscrpcd` / `adsprpcd` / `cdsprpcd` 启动项；移除 `hexagonrpcd` 的 `class core` 避免框架重启误杀导致 SLPI 崩溃 |
| 冷启动免软重启直接 41 项传感器 | `PARTIAL` | 当前 `on late-fs` 仍早于 `fstab0` `mount_all --late` 挂载 `/mnt/vendor/persist` 约 1.6s，开机后需一次重启 `sensors-hal` + 软重启框架拉起 `SensorService`；下一轮在 `init.tb371fc.adsp.rc` 中改为 `mount_all` 之后启动并等 `ISensors` 就绪即可彻底消除 |

---

## 二、关键技术根因与修复

### 1. AP500U 手写笔落笔无反应（100% 根因破获）
- **现象**：`/dev/input/event4`（`NVTCapacitivePen`）已注册且 Android `InputReader` `Enabled: true`，但划笔时 `NVT-ts-spi` 硬件中断计数保持不变（零中断）。
- **反汇编原厂 ZUI 4.19 内核**：从 `recovery-original.img` 提取未压缩 ARM64 `Image`，定位 `nvt_support_pen_set`（`0xa5f9e8`）与 `nvt_support_pen_set_nfc`（`0xa5f960`），确认天马 `novatek_ts_tm_fw_6.bin` 与小米 Pad 5 协议存在两处关键差异：
  1. **极性完全相反**：小米驱动以 `0x7B 0x00` 表示启用、`0x7B 0x01` 表示关闭；联想 TB371FC 固件以 **`0x01` 表示启用、`0x00` 表示关闭**，且上电默认关闭。
  2. **命令长度与应答校验不同**：联想固件要求 **4 字节** SPI 写入 `{EVENT_MAP_HOST_CMD(0x50), 0x7B, enable, submode}`，随后等待 20ms 读回 `buf[1] == 0x00` 作为固件确认（最多重试 5 次）。
- **修复**：在 [0007-input-nt36523-lenovo-tb371fc-4byte-0x7b-pen-enable.patch](../../patches/ack-61865/0007-input-nt36523-lenovo-tb371fc-4byte-0x7b-pen-enable.patch) 中改为发送联想 4 字节 `0x7B` 命令并校验 `buf[1] == 0x00`，同时保留 `pen_submode` 与 `debug_pen_raw` 模块参数便于后续调试。

### 2. SLPI `offline` 导致进桌面卡死与传感器服务加固
- **根因**：此前仅将 `slpi.mdt + b00..b20` 放在 `boot_a` initramfs，未放入 `/vendor/firmware/qcom/sm8250/`。一旦 `hexagonrpcd` 退出触发 SLPI crash，内核热恢复报 `-ENOENT` 使 SLPI 停留在 `offline`，随后 `SensorService` 激活加速度计时 `sensors-hal` 同步阻塞等待 QMI，卡死 `system_server` 与桌面。
- **修复**：更新 [pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)：
  1. 将 `adsp.*` 与 `slpi.*` 同步投放至 `/vendor/firmware/qcom/sm8250/`，保障运行态 SSR 自动恢复；
  2. 直接注释禁用原厂不兼容的 `sscrpcd`、`adsprpcd`、`adsprpcd_audiopd`、`cdsprpcd` init 服务项；
  3. 将 `vendor.tb371fc_hexagonrpcd_sdsp` 移出 `class core` 并在 `on late-fs` 启动，避免软重启框架误杀 `hexagonrpcd`。

---

## 三、镜像哈希与复现

- `boot_a.img`：`61,911,040` B，SHA-256 `4ed6d1f2c283b796063cf452828b321520953d1a415a7b56a1b474fbb5e3a35c`
- `vendor-ufs.raw`：`514,203,648` B，SHA-256 `e1979b8becdfd14a0c9a9c006b561238358431ff564be3642c1ecf288f4577c4`
- `dtbo_a.img`：`4,299,963` B，SHA-256 `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
- 注：大体积镜像及厂商专有固件（`adsp.*`、`slpi.*`、`novatek_ts_tm_fw_6.bin` 等）不进入 Git 仓库；协作者按脚本与补丁即可完全复现。
