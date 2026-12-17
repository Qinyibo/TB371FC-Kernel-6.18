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
| **启动链 & 早诊** | Bootloader 禁用 `fastboot boot`（实测 `unknown command`），`boot v2` 布局 | **真机已验证 R108 装载**：应用侧看门狗未启动，R108 可装载 6.18 并接收跳转触发，第二阶段无 CDC 实证 | 无 | **当前阻塞点**：补齐真实 6.18 早期启动证据。参考同机型 6.12 的 48 位 VA 和 GENI UART，保留已经实测的 R108 装载路径 |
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
1. v4 已补齐 6.18 的 RAM map，v5 实测禁用 R108 的 CNSS，v6 将第二阶段限制为本机装载窗口。用同机型 6.12 的配置生成 48 位 VA、关闭 KASLR/EFI、内建 GENI 的独立构建对照。若接物理 UART，选择已核对的 `0x988000`。ramoops 和 framebuffer 另用本机实测保留区验证。[上游依据与真机对照](19-2026-11-27-UPSTREAM-KEXEC-REFERENCES.md)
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

## TWRP 回读

在已进入 TWRP 的测试机上，用主机执行
`python3 scripts/read-twrp-pstore.py --serial DEVICE_SERIAL --out run-001`。
每次指定新的主机目录。工具从 pstore 和可用的 last_kmsg 接口收集原始字节，另存当前 recovery 的 dmesg、启动 ID、内存图及可用的运行时 FDT。没有已挂载的 pstore 时，只尝试在 /tmp 的临时目录只读挂载 pstore，完成后卸载。退出码 0 表示取得非空历史记录，2 表示读取完成但没有历史记录。历史记录需用载荷标记和本轮试验时间线归属；当前 recovery 的 dmesg 单独保存。

本机存档的 TWRP 运行时 FDT（SHA256 `1167776fe4796d4a3192dd335cb83cc447302542896a7d9cb2ce0679aa52dcfe`）将 `0x9e300000..0x9e3fffff` 声明为 dfps_data_region，旧建议地址 `0x9e380000` 位于其中。此树没有 ramoops 节点。历史 #789 采集器的地址也需要独立核对。先取得实际读写两端及交接阶段的内存图、kexec 段和保留区，再生成候选 DT。内建 PSTORE_RAM/PSTORE_CONSOLE 仅提供驱动，读取端也需要同一保留区和兼容的记录布局。首次验收使用唯一标记经同一复位路径回读。6.18 注册 ramoops 之前发生的故障可能没有记录。

2026-11-25 在测试机的 ColorOS 15 / A 槽写入内核日志对照标记，经正常重启进入原 TWRP 3.7.1_12-0。
其 4.19.157 #1 运行配置关闭 PSTORE、DEVMEM，运行时 FDT 哈希与存档一致，采集返回
`no_previous_log_interface`。原 TWRP 自身会把 /data 挂载为读写。对照机随后返回原系统。

读端候选使用同机型 4.19.325 #789 的原版 Image（嵌入配置启用 PSTORE、PSTORE_RAM、
PSTORE_CONSOLE）与原 TWRP ramdisk、recovery DTBO。使用 dtc v1.7.2 的 fdtget / fdtput 构建：

```sh
python3 scripts/build-twrp-ramoops-reader.py --recovery recovery-original.img --image Image --out twrp-reader-v1.img
```

三个实际板型 DTB 均预留 0x27e000000 开始的 2 MiB，console 1 MiB、record 128 KiB，
其余保留给 dmesg；原始尾部 FDT 原样保留。该地址在原 TWRP 的运行时内存图中属于普通 RAM，
只有启动新 DT 并在运行时确认已独占预留后才能用于试验。首次独立验收在同一候选 recovery 内
写入唯一 kmsg 标记，正常重启直接回到该候选，再从 console-ramoops 中读回标记；
6.18 与 R108 交接端的实际预留和 kexec 装载范围仍须另行验证。

本轮读端候选为 85,626,880 字节，SHA256
`60c748614b37c5514eeed757069a69739fee736a2dbabcac57d0d546cfe68f2a`。
三个基础 DTB 分别与原 recovery DTBO 条目 2、7 合并，六种结果均保留相同的 ramoops 地址、
record 和 console 大小。实测时可给回读命令附加 `--marker 本次唯一标记`，
主机会检查历史记录中的原始字节；仅在 recovery 当前 dmesg 出现的标记不会通过。

同日已在 `spinel` A 槽测试 reader v1。刷后读回的镜像区段 SHA256 与候选一致。TWRP #789
注册了 `0x200000@0x27e000000` ramoops，唯一 kmsg 标记在写入会话的 dmesg 中可见。
重启回同一候选后 boot ID 变化，ramoops 再次注册，已挂载的 pstore 为空，回读测试未通过。
第二次启动的 PM8150 日志报告 Hard Reset 和 cold boot。该结果将排查范围缩小到
重启前的环形缓冲写入、复位时的保留以及下次启动读取。PMIC 日志单独无法证明擦除内存的环节。
下一次试验应先验证写端确实更新 console ring，再用可验证的保留内存交接对照验证读端。

随后构建 `--headless-warm` 变体，禁用 TWRP UI 的自启动，保留 ADB，并给
`qcom,pshold` 节点添加 `qcom,force-warm-reboot`。候选 SHA256
`d0ede812d4579aea533404f52c91232f7855fadbd38fc1853ab47df4166196b5`
与刷后镜像区段读回一致。实机挂载表没有 /data 和 /metadata。第一轮写入 kmsg 标记后，
直接重启的 recovery 会话在采集前断开。后续终于可读的 recovery 会话报告 PMIC warm boot，
其 pstore 目录为空，但 USB 期间有过多次枚举，无法把后续空目录归属于标记之后的第一次启动。
当天结束前已用 Fastboot 恢复原 recovery_a。

下一轮优先在 recovery 启动时将本轮 boot ID、复位原因和 pstore 保存到 tmpfs，配合 USB
枚举后立即一次性读回。若仍无法得到连续的启动证据，需要让写端额外报告实际 ring 写入，
或使用 UART 获取更早的输出。

见 [2026-11-25 实测交接](14-2026-11-25-TWRP-READBACK-HANDOFF.md) 和 [2026-11-26 init 阶段快照候选](15-2026-11-26-TWRP-WARM-SNAPSHOT.md)，以及[重启原因和暖重启对照](16-2026-11-26-TWRP-WLAN-RESET.md)。R108 与 6.18 的内存描述和入口验证见 [kexec 内存与入口定位](18-2026-11-26-KEXEC-RAM-AND-ENTRY.md)。
