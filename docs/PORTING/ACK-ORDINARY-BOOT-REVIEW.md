# TB371FC 原生启动性能与可靠性复核

适用基线为 test-274/275 的普通 A 槽启动。原厂 R108 ABL 加载 `boot_a`，应用板级覆盖层，再直接进入 ACK 6.18.65。Android 16 / LineageOS 23 的 system 和 vendor 由 UFS 上既有逻辑卷提供。`/data`、`/metadata` 目前使用易失实验卷，SELinux 为 Permissive。两次启动都有不同的 boot ID 和认证 ADB 证据。 [实机基线与哈希](../../evidence/android/ufs-native-273-ordinary-android.md)

## 同机时间基线

| 检查点 | 274 | 275 | 计时起点 |
| --- | ---: | ---: | --- |
| Fastboot 确认 `boot_a` 写入 | 3.01 s | 2.79 s | 主机开始刷 `boot_a` 前的标记 |
| 首次认证 ADB 样本 | 48.36 s | 46.43 s | Fastboot 确认重启 |
| 读到 `sys.boot_completed=1` | 64.64 s | 64.91 s | Fastboot 确认重启 |
| 内核计时与主机计时基差 | 14.54 s | 14.63 s | 主机重启到同一完成样本减该样本的 uptime |
| Wi-Fi PHY 就绪 | 5.67 s | 5.60 s | 内核 |
| 人为 DSI 等待解除 | 8.93 s | 8.93 s | 内核 |
| DRM 连接器就绪 | 9.70 s | 9.63 s | 内核 |
| Android 第一阶段 init | 9.71 s | 9.64 s | 内核 |
| Android 第二阶段 init | 10.01 s | 9.91 s | 内核 |
| F2FS 数据卷挂载 | 16.71 s | 16.53 s | 内核 |
| 常规 APEX 激活完成 | 23.85 s | 23.73 s | 内核 |
| 发起 `vdc cryptfs init_user0` | 24.33 s | 24.21 s | 内核 |
| 读到 `sys.boot_completed=1` | 50.10 s | 50.28 s | 内核 |

主机采样以命令 ACK 和 ADB 样本为准。内核时间用 CDC 行前的时间戳。两时钟基差约 14.6 秒，包含固件、内核计时开始前和主机采样开销，当前没有普通启动的固件分段。按当前路径，百倍目标相当于 0.65 秒，现有内核前的一段就比它长。本工程评估可实测的整段收益，保留固件安全流程。新旧结果应在同机、同版载荷、同初始数据状态下比较，首次初始化单列。 [同一采集器解析方式](../../tools/ack-workflow/summarize-boot-run.py)

## 移除 DSI 固定延时的实机对照

277/278 在 274/275 的 96 MiB 启动镜像中只删除 `tb371fc_dsi_delay_ms=8000`，回读确认 `64..575` 主命令行区域以外全部字节一致。四轮使用同一份 274 DTBO、同机 A 槽和同一组 UFS 系统卷，每次使用新建的临时数据。主机计时从同一阶段开始。

| 检查点 | 274 / 275（有延时） | 277 / 278（无延时） |
| --- | --- | --- |
| 开始刷 `boot_a` 到 Android 完成 | 67.72 / 67.78 s | 63.49 / 65.91 s |
| `fastboot reboot` 应答到 Android 完成 | 64.64 / 64.91 s | 60.50 / 62.88 s |
| 内核计时到 Android 完成 | 50.10 / 50.28 s | 45.94 / 48.34 s |
| Android 第一阶段 init | 9.71 / 9.64 s | 6.10 / 6.08 s |
| 内核至双 DSI 绑定 | 8.93 / 8.93 s | 5.69 / 5.66 s |
| 内核至面板 ready | 9.70 / 9.64 s | 6.10 / 6.08 s |

