# TB371FC 早期启动交叉核对 · 2026-12-04

- 同机 2026-11-20 的真实 bootloader Fastboot 已成功下载 boot.img，然后在 Booting 阶段返回 `FAILED (remote: 'unknown command')`。该记录与 `fastboot fetch` 无关。尚无出厂 ABL 改版或设备启用该命令的新证据。[实机原始输出](../build/2026-11-20-tb371fc-linux618-diagnostic.log)
- SHIFTPHONES 公开 ABL 参考源码只在 `ENABLE_BOOT_CMD` 时注册 `boot`。其 RAM 路径依然调用 `LoadImageAndAuth`，可保留 DTBO/vbmeta 路径且可能运行 `ClearUnbootable`。该行为只能解释参考实现，不能证明本机启用命令。[Fastboot 分发](https://github.com/SHIFTPHONES/android_bootable_bootloader_edk2/blob/sos-3.x/QcomModulePkg/Library/FastbootLib/FastbootCmds.c) · [AVB 载荷清单](https://github.com/SHIFTPHONES/android_bootable_bootloader_edk2/blob/sos-3.x/QcomModulePkg/Library/avb/VerifiedBoot.c)
- 同一参考 libavb 在常规 descriptor 哈希路径按 `hash_desc.image_size` 哈希；若顶层设置 `VERIFICATION_DISABLED`，`load_requested_partitions()` 走 `get_size_of_partition` 后调用整分区读。不能从 DTB 扫描或哈希上界推断尾部从未被读。本机 214 已实测整块补零且从 TWRP 回读匹配，普通启动仍回 Fastboot。[参考 libavb](https://github.com/SHIFTPHONES/android_bootable_bootloader_edk2/blob/sos-3.x/QcomModulePkg/Library/avb/libavb/avb_slot_verify.c) · [214 实机](ufs-native-214-215-boot-fbe.txt)
- 213 的实际 DTB `stdout-path=serial0:115200n8`，指到 `/soc@0/geniqup@9c0000/serial@988000`，节点状态 `okay`。原厂 4.19 启动参数使用 `0xa90000`，在 213 里对应 `/soc@0/geniqup@ac0000/serial@a90000`，状态 `disabled`。184 FBE 内核已编入 `SERIAL_EARLYCON` / `SERIAL_QCOM_GENI` / `SERIAL_QCOM_GENI_CONSOLE`。应先用板载接收端验证实际端口和电平，再使用按 `stdout-path` 的 earlycon 或早期入口标记。本机 COM7 是 USB Gadget ACM，从 CDC 抓到的历史 printk 不能替代实时板载 UART。
- 216 阳性对照证明当前 `boot_a` 普通启动通道能运行已知 4.19 镜像。217 改 panic 等待未产生可归因的时间差，218 pstore 无保留记录。ACK 早期启动根因仍开放。当前缺乏经验证的暖保留区域、外接板载 UART 和 JTAG 采集结果。原始 211m 裸写 logfs 会持久改动额外分区，未采用。下一轮只有能提供直接的早期执行信号的改动才应再刷普通启动。[216–218](ufs-native-216-218-normal-control.txt)
- 224 用可启动 ACK 做了标记保留对照。已看到第一轮写入，随后走内核 `reboot,bootloader`、由 Fastboot 再进同一 recovery，第二轮 ramoops 注册后没有导出旧记录。此结果仅对该重启链有效，尚未测得 217 的实际复位类型。候选板载 UART 应先验证板上测试点、电平及已知内核输出，普通启动的早期交接仍未定位。[224 实机记录](ufs-native-222-quota-224-pstore.txt)

- 207 前，206 的刷写记录显示 `recovery_a` 装的是 206，207 又把相同哈希的镜像写入 `boot_a`，随后发出普通 `fastboot reboot`。返回的 ACK CDC 能证明镜像执行了。首阶段打印的 `not in recovery mode` 来自对 `/system/bin/recovery` 的存在检查，不能指认 ABL 读取的分区。209b 再次把同一镜像写入两处，15.2 秒回 Fastboot，CDC 0 字节。后续正常开机测试应使用可区分的镜像标识，保留原 TWRP 作为救援入口。原始记录为 `D:/capture/test-206-direct-ack-vbmeta-uevents/device-r1/events.jsonl`、`D:/capture/test-207-boot-a-direct-206/device-r1/` 和 `D:/capture/test-209b-reproduce-207/`。[AOSP 16 恢复模式判定](https://android.googlesource.com/platform/system/core/+/android16-release/init/util.cpp#676)

## 同机 ABL 和原 TWRP 的观测入口

从原 TWRP 只读提取同机 A、B 两个 ABL 分区，均为 1 MiB，SHA-256 均为 `d8a22301462a4fc43cce9048ec71a9efea5f75f14904105aef57c257d682df39`。固件卷位于镜像 0x3000，解出 LZMA 区段后有具体的 recovery/mission 模式、Kernel Load Start/Done 及一条禁用 Hyp UART 日志的格式串。地址为解压区段内的偏移。没有执行路径或实时输出的证明。DeepSeek 交叉复核任务 `5bf31e7cfaf89cd42f7fcce7bfbb7ea4` 已完成。

同次原 TWRP 真机打印 Bootloader start/end 与 Kernel MPM 等 KPI。原厂设备树存在 `qcom,msm-imem@146bf000/boot_stats@6b0`，`reg=<0x6b0 0x20>`，以及标记 `no-map` 的 `res_xbl_uefi_log_region@80880000`，长度 `0x14000`。TWRP 没有 `/dev/mem` 或 `/sys/kernel/xbl_log`，未读取保留区。KPI 只属于当前这次 TWRP 启动，未证明上一轮记录能跨复位保留。原始读数和两份分区镜像留在 `D:/capture/tb371fc-stock-abl-observability/`。[Qualcomm boot_stats 读取实现](https://android.googlesource.com/kernel/msm/+/2d6f0a6828b52c32d2588c6d1069957afdb1124d/drivers/soc/qcom/boot_stats.c)

## 234、236、237 的固件日志区核对

直接解析三个 boot v2 镜像内的 DTB，三份 DTB 的 SHA-256 都是 `90cc9c19e0a405d4e76e716c87f4b6f9f9fee35b50825fef3c8fe73a8d0b1540`。两个原厂日志窗口 `0x80880000..0x80893fff` 和 `0xb0000000..0xb007ffff` 在三份镜像的 `/memory` 均为空洞，与 FDT 头的 reservation map 和 `/reserved-memory` 中其他节点均无重叠。同机原 TWRP 当前的 `/proc/iomem` 中也没有覆盖两区的 System RAM 资源。此前只搜节点名称不足以判断 ACK 可否分配这两个区。普通启动时提供给内核的最终 DTB 仍未拿到。

Qualcomm RFC 的 SA8775 测试驱动从设备树指定窗口只读导出 UEFI 文本。同一作者的公开样本包含 LinuxLoader、普通启动、boot_a 加载和内核解压信息。这说明这种日志在参考平台可以覆盖待区分的阶段。TB371FC 本机能否提供相同内容、一次暖复位后能否保有失败记录，都需要分别做阳性对照。原 TWRP 实测没有 debugfs 和 /dev/mem，并且强制校验模块签名，测读应走已验证的 ACK recovery。 [Qualcomm RFC](https://lkml.indiana.edu/hypermail/linux/kernel/2308.2/06621.html) · [作者测试样本](https://gist.github.com/ninadnaik-quic/914e86f6a0acadade632dc45b727d87b#file-xbl-log-dump-L486)

## Gemini 交叉排查后的同机取证

- 2026-12-04 19:05–19:06，从原 TWRP 经 ADB 重启到同机 Fastboot，然后返回原 TWRP。没有执行分区刷写命令。Windows ETW 的 USBHUB3 在同一控制器的 1 号端口记录了该序列号的 `18d1:d00d`（Fastboot，11:05:37.293 UTC）和 `18d1:4ee7`（TWRP ADB，11:06:01.881 UTC）。本机工具 `tools/ack-workflow/trace-usb-boot.ps1` 的独立烟测能保存并读取同一套日志提供程序，且拒绝覆盖已有捕获。原始 ETL、解码 CSV 和主机时间线在 `D:/capture/test-238-xbl-log-control/`。235 和 237 当时未开 ETW，无从补录本来可能短暂出现的未知设备。下一轮必须以同一 USB 口判读。仅见端口断连或枚举错误无法归因给 ACK，须结合可区分的 Gadget 描述符或其他内核标记。[微软 USB ETW](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/usb-event-tracing-for-windows)
- 同机 TWRP 实时 DT 报 `cont_splash_region@9c000000`，长度 `0x02300000`，同址 `disp_rdump_region` 前 `0x00800000` 与它重叠。TWRP DRM 确实报告一个显示启用了 continuous splash。这个保留区还缺当时真正扫描的面地址、平面偏移、stride、格式和 modifier，也没有本机 SimpleFB 节点可供照抄。在确定扫描布局前不盲写地址。日后经 recovery 阳性对照证实 ACK 专用色块后，看到色块可确认进过 ACK。无色块仍覆盖 ABL 未交接、ACK 探针前失败、普通模式屏幕扫描状态不同三种情况。
- 同机 216 普通启动与此次原 TWRP 的实测参数都含 `androidboot.dtbo_idx=2`、`androidboot.dtb_idx=0`，均无 `skip_initramfs` 和 `androidboot.force_normal_boot`。现用 ACK 的 `init/initramfs.c` 也没有按这两个参数决定解包的分支，其外部 initramfs 解包依赖内核收到 `initrd_start` 并且未强制内置 ramdisk。AOSP 的 `force_normal_boot` 由 Android first-stage init 读取。失败轮的实际 FDT 或参数仍无读数。[AOSP 16 first-stage init](https://android.googlesource.com/platform/system/core/+/android16-release/init/first_stage_init.cpp#121)
- IMEM KPI 目前只证实能读当次启动。0x80880000 的输出种类与暖复位是否覆写仍无同机实测。应先由可启动 ACK recovery 只读确认其内容，之后才决定是否值得做跨复位对照，不能据此判 235/237 未交接。

## 238 的同机固件日志阳性对照

以 231 的 ACK 6.18.65 Image 与命令行原样重打包。只新增同机原厂 DT 指出的 `0x80880000`、长度 `0x14000` 的 `no-map` 节点，以及 RAM 里的只读探针和 CDC 导出。模块核验父节点、唯一物理区间和 System RAM 重叠，写出 debugfs 0400 的内存副本。补全设备树父节点比较与 iomem 描述符检查后，用原 r596125 按同一 `Module.symvers` 通过 W=1、-Werror 和模块符号 CRC 校验。DeepSeek 实现任务 `833754dc2e4cedfd337ad6c950f81412`。

镜像 57,004,032 字节，SHA-256 `bf91d308adffe932ec0437c9cca9cc2be5aeba52c038bbb91b7e09d861f1f5d1`。2026-12-04 19:15 在 <DEVICE-SERIAL> A 槽仅写 `recovery_a` 并由 Fastboot 启动。主机 ETW 记录同一端口 Fastboot → ACK CDC → Fastboot → 原 TWRP。CDC 导出 81,920 字节，设备与主机哈希一致，SHA-256 `5f43e99ae86ecf99f82391a1fd7791ee78ef4233887ec7134c741d1b3424b468`。私有原始日志与源码、构建脚本均在 `D:/capture/test-238-xbl-log-control/`。

快照中只有一次 UEFI 起止记录。当前启动的 ABL 显示 `Fastboot=0, Recovery:1`，进入 recovery 路径，实际加载 `recovery_a`，以橙色状态完成校验，并记录 `Exit EBS [13515]`。它也记录了 vbmeta 的 HASH_MISMATCH 和未发现附在 kernel 段的 DTB。此轮仍然进入 ACK，故这两行在此 recovery 对照中可出现于成功启动。该快照证明日志区能记录本轮 ABL 和 ExitBootServices。正常失败启动的上轮日志能否读到，仍待对照。

自动回到同机 Fastboot 后恢复原 TWRP。原 TWRP ADB 回读 `recovery_a` 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`，`boot_a` 为 `123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`。电量 64%，TWRP 报正在充电。

## 239 普通启动总线复验和跨重启留存对照

先保留原 TWRP，将已知的 237 普通启动镜像原样写入 `boot_a`。Fastboot 执行 reboot 后 14.948 秒，Windows USBHUB3 在原口重新注册 `18d1:d00d`，15.562 秒完成同机 Fastboot 身份确认。这个窗口没有登记 ACK 的 `1d6b:0104` 或其他新 USB 设备，CDC 0 字节，ADB 未枚举。A 槽尝试数 7 → 6，未标记 unbootable。这个结果仍无法区分 ABL 内失败和 ACK 在成功枚举 USB 之前失败。

回到 Fastboot 后直接刷入已验证的 238 读取器并走 recovery，期间未启动原 TWRP，也未额外重启。这个随后的维护启动在同一 USB 口登记 `1d6b:0104`，成功导出的 81,920 字节 SHA-256 为 `8401477e87cd1a04da1a2466c0840cb92b200a2c89857f8e1364c331ef1d67ef`。窗口里只有新一次 UEFI Start / Exit EBS，模式为 Recovery:1，并且只记录了加载 `recovery_a`。唯一的 `boot_a` 字串实际来自 `boot_apt_test`。没有得到上一轮普通启动的 ABL 日志。按本次实测，这个窗口可用来追踪成功进入 ACK 的当前启动，用它在重启后回读普通失败轮无法定位交接。

先恢复原 TWRP 并回读 237 写入的完整镜像，再恢复 `boot_a` 原始备份。两者读回哈希和 238 对照后的基线一致。设备回到原 TWRP A 槽，64% 充电。私有原始 ETW、包校验、CDC 和回退日志在 `D:/capture/test-239-abl-failed-boot-retention/`。后续普通启动需要新的实测观测点，例如能明确归因到 ACK 且早于 USB 的显示标记，或取得同机板载 UART 点位与电平。现已确认原厂 splash 保留区，真正的扫描地址与格式仍待取证。

## 240 ARM64 入口延时对照

使用 222 的 ACK 6.18.65 构建树、r596125 工具链和独立 mount namespace。原树 Image 仍为 `cdbe02274320680aa73c0451c7f52c4308c568f6bdd07950ea3ee1bbced8b12e`。实验补丁受编译宏控制，位于 `primary_entry` 最前，保留传入寄存器，仅读架构计时器，有限轮询。0 秒与 4 秒两份汇编的 `.idmap.text` 只差一条指令。最终两份 49,399,816 字节的 Image 只有偏移 `0x25520c0` 的单字节不同，`0c → 8c`，对应 `mov w12,#0 → #4`。重新链接的 vmlinux 导出符号 CRC 与原构建一致。Recovery 两份包沿用 238 的 DTB、ramdisk、cmdline。普通两份包沿用 236/237 的 DTB、ramdisk、cmdline、gzip 和 96 MiB 宽度。[Linux arm64 引导入口契约](https://docs.kernel.org/arch/arm64/booting.html)

同机、同一 USB 控制器和端口上的四次实测，起点均为主机收到 Fastboot reboot 应答。

| 启动入口 | 延时设置 | USBHUB3 首个目标枚举 | 首次 CDC 打开 | Fastboot 身份确认 |
|---|---:|---:|---:|---:|
| recovery_a | 0 秒 | ACK CDC 16.099 秒 | 17.141 秒 | 27.656 秒 |
| recovery_a | 4 秒 | ACK CDC 20.186 秒 | 21.219 秒 | 32.672 秒 |
| boot_a | 0 秒 | Fastboot 14.991 秒 | 无 | 15.703 秒 |
| boot_a | 4 秒 | Fastboot 14.927 秒 | 无 | 15.781 秒 |

recovery 的 USB 枚举顺延 4.087 秒，校准通过。串口首段偶有丢失，本次两轮 XBL 数据未通过完整解码，因此没有把固件快照用于计算时间。普通启动两轮的 CDC 都为 0 字节，ADB 未枚举，未见其他新 USB 设备注册。0 秒与 4 秒的普通返回时刻差 −0.064 秒。实测排除了这种入口延时能按同样方式推迟普通启动回 Fastboot。无法排除普通路径未到延时代码、早期计时器条件与 recovery 不同、独立的固件复位计时仍在运行等情形。仍不能从时间阴性断定 ABL 没有交接。

两次普通对照均保留原 TWRP，失败后对实际写入的 boot 镜像和恢复的 boot 备份分别整分区回读。最终 `boot_a` 为 `123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`，`recovery_a` 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。源码变更在 `patches/diagnostic/0003-arm64-tb371fc-entry-timing.patch`，现有原始日志、包及 SHA256SUMS 在 `D:/capture/test-240-ack-entry-time-marker/`。下一轮普通启动需要真实可观测的入口标记，或一项已有同机依据的启动路径改动。

## 242 复用已知可启动的 boot v2 版本字段

216 是同机普通启动成功的 4.19 控制，237 是可经 recovery 启动但普通模式失败的 ACK 载荷。242 以完整 96 MiB 的 237 为基线，只把偏移 `0x2c` 的 4 字节换成 216 对应值，`0xc75d263c`（99.87.36 / 2099-12）→ `0x16000182`（11.0.0 / 2024-02）。逐字节比较确认其他内容不变，保留 header v2、原命令行和原 gzip Image、DTB、ramdisk。镜像 `D:/capture/test-242-stock-boot-v2-version-control/test-242.img`，100,663,296 字节，SHA-256 `58f3c04ede9ff5091c323647bf6b2cf8997818dbe81365b934fb232c8663b0b1`。

2026-12-04 20:34 同机 A 槽，只写 `boot_a`，保留原 TWRP。普通 reboot 的 USBHUB3 在 14.996 秒登记同一端口的 Fastboot，15.719 秒确认同机。CDC 0 字节，ADB 未枚举，A 槽仍可启动，重试数 6。单独换成已知正常的版本字段未解除普通启动失败。这次仅改变 boot v2 的这一字段，未修改 Android 用户态版本属性或 AVB/回滚元数据。通过独立 TWRP 读回实写候选，恢复原备份后两个启动分区均通过完整 SHA-256。原始 ETW、构建脚本、镜像与证据均在 242 目录。

另比较 216 和 237 的 DTB 容器。216 有 3 个 Kona DTB，均用 `qcom,board-id = <0 0>`，依次对应 SoC 版本 2.1、2.0、1.0。216 已实测选中 DTB 0 和 DTBO 2。237 只有一个 DTB，其 `qcom,msm-id = <0x164 0x20001>`、`qcom,board-id = <0 0>`，与 216 被选中的那份相同。因此基础 selector 属性未见差异。普通 237 的真实 DTBO 合并结果仍未知。
