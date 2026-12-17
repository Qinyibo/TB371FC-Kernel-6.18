# 258 · 自动完成框架启动

2026-12-05，北京时间。TB371FC <DEVICE-SERIAL>，解锁 A 槽。从 257 保留 ACK Image、DTB、命令行和全部硬件修复。只替换 initramfs 中的只读 vendor 叠加镜像，包含原有 fstab、ueventd 和修正后的临时 PDB 初始化脚本。

| 本机产物 | 字节 | SHA-256 |
| --- | ---: | --- |
| `D:/capture/test-258-ufs-bundle-autostart/test-258.img` | 26,955,776 | `f46fdbecceac3690c840d2b818047aa74673d561a5dd08771933e0ef78f5b244` |
| `vendor-overlay.erofs` | 53,248 | `6f8ed7062e77fc95c5485d1ea2e4a1ccf6f742977573f74fa27517fdd3b49b49` |

使用已验证的原 vendor 备份和 228 的 donor，运行 `tools/ack-workflow/build-vendor-ram-layer.sh`，同时传 `--native-misc --pdb-path-perms`。叠加结果逐项校验 2,792 个文件条目、权限、属主和扩展属性。镜像回读检查了 boot v2、Image、DTB、命令行、initramfs 路径和节点属性。打包脚本和原始校验在本机产物目录。

设备从 `recovery_a` 直启 ACK，从机内 UFS 读取 system/vendor。PDB 脚本先确认使用 RAM 数据测试卷，再核对临时 loop 设备和两级目录。27.04 秒初始化成功，29.52 秒再次确认 fixture。认证 ADB 读到目录均为 `0710 root:system`，脚本哈希 `4b99809086cf2ad2f8368262fdc3326e5c4cea847973bd78809086c3c521471b`。仅观察的主机采集器记录同次启动，无现场补权限。49.11 秒内核日志采样中 `sys.boot_completed=1`、启动动画已停止。54.75 秒认证 ADB 独立确认 `boot_completed=1`、`system_server` PID 1355、`MemTotal=7646540 kB`。这轮使用全新临时数据，设置向导完成及 Wi-Fi 联通证据见 257。

## 剩余问题