重新启动到 `sys.boot_completed=1` 的两轮均值从 64.78 降至 61.69 秒，减少 3.09 秒，约 4.8%。旧闸门设为 8 秒，无闸门时 Wi-Fi 与面板模块装载仍在第一阶段的串行路径上。两轮记录不同的 boot ID、连接中的内屏、60/120 Hz 模式、`panel0-backlight`、NVT 触控设备和 LineageOS 设置向导。ADB 请求回 Fastboot，随后原厂 `boot_a`、`dtbo_a` 和同机 TWRP `recovery_a` 均通过读回。物理屏、手势、联网、持续稳定性和持久加密待各自验收。

277/278 共用的候选文件为 `D:/capture/test-277-ordinary-no-dsi-delay/test-277-normal-no-dsi-delay.img`，SHA-256 `36a4a8ac6adf77a2beaf16e58971b5ed1575501a9ec104ad2d1d76104cbf9e04`。原始主机与 CDC 日志分别留在 `D:/capture/test-277-ordinary-no-dsi-delay`、`D:/capture/test-278-ordinary-no-dsi-delay-repeat`。上表的刷写起点在 `boot_a`，刷前 DTBO 准备、进入 Fastboot、测试后的回退，以及首次安装镜像各有单独成本。

### 279/280 的早期 USB 调整

在 277 基础上只改 initramfs 的 `init`，将等待主机配置、导出 pstore 和读取 CDC 移入后台。保留 USB gadget 供 Android 认证 ADB 重用。编包后回读 `init`，独立执行仓库脚本复现同一文件。主机开始刷 `boot_a` 至开机完成为 **61.53 秒**，重启应答后 **58.63 秒**，内核 uptime **44.01 秒**。Android 第一阶段从约 6.10 秒提前到 **4.06 秒**，两路 DSI 在 **3.631 秒**绑定，认证 ADB 在重启应答后 **42.52 秒**出现。系统从机内 UFS 读 system 和 vendor，ADB 取到设置向导截图。同机回 TWRP 并读回原厂三分区。实验仍连接 USB，拔线冷启动、休眠和持续运行待验收。

279 镜像为 `D:/capture/test-279-cdc-independent/test-279-normal-cdc-independent.img`，SHA-256 `ab9ad7dae2334ffa7ca561ed5af1e1241c7d63f2b016ffb0f5a2c1fca458908f`。使用同一输入和现有 cpio 重包脚本构建。 [早期 init 修改](../../tools/ack-workflow/nonblocking-cdc-init.py) · [现有 cpio 重包](../../tools/ack-workflow/repack-initramfs.py)

280 让第一阶段只准备 gadget，把绑定留给 Android FunctionFS。用 Android 启动后读出的内核日志和主机 USB 事件对照。内核约 **4.03 秒**开始 Android init，**4.11 秒**挂载 UFS 上的 system/vendor。主机从重启应答起 **39.09 秒**才看到调试 USB（`1d6b:0106`），全程没有早期 `1d6b:0104`。随后认证 ADB 可用、启动动画停止、设置向导出现、两路 DSI 与 60/120 Hz 模式仍在。**58.71 秒**完成开机，从开始刷 `boot_a` 算 **61.58 秒**。证明 Android 启动可以越过早期 CDC 未绑定的场景，完全断开 USB 的冷启动仍待实测。

280 镜像为 `D:/capture/test-280-no-early-usb-bind/test-280-normal-no-early-usb.img`，SHA-256 `6c3c211f85377f0e595395733de816334de46592aec1be29091b1fc8051ce8ea`。仓库 `--bind-in-android` 生成的 init 与该样本仅在一条日志文本上有差异，明确写出 gadget 此时只完成准备。279/280 的均值为 58.67 秒，较 274/275 的 64.78 秒降低约 **9.4%**。 [六轮实机采样](../../evidence/android/ufs-native-boot-timing-274-280.json)

### 写入和实际 USB 链路

