# TB371FC Linux 6.18.64 天马显示交接 · 2026-11-28

工作分支为 `exp/linux618-source-rebuild`，起点为 `ab13026`。沿用 [11 月 28 日交接](24-2026-11-28-OVERNIGHT-SUMMARY.md) 的同机量测和回退备份。旧工作树停在 `d32c25b`，本轮在独立工作树推进。

## 离线校验

- Ubuntu 24.04 WSL2 原生 ext4，Linux Stable `fd7cfd39c88596fec816639ad83cbf3e9d316372`，Clang/LLD 21.1.8。参考 Git 镜像设置了 `core.symlinks=false`，首次编译因此找不到设备树 include。构建入口现为新 ext4 工作树显式开启符号链接。
- 从 `run-ab-002/b` 复用 `r108-runtime.dtb`（972,768 B，SHA-256 `28d75a33434590abad69ec9a5cf3d627492ade0d07c079f9cc8b230440db26d3`）和 `r108-iomem.txt`（10,584 B，SHA-256 `df115f7f66491efac1476721e4ba2c350b7f884deb749c349152226b9bf48cf0`）。RAM 审计值为 7,702,966,272 B，约 7.17 GiB。
- 单独编译的 DTB 读出 TLMM `1c 4`，PDC 唤醒 phandle 一致，UFS 和主 USB2 外设节点可用。天马 NT36532 使用 DSI0 主控，两个同步链路各有四条数据线和独立 PHY，继承的 simplefb 节点已禁用。使用十六进制 `28 4` 做负向测试时，校验器拒绝了该 DTB。

## 构建和打包入口

使用仓库 R108 两阶段打包。复用的 R108 Image SHA-256 为 `fc5f3832cf4e0f6aa421c3503e036fa7a00be0b05fa0a850a7b977bf66c30569`。同机原 TWRP 备份为 104,857,600 B，SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。其它锁定打包工具见[源码重建记录](24-2026-11-27-LINUX618-SOURCE-REBUILD.md)。

```bash
TB371FC_SOURCE_PROFILE=full TB371FC_SOURCE_M2=1 TB371FC_SOURCE_DISPLAY=tianma \
TB371FC_PON_BOOTLOADER=1 bash scripts/build-tb371fc-linux618-source.sh \
    "$linux_reference" "$runtime_dtb" "$runtime_iomem" "$run_parent/m2-tianma"

TB371FC_SOURCE_DISPLAY=tianma bash scripts/pack-tb371fc-source-recovery.sh \
    "$run_parent/m2-tianma" "$r108_run" "$backup" "$busybox" \
    "$mkbootimg" "$kexec_sysroot" "$run_parent/recovery-tianma"
```

## 已出镜像

| Recovery 镜像 | 字节 | SHA-256 |
| --- | ---: | --- |
| `tb371fc-m2-tianma-r2.img` | 75,194,368 | `e57cb6b1ec12f745e7deff676a052a76839aae5c19279bf02b5d47ad411d6075` |
| `tb371fc-m2-tianma-r3.img` | 75,198,464 | `5a667058940dc71ef2d365c176871a929d2acdc76a1aea8d6b19ff637aca9486` |
| `tb371fc-m2-tianma-r4.img` | 75,198,464 | `2cb5f2274daf0f9b6406e8981eadcbdf12e684155a566485b00e72b15acde657` |
| `tb371fc-m2-tianma-r5.img` | 75,198,464 | `d65f382f15d2058a1d395b12d8b41dcaf8f032acd843c31eb93aa7ece3dfaa07` |

每版均独立打包两次，产物逐字节一致。解包核对了 boot v2 SHA-1 ID、R108 内核与启动参数、第二阶段 Image、DTB、initramfs、命令行和 100 MiB 容量上限。R3 增加 `/dev/fb0` 节点和读回校验，R4 将内核输出从测试 framebuffer 移到串口控制台，R5 将完整帧读回 RAM 文件并保留传输计数。各版共用同一批 Image、DTB 和模块。

| 同次构建产物 | SHA-256 |
| --- | --- |
| Image | `02924b2a7d6e9ff88f696220c10ffdea3c5d972e1ed0fb7cd4b819d1164e5db5` |
| Stage-2 DTB | `ec17d31fe84fa4f1207367b3f65e748b3c4359d721e77c4195136cdaed1ef14f` |
| Module.symvers | `75210f59cf8ad45c62f9e15031e9a7bb328ce79537c477d3a9e9c3460c122c3e` |
| tb371fc-ktz8866.ko | `9d9bdcdfdad8683741518b0c6f8075596556ddb078a6a3c103e4cd57d891e9a5` |
| panel-novatek-nt36523.ko | `049449b51bac8f68bdf5e26b7ae05e2cb26fdd22ba1a5c42d461d92727482653` |

