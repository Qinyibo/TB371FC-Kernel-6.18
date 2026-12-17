# 原生 Android 16 × Linux 6.18 全开源 HAL 栈推进方案（Mainline 路线）

本文档补充 `04-ANDROID-KERNEL-DECISION.md` 未展开的**第三条路线——彻底抛弃高通 A11 闭源 HAL，采用全开源 AIDL HAL 栈在 TB371FC（`spinel` / SM8250）上从原生 Android 16 直推 Linux 6.18 主线内核**。

> 核心结论：**Linux 6.18 上绝对不能指望复用原厂 Android 11 的 4.19 闭源用户态驱动（KGSL / SDM / qcacld / CamX / `audio.primary.kona`）和 4.19 `.ko` 模块**（KMI/vermagic/ioctl 已全部断裂）。唯一可持续、且能延续到后续 Android 版本的解法，是对标 AOSP / Linaro 官方的 SM8250 参考板 **`device/linaro/dragonboard`（RB5 / QRB5165）**，打造**全开源 AIDL HAL + 纯原机微码固件**架构。

---

## 一、全开源 HAL 栈总体架构

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ 原生 Android 16 (AOSP 16 / LineageOS 23.x 纯开源框架，非国产魔改 ROM)      │
├─────────────────────────────────────────────────────────────────────────┤
│ 全开源 AIDL HAL 栈（对标 device/linaro/dragonboard RB5/SM8250）           │
│  ├─ GPU 渲染: Mesa (Freedreno GLES + Turnip Vulkan) + minigbm_msm       │
│  ├─ 显示合成: drm_hwcomposer (Composer3 AIDL) ──► /dev/dri/card0         │
│  ├─ 视频硬解: v4l2_codec2 ──────────────────────► /dev/video* (venus)    │
│  ├─ 音频服务: AOSP Audio Core AIDL (TinyALSA) ──► QDSP6 + 4×TFA9894      │
│  ├─ 无线网络: AOSP Wi-Fi AIDL (nl80211) / BT AIDL ► ath11k_pci / hci_qca │
│  ├─ 触控/键盘: Android InputReader 原生直读 ────► NT36532 / i2c-hid 0x6175│
│  ├─ 系统/电源: Health / USB ConfigFS / Lights / Power / Thermal AIDL     │
│  └─ 安全加密: 软件 KeyMint / Gatekeeper AIDL（前期）                      │
├─────────────────────────────────────────────────────────────────────────┤
│ Linux 6.18 主线内核（TB371FC 设备树与板级驱动补丁 + Android 16 内核特性）   │
│  └─ 仅保留从原机提取的纯硬件固件微码 (/vendor/firmware/*)                  │
└─────────────────────────────────────────────────────────────────────────┘
```

### 明确取舍（提前对齐预期）
- **保留纯固件微码**：GPU `a650_sqe.fw` / `a650_gmu.bin` / `a650_zap.*`、DSP `adsp/cdsp/slpi`、`venus.mbn`、QCA6390 `amss.bin`/`m3.bin`/`board-2.bin`、BT NVM、Novatek 触控固件、`tfa98xx_QS.cnt`。
- **放弃的闭源能力与明确代价**：
  - 前期采用软件 KeyMint，意味着**没有硬件级 StrongBox 与 Widevine L1（仅 L3）**；
  - 摄像头在主线仅能走实验性 `qcom-camss` + `libcamera`（前期用软构占位或 UVC 外接相机保证系统不崩溃），画质/稳定性短期不可与原厂 CamX 相比；
  - 高瓦数私有电荷泵快充前期让位于标准 PM8150B / USB-PD 充电。
- **核心收益**：彻底甩掉 Android 11 闭源 Vendor 历史包袱、原生吃满 Linux 6.18（eBPF、PSI、binderfs、`io_uring`、MGLRU 等）与最新 Mesa Turnip/Freedreno，后续升级更高版本 Android 或双启动桌面 Linux 均畅通。

---

## 二、TB371FC 实锤硬件 × Linux 6.18 驱动 × Android 16 HAL 逐项对照与攻坚排序

硬件真值综合自本仓库 `03-HARDWARE-INVENTORY.md`、`05-DRIVER-PORTING-MATRIX.md` 与新导入的 `host-work/board-reference/R3_BOARD_DRIVER_GAPS.md`（基于真机 13 份 DTBO 与 4.19 原厂驱动源码核实）：

### P0｜点火、显示与核心输入（系统跑起来的硬门槛）

| 子系统 | TB371FC 实锤器件（DT/源码证据） | 6.18 主线方案与已有进展 | Android 16 开源 HAL | 难点与攻坚拆解 |
|---|---|---|---|---|
| **启动链 & 早诊** | Bootloader 禁用 `fastboot boot`（实测 `unknown command`），`boot v2` 布局 | **已验证阶段 1**：`4.19 R108 recovery` → `kexec` → `6.18`（第三轮加 `watchdog_v2.enable=0` 后已不再复位） | 无 | **当前头号阻塞点**：先做 kexec v4 诊断载荷（`VA_BITS=48`、关 `RANDOMIZE_BASE`/EFI、`FB_SIMPLE`、`ramoops 0x9e380000`、`simple-fb 0x9c000000`），拿下 6.18 早期启动日志与亮屏 |
| **存储与 USB** | SM8250 UFS + SDCC2 microSD + DWC3 USB3 | UFS / SDCC2 已在 6.18 出补丁编通；USB2/ACM 串口链路已在调试 | AOSP USB / USB Gadget AIDL（ConfigFS）+ F2FS/EROFS | 先跑通 UFS 与 USB CDC/RNDIS 持久化日志通道，再推进 Android `first_stage_init` 挂载 |
| **显示面板 & 背光** | BOE / Tianma `NT36532` 3K DSC 双 DSI（DTBO 含 `<120 144 60 30>`）；双 `ktz,ktz8866a` (`i2c5`) / `KTZ8866b` (`i2c11`) `@0x11` | `patches/display/` 已备好 `nt36523` 变体、DPU 压缩宽度修正、双 KTZ8866 与 Tianma DTS | **`drm_hwcomposer`**（Composer3 AIDL）+ Lights AIDL（映射背光 sysfs） | **最硬的骨头之一**：先 `simplefb` 验证点亮；再上机实测原生 DRM/KMS 双 DSI + DSC（先稳定 60Hz 彩条/刷新，再切 `drm_hwcomposer` 与 120/144Hz 动态帧率） |
| **GPU 渲染** | Adreno 650 + GMU | `patches/prototype/0002` 与 `tb371fc-linux618-adreno-probe.sh` 已准备（待真机核验固件加载） | **Mesa（Freedreno + Turnip）+ `minigbm_msm`**（Generic Allocator/Mapper AIDL） | 对照 `device/linaro/dragonboard` 编译 Mesa 与 `minigbm_msm`；先在纯 Linux 用 `kmscube` / GLES 像素读回测试确认 3D 硬件渲染无误再进 Android |
| **触控屏** | Novatek `NT36532` SPI | `patches/touch/0001-input-tb371fc-port-hardened-novatek-spi-to-linux618.patch` 已完成编译与固件门控 | **无需 HAL**（Android `InputReader` 直读 evdev） | 确认加载面板匹配的 Novatek 固件、IRQ/reset 时序，实测触摸多点与休眠恢复 |

### P1｜板级外设、通信与电源管理（决定日常可用度）

| 子系统 | TB371FC 实锤器件 | 6.18 主线接入路径 | Android 16 开源 HAL | 难点与参考源码位置 |
|---|---|---|---|---|
| **磁吸键盘（Pogo）** | 标准 `i2c-hid` 控制器（`VID_KB_LENOVO`, `PID 0x6175`）+ 触摸板 HID | 主线 `i2c-hid-of` 框架现成；只需从 R108 `0001-TB371FC-restore-native-keyboard.patch` 迁入 `0x6175` 的 `I2C_HID_QUIRK_NO_RUNTIME_PM` 及按键/霍尔状态适配 | **无需 HAL**（原生输入事件 + 按键布局 `.kl`/`.idc`） | 不需要盲逆协议，直接对照 4.19 补丁与 DTBO 节点配置 I2C 总线、供电脚与 quirk |
| **Wi-Fi 6 & 蓝牙** | QCA6390（PCIe0 + BT UART） | `patches/prototype/0003` 与 `pcie-wlan` 配置已建；需核对 PCIe 供电/复位 GPIO 时序与 `board-2.bin` / BT NVM | AOSP 通用 Wi-Fi AIDL（`nl80211`）+ Bluetooth AIDL | 在轻量 Linux 下用 `iw` / `wpa_supplicant` 压测 PCIe 枚举和长连接稳定，不掉卡 |
| **音频（四扬声器+麦克风）** | 4×`TFA9894`（primary TDM，I2C `0x34–0x37`）+ `tfa98xx_QS.cnt` + ADSP；WCD938x 输入待核实 | QDSP6（`q6afe`/`q6adm`/`q6routing`）+ 移植/适配 `tfa98xx` codec（参考 `05-DRIVER-PORTING-MATRIX.md` 所列 `TB371FC-6.12` 与 `dby-w09`） | **AOSP Audio Core AIDL（TinyALSA 后端）** + `mixer_paths` / UCM 路由 | **第二难啃的骨头**：ADSP 固件加载、TDM 时隙对齐与四声道功放保护校准；必须先在 Linux 下 `speaker-test` 四路全响后再接 Android Audio AIDL |
| **充电 / 电量 / Type-C** | `pm8150b`、`mitsumi,mm8013c06` 电量计、`qcom,smb1390-charger-psy`、`onnn,redriver`、`hq_redriver,ps5169` (`0x28`) | 主线 `pm8150b` + `dwc3-qcom` + 移植 `mm8013c06`（4.19 901 行）；参考 `host-work/board-reference/wsl-ms-patches/ps5169.c` 补 Type-C 极性切换 | AOSP 通用 Health / USB / Power / Thermal AIDL | 先保基础充电/电量与稳定 USB3 角色切换；`CONFIG_SPINEL_CHARGER` 实为名称占位，充电实体已确认为 `smb1390` |
| **视频硬解** | Qualcomm Venus | 主线 `qcom-venus`（V4L2）+ `venus.mbn` | **`v4l2_codec2`** | Android 开机初期允许暂用软件编解码进桌面，随后挂载 `v4l2_codec2` 开启 H.264/HEVC/VP9 硬解 |

### P2｜深度打磨与长尾硬件（功能闭环后再啃）

| 子系统 | 器件与现状 | 路线与注意事项 |
|---|---|---|
| **深度休眠 (`s2idle`/`deep`)** | 依赖 PCIe/Wi-Fi、USB PHY、触控、DSP 正确释放时钟与 RPMh 状态 | **最耗真机排查时间**：逐项对比 `/sys/kernel/debug/wakeup_sources` 与 `suspend_stats` 堵住唤醒漏电 |
| **传感器 / 霍尔** | `isentek,OCH8801-0` 霍尔（I2C `0x18`）；SLPI vs 直连 I2C 待进一步在 DTBO 中全核实 | 直连 I2C/SPI 传感器走 `android-iio-sensors-hal`（AIDL）；若走 SLPI 需 QRTR/FastRPC 桥接或社区方案 |
| **手写笔 / 指纹 / 杂项** | `nxp,ctn730`（笔充/NFC）、`goodix,fingerprint`、NT36532 笔上报、`hqsysfs` | 先保指纹非阻塞开机与 NT36532 笔协议抓包分析，最后再做驱动与 HAL 对接 |
| **前后摄像头** | 未核对完整传感器料号与上电链 | 主线 `qcom-camss` + `libcamera` 仅作远期实验项；Android 16 前期用 External Camera AIDL / 虚拟占位避免 MediaProvider/CTS 框架崩溃 |

---

## 三、分阶段推进门禁（不设虚构工期，过一关锁一关）

### 阶段 0｜离线补齐（已完成主要底座，继续完善 BOM 盲区）
- 利用本仓库既有 `patches/`、`scripts/`、新增的 `host-work/board-reference/`（`dtbo-dts/` 14 份反编译 DTS、`R3_BOARD_DRIVER_GAPS.md`、`ps5169.c`）与私有基线 `baseline-r108`，补齐仍标 `UNKNOWN` 的音频输入（WCD938x）、传感器总线归属和 `mm8013c06`/`i2c-hid` 供电表。

### 阶段 1｜打通 6.18 早期诊断通道（当前最优先断点）
1. 基于第三轮 `kexec`（`watchdog_v2.enable=0`）构造 **v4 诊断载荷**：配置 `VA_BITS=48`、关闭 `RANDOMIZE_BASE` 与 EFI、启用 `FB_SIMPLE`、配置 `ramoops` (`0x9e380000`) 与 `simple-fb` (`0x9c000000`)。
2. 经由 Stage-1 R108 recovery `kexec -e` 跳转后，哪怕回退或重启回 recovery，从 `pstore/ramoops` 与 framebuffer 拿下 **6.18 内核首批真机启动日志与早期亮屏画面**。
3. **过关门槛**：拿到 6.18 真机 `dmesg`（或持续 USB 串口/RNDIS Shell），彻底告别“黑盒跳转”。

### 阶段 2｜在最小 Linux 环境下逐个啃下 6.18 硬件难关
绝不在 Android 启动流程里调驱动。在轻量 Linux rootfs（initramfs / microSD）下按顺序逐个击穿：
1. **Tianma/BOE NT36532 原生 DRM/KMS + 双 KTZ8866 背光**（先 60Hz 稳定输出 `kmscube`）；
2. **Novatek 触控 + Adreno 650（Mesa/Freedreno 渲染读回实机通过）**；
3. **QCA6390 PCIe0 Wi-Fi 6 (`ath11k`) + BT (`hci_qca`)**；
4. **`i2c-hid 0x6175` 磁吸键盘** + **USB3/PD/充电/电量计（`pm8150b` + `mm8013c06` + `smb1390` + `ps5169`）**；
5. **QDSP6 + 4×TFA9894 四扬声器发声**；
6. **144Hz 模式 + `s2idle`/`deep` 休眠唤醒与待机功耗**。
- **过关门槛**：以上核心外设均能在纯 Linux 6.18 下独立出日志、无 panic 稳定运行。

### 阶段 3｜对接原生 Android 16 全开源 HAL 栈
参考 `device/linaro/dragonboard`（RB5/SM8250）建立独立设备树 `device/lenovo/spinel-mainline/`，并确保 6.18 内核开启 Android 16 必需选项（`CONFIG_ANDROID_BINDERFS`、`CONFIG_PSI`、`CONFIG_BPF_SYSCALL`、`CONFIG_CGROUP_BPF`、`CONFIG_SECURITY_SELINUX`、`CONFIG_EROFS_FS`、`CONFIG_F2FS_FS`、`CONFIG_ZRAM`、`CONFIG_DM_VERITY`、`CONFIG_USERFAULTFD` 等），并对齐 Android 16 `netbpfload` / `bpfloader` 对 6.18 内核版本的兼容补丁。按三步逐级过关：
- **M3a（无图形进 ADB）**：打通 boot/kexec 载荷与 `first_stage_init`、`fstab` 动态逻辑分区挂载、`ueventd` 与 `adbd`（初期 SELinux `permissive`）。
- **M3b（开源图形进桌面）**：集成 **Mesa（Freedreno + Turnip）+ `minigbm_msm` + `drm_hwcomposer`（Composer3 AIDL）**，拉起 `SurfaceFlinger`、SystemUI 与原生桌面，触控和磁吸键盘可交互。
- **M3c（外设 AIDL 全接通）**：依次接通 Wi-Fi/BT AIDL、Audio Core AIDL（TinyALSA/QDSP6）、Health/Lights/USB/Power/Thermal AIDL、软件 KeyMint/Gatekeeper 与 `v4l2_codec2` 视频硬解。

### 阶段 4｜日用级收尾
- 144Hz 动态帧率策略完善、SELinux 逐步收紧到 `enforcing`、深度休眠漏电调优，以及传感器/手写笔/DP/摄像头选做项。
