# TB371FC ACK 6.18.65 + 原生 UFS Android 16 跨会话交接文档

- **交接日期**：2026-12-05 20:50 CST（UTC+8）
- **当前分支**：`collab/ack618-usb-bugfix`
- **目标设备**：`device01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`；`recovery_a` 保留原厂 TWRP 安全救援入口，禁止误覆盖）
- **当前运行栈**：ACK 6.18.65 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（LineageOS 23 / Android 16）+ `userdata` + `metadata`

当前实机于北京时间 2026-12-09 启动 ACK 6.18.65 #15，A 槽。候选镜像只更新 ramdisk 内的 KTZ8866 与 PS5169 模块，源码及证据见提交 `5bba0ba3940f350e9a67626c18b7bb8f4d0ac7f0`。背光亮度 0、64、255 的寄存器写入与有线 ADB 已实测，PS5169 的正反插、DP 和错误重试仍待验证。详见[实机证据](evidence/2026-12-09-ktz8866/device.txt)。

- 当前镜像 `artifacts/2026-12-09/ps5169-ktz8866/boot_a.img`，实机回读 SHA-256 为 `aa48965eecdaee0f3ed90a47a28d312a6eb44c162479fad421809d3b9cf305ca`。
- 回退镜像 `artifacts/2026-12-09/venus-runtime-0019/session-close-boot/boot_a-session-close.img`，SHA-256 为 `9f2bb0a85477be1ff90a890af91b7de49f77fdaf90d002b42e140c87eb890579`。
- 启动完成后 A 槽成功标记查询仍返回 `0`，退出码 `70`，与更新前一致。

[Venus 交接](HANDOFF-2026-12-09-VENUS-PICTURE.md)记录了更新前的镜像与当前 vendor 基线。下文记录 12 月 5 日的外设验收与镜像基线。

---

## 一、已通过实机验收（`DEVICE_VERIFIED`）功能清单

| 模块 | 状态 | 关键实现与报告链接 |
| --- | --- | --- |
| 原生 UFS 启动 + 8GB 全内存（~6.49 GiB 可用） | `DEVICE_VERIFIED` | `tb371fc_hi_bad_window@1d3000000` `no-map` 绕过坏区；[报告 46](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/46-2026-12-04-MEM8G-NOMAP-UNLOCK.md) |
| 显示 + GPU 硬件加速（Adreno 650 / Mesa Turnip / Open Composer） | `DEVICE_VERIFIED` | 1840×2944 原生分辨率，Gralloc5 `mapper.minigbm.so`；[报告 45](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/45-2026-12-04-PLANA-ACK618-FULL-PARITY.md) |
| 有线 USB ADB 冷启动自动上线（`18d1:4ee7`） | `DEVICE_VERIFIED` | `a600000.usb` + `0x4ee7`，开机 ~19–22s 自动上线，`adb push` 78–225 MB/s；[报告 53](docs/PORTING/53-2026-12-05-WIRED-USB-AND-ADSP-QDSP6-BRINGUP.md) |
| ADSP PAS + QRTR + PDR + QDSP6 APR 全栈 | `DEVICE_VERIFIED` | `remoteproc@17300000`（`adsp.mdt`）0.128s `running`，`pd-mapper` + `qrtr-smd.ko`，`q6core`/`q6afe`/`q6asm`/`q6adm` 自动绑定；[报告 53](docs/PORTING/53-2026-12-05-WIRED-USB-AND-ADSP-QDSP6-BRINGUP.md) |
| SLPI + 主线 FastRPC (`hexagonrpcd`) + 全套 41 项传感器 + 自动旋转 | `DEVICE_VERIFIED` | `remoteproc@5c00000`（`slpi.mdt`）`running`，开源 `hexagonrpcd` + [补丁 0001](patches/sensors/0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch)，`bmi3x0`/`tcs3408`/`qmc630x`/`bu52053nvx` 41/41 传感器与自动旋转实测通过；[报告 54](docs/PORTING/54-2026-12-05-SLPI-SENSORS-FULL-STACK.md)、[报告 57](docs/PORTING/57-2026-12-05-AUTOROTATE-41-SENSORS-AND-AP500U-STYLUS-VERIFIED.md) |
| 联想原装磁吸 POGO 键盘与多指触控板（`17EF:6175`） | `DEVICE_VERIFIED` | PM8150L `vreg_l1c`/`vreg_l8c`/`vreg_l10c`（置 `bob` 之后防自锁）+ `i2c@a94000` `keyboard@60` + `i2c-hid`/`hid-multitouch`；[报告 55](docs/PORTING/55-2026-12-05-POGO-MAGNETIC-KEYBOARD-TOUCHPAD.md) |
| AP500U 主动手写笔（落笔即写 + 4096 级压感 + 倾角 + 悬停 + 双侧键） | `DEVICE_VERIFIED` | 补齐 `novatek,pen-support` + `novatek,stylus-resol-double`，反汇编原厂 ZUI 内核修复为联想 4 字节 `{0x50, 0x7B, 0x01, 0x00}` 启用命令与 `0x00` ACK 校验（[补丁 0007](patches/ack-61865/0007-input-nt36523-lenovo-tb371fc-4byte-0x7b-pen-enable.patch)）；[报告 57](docs/PORTING/57-2026-12-05-AUTOROTATE-41-SENSORS-AND-AP500U-STYLUS-VERIFIED.md) |
| QCA6390 Wi-Fi / MM8013 电量计 / PM8150 RTC / 硬件按键 | `DEVICE_VERIFIED` | 冷启动零手动干预自动可用；[报告 45](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/45-2026-12-04-PLANA-ACK618-FULL-PARITY.md)、[报告 48](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ca244db88d8533fc7f9b5e02f41e694000a416ba/docs/PORTING/48-2026-12-04-HARDWARE-KEYS-AND-SPMI-IRQ-FIX.md) |