构建版本为 `6.18.64-tb371fc-diag-m2-dirty`。`build.sha256` 全量通过，`modules.sha256` 中的 1,370 个 ARM64 模块全部通过。完整产物留在本机。

本次 Windows 输出目录为 `<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-m2-tianma`。用于全量清单校验的 WSL 工作目录为 `/var/tmp/tb371fc-tianma-20261128-codex/m2-tianma-r2`。

## CDC 验收顺序

1. 写入前检查 Fastboot 的序列号 `<DEVICE-SERIAL>`、产品 `spinel`、槽 `a`、解锁状态、100 MiB 容量与同机回退备份。目标分区为 `recovery_a`。
2. 用 R108 CDC 触发第二阶段，确认 6.18 CDC、八核、六个 UFS LUN、watchdog 和两次只读 `boot_a` 首 4 KiB 哈希。先验证串口 `reboot bootloader` 能返回 Fastboot。
3. 再次启动候选。用同次 `modules.sha256` 先校验并加载 `tb371fc-ktz8866.ko`，再加载 `panel-novatek-nt36523.ko`。每次保存 `shell lsmod`、`shell dmesg` 和 `shell display` 响应。
4. `display pattern` 仅向符合规格的 MSM framebuffer 写入 2944×1840 彩条。用 `display brightness low`、`display brightness high`、`display brightness restore` 记录亮度并恢复初值。若 debugfs 提供 KTZ8866 regmap，同时保存两个芯片的亮度和使能寄存器。
5. 拿到显示验收后，另起带天马匹配固件的触控试验。现场触摸产生的 evdev 事件需要另采。

## 真机结果

- 写入前，ColorOS 16 `OPD2413_16.0.0.210(CN01)` 处于 A 槽。ADB 完整读取 `recovery_a` 所得容量和 SHA-256 与同机原 TWRP 备份一致。Fastboot 确认产品、序列号、A 槽、解锁和 100 MiB 各项匹配。
- R2 至 R5 的 Stage-1 COM3 接受 handoff，Stage-2 COM4 回传 Linux 6.18.64、八核在线、六个 UFS LUN、7,702,966,272 B RAM 和看门狗。每轮两次 `boot_a` 首 4 KiB 读回均为 `8a63217d92ba20cc94649e8ab1ef4d13e2f44185a7f8fdbc977e4e3aad53f7db`。串口 `reboot bootloader` 实测回到 Fastboot。
- 先加载 KTZ8866、再加载面板模块。MSM DPU 绑定两条 DSI，两个 DSI PHY 同时绑定，双链路都有中断。`card0-DSI-1` 为 `connected`，活动 CRTC 使用 2944×1840、120 Hz，DPU 分配两路 mixer 和两路 DSC。
- 背光 `bl_power=0`。两颗 KTZ8866 都从硬件寄存器读回亮度 511、1535，再还原到 128。三个档位分别对应 `04:07 05:3f`、`04:07 05:bf`、`04:00 05:10`，两个芯片的使能寄存器都读出 `08:4f`。
- R2 的彩条测试因诊断环境缺少 `/dev/fb0` 未执行。R3、R4 能写入，但哈希读回不一致。R5 用 `cat` 写入、用 `dd` 读回完整 1840 行，输入和读回的 SHA-256 均为 `66e37912d7fb0fdbb90acf5d372376920919b43375b8ed5409e0cc35ec9ccec3`。MSM framebuffer 读写路径的虚拟地址告警仍出现在 dmesg。
- 实体屏两半的显示、肉眼可见的亮度变化和触控 evdev 待现场确认。
- 北京时间 10:06 复核 `<DEVICE-SERIAL>` 在 `spinel` A 槽 Fastboot，`recovery_a` 保留 R5。开工前完整读回验证过同机原 TWRP 备份。

[写入前核验](../../host-work/outputs-raw/tb371fc-linux618-tianma-20261128/preflight.log) · [R5 真机证据](../../host-work/outputs-raw/tb371fc-linux618-tianma-20261128/display-r5.log) · [镜像与构建哈希](../../host-work/outputs-raw/tb371fc-linux618-tianma-20261128/candidate.sha256)