280 轮 `boot_a` 为 96 MiB，原厂 bootloader Fastboot 日志记录发送 2.492 秒、写入 0.303 秒、命令总计 2.812 秒。以主机 USBHUB3 枚举记录中的设备句柄关联同轮 UCX 日志，`18d1:d00d` 在写入前后的 `DeviceSpeed` 均为 2，即 USB 2.0 High-Speed。传输约 38.5 MiB/s。证据为 `normal-0/events.jsonl` 和 `normal-0/usb.etl`，两者位于 280 本机目录。完整 ROM 未使用该 Fastboot 流程计时。 [Windows USB 速度枚举](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbspec/ne-usbspec-_usb_device_speed)

此前 192 用 TWRP ADB 安装到 A 槽，1,735,544,832 字节的 system 发送花 53.686 秒，541,409,280 字节的 vendor 发送花 16.301 秒，共约 70 秒传输。分区写入、重启、摘要校验和回读另计。原始记录为 `D:/capture/test-192-los23-native-ufs-boot` 下的 `system-transfer.log`、`vendor-transfer.log`、`install-system.log`、`install-vendor.log`。

ColorOS 16 / KB53 同机参考包位于 `D:/TB371FC-release/TB371FC_USB_DP_PS5169_Fix_20261129.zip`，SHA-256 `c1788eea6f1a2ecb8a0895ed2f944d480530095508c68c211289a9700f0956fd`，包内五项清单全部通过。原修复提交 `79d300d` 加入 PS5169 重驱动和旧 4.19 内核 QMP 参数。同期 `ec23c8b` 改进了 Windows ADB 断线重试。两项作用阶段各自为内核 USB 数据链路和主机 ADB 传输。Fastboot 在原厂 ABL 阶段走固件自己的 USB 实现。旧包可用于核对板级连接和驱动参数，实际能否提高 ACK 的长包速率需另行实测。

277/279 实机 FDT 上 `pinctrl@f100000` 的保留范围读回 `1c 4`，`wakeup-parent=0x76` 指向 `interrupt-controller@b220000` 的 SM8250 PDC；`ramoops@9e400000` 仍存在。旧内核预设的 `cpufreq.off=1`、`cpuidle.off=1` 也还在，后续解除时应分别重测丢核、长时间 CPU 负载、显示与休眠；本轮收益来自初始化顺序。

## 按风险与证据决定动作

