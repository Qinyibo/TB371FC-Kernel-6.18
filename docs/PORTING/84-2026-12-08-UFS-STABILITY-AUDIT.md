# TB371FC 原生 UFS 稳定性审计

## 当前设备与发布状态

2026-12-08 23:04 起（北京时间），通过 USB ADB 只读检查 `device-01`。A 槽运行 ACK 6.18.65 诊断候选 #15，`sys.boot_completed=1`，Android 和 ADB 均已正常上线。Boot Control HIDL 1.1 报告当前槽为 0、可启动，成功标记为 `0`（`bootctl` 退出码 70）。此前普通重启耗尽重试次数后落入 fastboot 的事件属于历史记录，详见[报告 82](82-2026-12-08-VENUS-DMAHEAP-PERSISTENCE.md)。

本次日志包含 `update_verifier: Booting slot 0 failed`，随后正常退出。AOSP 源码的这条日志对应 HAL 查询未返回有效值，且该分支跳过标记流程。当前 Android 已启动后，`bootctl` 能查询并返回明确的 false。证据指向开机早期查询失败，仍需核对实机的 verifier 版本及厂商 HAL 的返回和存储访问才能确认根因。[AOSP update_verifier](https://android.googlesource.com/platform/bootable/recovery/%2B/master/update_verifier/update_verifier.cpp#334) · [AOSP A/B 状态机](https://source.android.com/docs/core/ota/ab/ab_implement#implement_the_boot_control_hal)

- 实机状态为 `PARTIAL`，本轮验证范围为 Android 在线、槽位和当前 Boot HAL 状态。本轮没有重启或写入设备。实机镜像身份沿用报告 82 回读，`boot_a` 整分区 SHA-256 为 `a6608c69be746796b409a916253f4fee085d5b7bd0d9984253ed67db6baa0ae1`，`super-dmaheap.img` SHA-256 为 `99f1f99f23e138a07b887ca3a99bdb06ab51b60a5e6ce2e49bcba489177625b8`。
- 工作区基线为 `a9f1ea5ec514302c6e269c4d34853a6363240cc9`。设备内核公共源码基线为 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`，另含移植补丁。工具链 Clang r596125，有效配置与诊断补丁见[12 月 8 日交接](../../HANDOFF-2026-12-08-VENUS-DMAHEAP.md)。早期远端研究分支 `exp/native-display-6.18` 位于 `9ae8564d2bb961dc32ed95da5c4d776c1bf8749f`。

脱敏摘录如下，时间字段以本机采集日期归档。

```text
getprop ro.boot.slot_suffix -> _a
getprop sys.boot_completed -> 1
uname -r -> 6.18.65-tb371fc-android16-firststage+
bootctl hal-info -> HAL Version: android.hardware.boot@1.1::IBootControl
bootctl get-current-slot -> 0
bootctl is-slot-bootable 0 -> 1
bootctl is-slot-marked-successful 0 -> 0 (exit 70)
getprop init.svc.update_verifier -> stopped
getprop init.svc.update_engine -> running
update_verifier: AIDL IBootControl not available, falling back to HIDL.
update_verifier: Using HIDL version 1.1 of IBootControl
update_verifier: Booting slot 0 failed
update_verifier: Leaving update_verifier.
```

## 本轮已修复并验证

[本地 super 工具](../../scripts/los23/host/make_super_and_vbmeta.py)用有界缓冲搜索相同长度的 fstab 字符串，支持跨读取边界以及已修补输入。原地模式只写这一处。工具拒绝镜像别名、重复标记、空镜像、未对齐镜像、误传稀疏输入，以及超出分区或 A 槽组容量的布局。稀疏输出用同一份 chunk 列表生成头和数据，每个输出文件在写完关闭后再替换。调用方应为每次构建使用独立输出目录，并在全部输出成功后再发布哈希清单。原地修改仍由调用方对工作副本发起。

[云端打包](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)原先在默认启用指纹、但任一关键文件缺失时进入关闭分支，可能生成缺少指纹服务的镜像。现在在产生构建输出前报出缺失载荷。显式禁用和仅构建 boot 的配置继续可用。每次生成独立 run 目录，避免同秒运行复用目录。共享的内核编译树和载荷仍应在构建期间保持一致。云端整包尚未验证。

性能数据来自相同主机上的单次顺序对比，输入是 2,685,145,088 字节的 system 与 512,528,384 字节的 vendor。测量使用独立 Python 进程的单调时钟与峰值 RSS。计时不含 APFS 克隆工作副本、比对或哈希。缓存状态会影响耗时。

| 范围 | 原耗时 | 新耗时 | 原峰值 RSS | 新峰值 RSS |
| --- | ---: | ---: | ---: | ---: |
| 原地 fstab 修补 | 7.538 s | 2.089 s | 4323.29 MiB | 13.47 MiB |
| 输出 sparse super | 7.896 s | 5.284 s | 139.68 MiB | 14.10 MiB |

原地修补快约 3.6 倍，峰值进程内存约为原来的 1/321。稀疏输出快约 1.5 倍。计时范围在主机，内核运行性能没有测量。两份生成的 super 逐字节一致，均为 3,198,722,700 字节，SHA-256 与报告 82 实测镜像一致。镜像、回读和临时工作副本保留在本机。

复现时可从交接记录定位已修补 system 和 vendor。在 system 的独立工作副本中将唯一的新字符串替换回旧字符串，再比较两个版本的原地修补。以相同修补结果为输入生成 super 后用 `cmp` 检查一致性。边界测试入口如下。

```sh
python3 -B scripts/los23/host/test_make_super_and_vbmeta.py
python3 -B scripts/los23/native/test-fingerprint-readiness.py
bash -n scripts/los23/native/pack-ack618-ufs-cloud.sh
bash scripts/los23/native/pack-ack618-ufs-cloud.sh --check-config
```

## 稳定版技术路线

沿用普通 `boot_a` 与原生 UFS。发布单元应是固定哈希的 boot、dtbo、system/vendor、模块及固件来源清单。保留一份按镜像归档的已验收组合和恢复记录，候选独立产出。将临时诊断补丁移出发布组合前，用同一有效配置构建内核和全部模块，核对 `Module.symvers`、vermagic、符号 CRC、DTB 和 VINTF。现有诊断记录曾证实仅替换媒体模块会出现符号 CRC 不兼容。[报告 81](81-2026-12-08-VENUS-TRACE-MODULE-ABI-BLOCK.md) · [云机迁移状态](83-2026-12-08-VENUS-CLOUD-MIGRATION.md)

| 优先级与范围 | 已有证据 | 发布前的关键边界 |
| --- | --- | --- |
| P0 · 启动与持久化 | 当前 Android 正常运行，槽位成功标记缺失。历史有重试耗尽事件。 | 匹配实际 Boot HAL 和 verifier，区分早期 HAL 存储访问失败与服务时序。修复后验证冷启、正常重启、成功标记在后续启动持续有效，以及已有 userdata 的 F2FS/FBE 与 PIN。 |
| P0 · 打包可复现性 | super 与报告 82 实测镜像同哈希。原云机局部重打包已通过，完整 Soong 重编尚待复验。 | 固定 `latest` 下的 DTB 等输入、配置和补丁顺序。相同输入复编并比对产物。明确哪些可选载荷属于发布硬件配置，要求启用但缺件的构建直接报错。从共享构建树隔离同时运行的编译。 |
| P0 · 解锁与认证 | Goodix 已有录入、解锁、持久化证据。默认打包缺关键文件曾走关闭路径。 | 认证、Keymaster 与 Gatekeeper 一起验收。验证 PIN、已有指纹模板、QSEE 就绪和冷启后重新录入。检查现有调试权限、SELinux 状态和 AVB 发布策略。 |
| P1 · 媒体与摄像头 | 默认硬解 AVC 和低分辨率 HEVC 已有完整帧和 EOS。4K HEVC 有停滞或少帧，屏幕画面待验收。双摄历史录像使用软件 AVC encoder。 | 对照捕获队列、Codec2 work ID 和真实 Surface 输出。覆盖冷、热、并发播放以及 EOS、flush、切源。验收前将 4K 稳定性与硬件编码标为待验证。 |
| P1 · 电源、USB 和显示 | 有线 ADB、OTG、PD/PPS 回退和 144 Hz 多层合成已有实机证据。CPU idle 与整机 s2idle 各有独立验收边界。 | 验证 USB 角色切换、热插拔、拔线睡眠和唤醒、充电限流与温升、144 Hz 合成和息屏联动。DP、磁吸笔充电、PPS 峰值继续保留缺少终端实测的状态。 |
| P1 · 其余外设 | 41 项传感器与旋转、POGO、AP500U、四扬声器、主麦、蓝牙/Type-C 音频、Wi-Fi、RTC 与按键已有历史镜像实测。 | 用同一发布候选复验受修改的功能以及共享 DSP、供电或 HAL 的交互。记录连续使用、切换和恢复结果，逐项关联证据和镜像 SHA。 |

简化顺序从实机基线向外推进。先锁定复现输入和功能依赖，再按设备树、模块、init/HAL 职责拆出打包段落，逐段做等价产物或受影响功能比对。诊断与历史补丁保留可追溯性。当前工程没有测得可安全删除一半代码的范围，也没有设备端 100 倍性能基准。稳定版判定取决于同一候选的实机验收。