- 111.10 秒进入熄屏流程，触控 suspend 打印结束。111.31 秒两路 DSI、KMS 和 atomic 快照完成，最后 CDC 输出在 111.60 秒。110.11 秒最后一份 ADB 样本之后，主机于北京时间 01:37:02 记录传输不可用。两路观测在相近窗口消失。171 的实机曾在同类窗口之后确认进入并退出 s2idle，唤醒后触控返回 `-EPERM`。258 尚未取得 s2idle 进入、退出或触控恢复结果。[171 RTC 与恢复记录](../../docs/PORTING/TEST-160-ACK-RTC-ALARM.md#171-真机)
- USBHUB3 在北京时间 01:36:56.466 记录同一个 USB 端口的 `1d6b:0106` 从 `PortStatus=0x0503` 变为 `0x0100`，`PortChange=1`。约 10 ms 后串口读取失败。Windows 观察到的是 USB 设备断开，目标系统在断开之后是否仍在运行尚未知。
- 到主机 520 秒观察期限，均未发现同机 Fastboot。01:43:40 复查 ADB、Fastboot 和串口仍未枚举，回退脚本在设备身份检查处停止。用户随后重新插拔 USB，Fastboot 再次枚举。已恢复原 TWRP，完整回读的 `boot_a` 和 `recovery_a` SHA-256 均匹配测试前摘要，TWRP 读到电量 63%。需人工重新枚举，不能把这段过程计作自动回退。拔插之前何时进入 Fastboot 未知。
- 运行 SELinux 为 Permissive。抓到 `hal_keymaster_default` 向 AIDL KeyMint、SecureClock、SharedSecret 和 RemotelyProvisionedComponent 注册的拒绝，也抓到 Gatekeeper SharedSecret 注册拒绝。实际 Android vendor CIL 仅将软件 KeyMint 所在域加入旧 `hal_keymaster_server`。系统的 AIDL KeyMint 服务注册规则要求 `hal_keymint_server`。当前未修改或加载策略，也未改变实体 UFS 数据关系。
- 从同次启动抽取 system、system_ext、product 和 vendor 四组 SELinux 文件。三组预编译配套标记与系统对应值相同。用现用 30.0 映射和版本 30 的二进制输出执行严格 CIL 检查，原始输入报告 1,617 个 neverallow 和 24 个 neverallowx 失败块。只读审查 `e3e34273fe9adc6a4ae0960f0231114f` 将主要冲突归于 `system_ext` 的 `phhsu_daemon` 广泛授权，另保留独立的跨分区规则冲突。运行时的 `policyvers=35` 是内核支持的策略版本上限，Android 仍是 SDK 36。正式策略应先清除测试用的宽权限来源，再用 AIDL KeyMint 实际服务域与服务类型落位，结合精确复现编译和 enforcing 真机验收。 [Android 16 init 的策略加载顺序](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/init/selinux.cpp)

## 259 · 普通启动入口对照

以同机 246 已验证可正常启动的 boot v2 为外壳，保留原厂三个 DTB、ramdisk、命令行、版本、地址和 96 MiB 分区宽度。两份镜像各换入 240 已校准的 gzip ACK 内核，分别带 0 秒和 4 秒入口标记。解压后两份 Image 仍只差偏移 `0x25520c0` 的一个字节。重新计算内核长度及 boot v2 ID，解包回读确认除此之外头字段和其余载荷相同。相较 240 普通路径，本对照使用已获阳性结果的原厂 DTB、ramdisk 和其余镜像头参数。它用于观察是否进入 ACK 早期入口，不能作为 Android 启动镜像。[打包器](../../tools/ack-workflow/pack-stock-envelope-entry-control.py)

| 本机产物目录 `D:/capture/test-259-stock-envelope-entry/` | SHA-256 |
| --- | --- |
| `test-259-stock-envelope-0.img` | `b6e78de75d6ab0e7ab473e841f40468168b7b8cf0a2bc0feabd21043da482c19` |
| `test-259-stock-envelope-4.img` | `e0deb5d560477a3785599f78bd00e201b6aa85b697f3cac15bbfc4b6b3f55df7` |

| 入口标记 | USBHUB3 同口首次重新枚举 Fastboot | A 槽重试 | CDC / ADB |
| --- | ---: | --- | --- |
| 0 秒 | 117.932 秒 | 7 → 0，unbootable | 0 字节 / 无 |
| 4 秒 | 145.563 秒 | 7 → 0，unbootable | 0 字节 / 无 |

两轮均由 A 槽普通 `boot_a` 引导，`recovery_a` 保留原 TWRP。使用同一 USB 根集线器的端口 1、USBHUB3 事件 43 和 Fastboot 重启应答为时间基准。差值 **27.631 秒**，接近 7 × 4 秒。与同一标记此前在 240 的 recovery 路径测得 4.087 秒的对照相符。这是 ABL 从普通 `boot_a` 进入 ACK `primary_entry` 的时间证据。重试内部没有逐次 USB 日志，无法由总时间精确定位之后的重置位置。240 的普通入口使用其 ACK DTB、ramdisk 和命令行，两个标记约 15 秒返回、差 −0.064 秒。259 改用 246 的已验证组合，在普通入口建立了阳性对照。

两轮均用已校验的原厂备份恢复 `boot_a`。0 秒轮先尝试原 TWRP 读取候选，A 槽耗尽时 TWRP 未枚举。直接恢复原厂 `boot_a` 后，Fastboot 报 A 槽可启动、重试 7，B 槽三项状态一致。4 秒轮按相同方法直接恢复。每轮最终都从独立原 TWRP 回读两块启动分区，整块 SHA-256 均与原始基线一致。最终设备在原 TWRP、A 槽、电量 62%。详情见 `normal-0/restore-stock-a.log` 和 `normal-4/restore-stock-a.log`。

普通启动的下一项对照以 259 阳性外壳为基准，独立更换 DTB，保留原头字段、ramdisk 和已校准入口标记。需要区分 ABL 最终挑选的 DTB 是否告知了正确的 SoC、内存和启动参数，以及 ACK 在入口之后能否过到首个可观测阶段。正式启动应继续验收机内实际 Android、持久数据和 enforcing，而这两轮只证明入口执行。