| 项目 | 当前证据 | 工程动作与验收 |
| --- | --- | --- |
| 启动设备树 | ACK 基础树没有原厂 overlay 全套符号。普通模式还会以所选覆盖层的 `compatible` 为根匹配字段。短返回和槽重试数可出现在已经执行内核的轮次。 | 固定源码化、与板型绑定的覆盖层和基础树配对。构建时核对外部符号、板号、表容量和 boot v2 边界，实机读回最终 FDT 的板型、RAM、PDC 和 DSI 路径。匹配失败时保留原 TWRP 救援。 |
| DSI 探测 | 277/278 去掉固定等待后均完成开机。历史延时实现使用全局设备指针和单个延迟工作，最后一次探测可覆盖第一个控制器。此前 SurfaceFlinger 比显示就绪更早启动曾循环崩溃。 | 普通启动使用无延时配置。清理源码时保留两路 DSI 各自的供应者依赖、probe defer 与失败诊断。检查无可用背光、缺一路 PHY、早期触控固件和双屏拼接。 [旧延时实现](../../tools/ack-workflow/p105-pmfix.sh) · [历史 SurfaceFlinger 现场](BOOT-AND-USB-NATIVE-PLAN.md#177--提前显示探测) |
| 早期 USB 依赖 | 277 使用内部 UFS，但 initramfs 最长等待 35 秒让 CDC 进入 `configured`，失败就请求回 Fastboot。Android 认证 ADB 的测试配置仍引用第一阶段创建的同一个 gadget。 | 先将早期采集移出关键路径，保留当前 gadget 对认证 ADB 的接口。正式启动应在没有 USB 主机或 UDC 失败时继续，Android 从自己的 USB 配置按需启动 ADB。拔线冷启动、晚插、反复插拔与授权状态需要单独验收。 |
| 原厂 SPU 启动顺序 | 四轮在 `post-fs` 同步等 `/mnt/vendor/spunvm` 约 5 秒，随后脚本会尝试启动 `vendor.spdaemon` 和 `vendor.sec_nvm`。原厂 vendor 在 `init.target.rc` 的 `fs`、`init.qcom.rc` 的 `boot` 创建目录。277 运行时以 `tb371fc` 查找对应的设备 init 文件，两条 import 均缺失。 | 先核实两个服务实际依赖的 secure-processor 设备、卷挂载及使用者，再按实际就绪事件启动。目录存在单独作为路径证据，不作为安全存储已就绪的判据。 |
| Wi-Fi 与其余硬件初始化 | 首阶段同步装载模块和等待 PHY，当前约 5.6 秒才达到 PHY 就绪。Android 设置向导可以在无线可用之前运行。 | 比较第一阶段将固件和模块交给可观测的异步路径。依赖 vendor 挂载的加载器应在挂载完成后使用标准固件路径。仍要验证联网、唤醒和重连，并用实测确认是否真离开启动关键路径。 |
| 首启与普通重启 | 274/275 每轮都重建 1 GiB F2FS 数据卷，随后重新准备 APEX 和用户 0。当前计时不能代表实体数据的后续启动。 | 一次性初始化与普通启动使用各自的配置。普通启动的 `/data` 行省去 `formattable`，保留加密校验与挂载错误。用不同 boot ID 验证同一卷、同一用户 PIN 和 CE/DE 文件。常规 APEX 与 dexopt 只优化被实测标在关键路径上的项目。 |
| 存储回退 | 有效的实体 `userdata` 约 104.47 GiB。Linux 对父整盘设只读会影响其所有子分区。ADB 读盘出现断流时，合格的备份需要完整长度及源端、主机双哈希。 | 仅允许两个核实名字和容量的目标分区参与持久数据试验。确保其他分区只读、整盘原始设备权限受限。回退从独立 TWRP 验证，启动链和数据备份单独记录。 |
| Android 组件与 SELinux | 当前 GSI 会同步执行 `tb371fc-autoconfig`，并观测到 overlay 上脚本的 `unlabeled` AVC、旧图形外围服务崩溃和软件安全 HAL 类型不匹配。 | 将对应 HAL、fstab、ueventd、init、VINTF 和 file contexts 通过正式设备产品配置一起构建。每项移除须有依赖清点和实机验收。诊断 fixture、测试属性和 RAM overlay 与发布产物分开。保留 enforcing 的启动、休眠和加密验收。 [2026-12-05 SELinux 证据](../../evidence/android/ufs-native-258-autostart.md) |
| 背光身份和脚本失败 | 275 内核背光有读数，但 Android `autoconfig` 用 `5-0011` 找设备，`apply` 和 `verify` 都因 Lights 返回 1，分别占用 init 的同步操作约 1.12 秒和 0.72 秒。227 R4 已发现另一已验证组合直接提供 `panel0-backlight`，228 也验证过 ueventd 权限。 | 先在普通启动检查稳定节点名、实际板级驱动与权限。如果已具备，沿用 228 的控制路径，实测来自 Android 的写入，再移除过时的 bind 和轮询。 [227–228 背光实证](../../evidence/android/ufs-native-227-r4-lights-eacces.txt) · [现有 Lights 权限配置](../../tools/ack-workflow/ueventd.tb371fc-lights.rc) |
| 启动和回退的状态机 | 275 收到 Fastboot 报错却已进入同机 TWRP。单靠退出码导致外层错过模式切换。 | 写入命令须确认成功。重启操作以定向身份与实际模式枚举判定，完成恢复则验证三个分区读回哈希。一次 Fastboot 会话恢复所需启动分区，最后统一进 TWRP 取证。 |
| 镜像身份、槽位与快照 | 实机使用 4 KiB 页和 96 MiB 的 A 槽启动分区。诊断流程观察到了普通启动重试计数改变。原厂 ABL 的实际 overlay 行为有本机证据，公开 fork 只能说明参考流程。 | 失败时保留设备序列、模式、槽位、容量及重试数，用实测成功的 A 槽回退。构建产物校验 header、gzip Image、DTB 和同构建模块。量产需用匹配的 Android Boot Control 验证标记成功、快照和 OTA 生命周期，避免以强制反复切槽作为启动流程。 |
| 命令行与安全状态 | 274 运行时读到诊断和 ABL 同时提供 `androidboot.slot_suffix`、`androidboot.fstab_suffix`、`androidboot.boot_devices` 等字段。`verifiedbootstate=orange` 对应本实验的解锁设备。 | 在正式依赖这些字段前，跟踪 init 从 cmdline、DT 与 bootconfig 取值的来源和优先级，消除重复配置。单独核对 AVB、dm-verity、引导状态和失败恢复，存储格式化与安全状态验收独立执行。 |
| 指标和观测偏差 | 主机应答、USB 枚举、内核 uptime 以及 `boot_completed` 取样使用不同起点。录像记录过画面异常时，内核和 Android 状态仍可能显示设备在线。 | 同一次实验留原始日志、设备 boot ID 和时间基准。截图、KMS 状态和实屏分别取证。记录首次启动、普通重启、多轮回归及开始可交互时间，功能验证报告单列采样间隔和缺失值。 |
| 无人值守与硬件 | 熄屏后曾遇到 USB 断开和唤醒触控错误。PC 端拔插可改变枚举，可能掩盖设备仍在跑或已复位两种情况。 | 同一轮同时记录 CDC、USB 事件及 Android 认证 ADB。把完全冷启动、暖重启、反复熄屏唤醒、物理画面、触控和联网分开验收。量产候选使用 Android 原生 watchdog 与板级驱动，移除调试返回计时前先验证回退。 |

同机实体 `userdata` 与 `metadata` 已做全卷备份，并通过设备源端与主机的 SHA-256 校验。实体持久化仍使用独立候选，防止把首启格式化、APEX 解压和启动时序放进同一次对照。性能门槛同时测启动完成、第一帧和第一次可操作时间。正式镜像还需通过无 USB 冷启动、持久加密、enforcing 和完整回退。

## 正式启动的验收条件

1. 用同一镜像从关机和已运行 Android 分别启动，TF 卡与电脑均断开。事后从 Android 启动日志核对 boot ID、UFS 挂载、第一次可用界面、启动完成、休眠唤醒及异常复位原因。插回电脑验证认证 ADB 和回退。
2. 首次初始化和已有数据的正常启动分别计时。正常启动遇到坏密钥、卷损坏、原厂数据格式或空间耗尽，要在原位置返回可诊断错误。测试 128 GB 与其他容量时按 GPT 标签和精确分区身份核对，容量校验由对应设备的可信清单提供。验证重启和错误恢复后同一 PIN 可解锁、CE 和 DE 文件哈希一致。
3. 整理成板级内核、DT 和 Android 产品配置三部分。诊断版单独保留早期 CDC、临时存储、返回看门狗和工程启动标记。正式版用 Android 的挂载、USB、Boot Control 与 watchdog 生命周期，并验收安全策略从启动起为 enforcing。
4. 每个性能修订记录前后完整启动样本、观测误差、写入时间和回退。用同一显示模式验证两半屏、第一次交互、背光真实读数与触控，保留 UFS、内存、充电和联网的回归检查。测试的入口、料件、固件版本和分区哈希与数据卷状态一起记录。