---

## 二、12 月 5 日镜像与关键文件位置

### 本地工作区
- 12 月 5 日实机镜像目录（不入 Git）：`artifacts/2026-12-05/ufs-sensors-v2/`
  - `boot_a.img`：`61,911,040` B，SHA-256 `4ed6d1f2c283b796063cf452828b321520953d1a415a7b56a1b474fbb5e3a35c`
  - `vendor-ufs.raw`：`514,203,648` B，SHA-256 `e1979b8becdfd14a0c9a9c006b561238358431ff564be3642c1ecf288f4577c4`
  - `super.img`：`3,200,397,964` B（由 `scripts/los23/host/make_super_and_vbmeta.py` 拼接 `artifacts/2026-12-05/ufs-native/system-ufs.raw` 与上述 `vendor-ufs.raw` 生成）
- 本地 `adb` / `fastboot`：`artifacts/2026-11-29/platform-tools/platform-tools/`
- 原厂救援镜像备份（内含未压缩 ZUI 4.19 ARM64 内核，可用于反查原厂驱动行为）：`artifacts/2026-11-25/inputs/recovery-original.img`
- 统一打包脚本：[scripts/los23/native/pack-ack618-ufs-cloud.sh](scripts/los23/native/pack-ack618-ufs-cloud.sh)

### 云端构建机关键路径
- 内核源码树：`/hy-tmp/ack-61865-planA/src/kernel_common`（已打好 `0007` 手写笔补丁，备份在 `drivers/input/touchscreen/nt36523/nt36xxx.c.bak.prepen`）
- 内核编译输出：`/hy-tmp/ack-61865-planA/out`
- Clang 工具链：`/hy-tmp/ack-61865-planA/toolchain/linux-x86/clang-r596125/bin`
- 增量编单个内核模块示例：
  ```sh
  export PATH="/hy-tmp/ack-61865-planA/toolchain/linux-x86/clang-r596125/bin:$PATH"
  make -C /hy-tmp/ack-61865-planA/src/kernel_common O=/hy-tmp/ack-61865-planA/out \
    ARCH=arm64 LLVM=1 LLVM_IAS=1 -j$(nproc) drivers/input/touchscreen/nt36523/nt36523_ts.ko
  ```
- 静态交叉编译的 `hexagonrpcd`：`/hy-tmp/ack-61865-planA/sensors/hexagonrpcd`
- 原厂 DSP 固件（禁止入 Git）：`/hy-tmp/ack-61865-planA/adsp-fw/qcom/sm8250/`
- 同机型参考仓库：`/hy-tmp/ack-61865-planA/refs/TB371FC-6.12/`

---

## 三、后续实机记录

12 月 6 日至 8 日的传感器冷启动、144 Hz、四扬声器、双摄、板载录音、蓝牙耳机等验收见[12 月 8 日交接](HANDOFF-2026-12-08-VENUS-DMAHEAP.md)。

---

## 四、重要避坑提醒（供下轮直接复用）

- **切勿在运行中强杀 `hexagonrpcd`**：主线 FastRPC 断开 listener 会触发 SLPI `fatal error`；虽然现已补齐 `/vendor/firmware/qcom/sm8250/slpi.*` 支持自动热恢复，但仍应避免无故 `stop vendor.tb371fc_hexagonrpcd_sdsp`。
- **`logcat` 命令务必加 `-t N` 或 `-s <tag>`**：当前系统有未注册的 `IBiometricsFingerprint` 刷屏，不加过滤/行数限制的 `logcat -d` 容易阻塞。
- **`fdtput` 写十六进制地址务必用 `-t x`**：如 `fdtput -p -t x ... reg 60`（用 `-t u ... 0x60` 会写成 `0`）。
- **TB371FC `fastboot boot` 不可用**：返回 `unknown command`，已授权刷写 `boot_a` / `dtbo_a` / `super`（始终保留 `recovery_a` 原厂 TWRP）。
