# 276 · 机内 UFS 持久加密验证

同机 <DEVICE-SERIAL>、A 槽、原厂 R108 ABL 和未修改的 TWRP。276 沿用 273 的 ACK 6.18.65 Image、板端模块、早期 CDC 和 274 的设备树覆盖。从 bootloader Fastboot 写入候选 `boot_a` 后普通重启。Android 16 / LineageOS 23 从 UFS 读取 system 和 vendor。两种候选均保留 RAM misc/PDB 诊断配置及 Permissive。

| 候选 | 本机镜像 | SHA-256 | 行为 |
|---|---|---|---|
| Initialize | `D:/capture/test-276-persistent-storage-preflight/initialize/test-276-initialize.img` | `6fa8940f869f2f9bae6b05277b2bc82a615cd20ca8f94b7029d7598d663cbf0c` | 首次软件 FBE 初始化，允许 vold 初始化空白卷 |
| Normal | `D:/capture/test-276-persistent-storage-preflight/normal/test-276-normal.img` | `bb415b608f478d9fbb6581c76ebe906f7eb88e9b87293b3eeee269971942394b` | 沿用既有加密卷，fstab 的数据行无 `formattable` |

## 写前核验与构建

独立 TWRP 完整备份 `userdata`（112,170,184,704 字节）和 `metadata`（16,777,216 字节），主机副本与设备源全量摘要一致，保存在本机私有回退目录。初始化脚本重新核对序列号、分区名、容量、未挂载、无 holder、已备份的头部摘要，以及 ACK 测试密钥目录尚不存在。仅对已授权的 `userdata` 将首 8 KiB 置零并读回，令 Android 的空盘判定触发 vold 在加密映射上建立 F2FS。物理 `metadata` 保留现有 ext4 并在独立的 `/metadata/vold/tb371fc/metadata_encryption` 路径创建测试密钥。恢复旧 ColorOS 数据须从同一私有快照成对恢复两卷。 [AOSP 空盘检查](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/libcutils/partition_utils.cpp) · [AOSP fs_mgr](https://raw.githubusercontent.com/aosp-mirror/platform_system_core/android-16.0.0_r1/fs_mgr/fs_mgr.cpp)

`android-guard.c` 的 `prepare-persistent` 在第一阶段验证两分区身份与容量，然后保护其余 UFS 节点。实机报告六个 LUN、97 个节点、94 个只读，允许 `sda11`、`sda15`，以及两者共同的父盘 `sda` 保持可写。Linux 的父盘只读标志会影响子分区，因此此模式适用于已授权的测试镜像。生产版仍需验证设备策略对父盘原始节点的访问限制。构建使用 WSL AArch64 GCC 的 `-static -DTB371FC_RETURN_AT=420 -O2 -Wall -Wextra -Werror`，包装入口为本机 `build-276.sh`，两份镜像均回读验证 boot v2、内核、DTB、cpio 以及 vendor overlay。两个 fstab 的 `/data` 参数只差 `formattable`。

## 实机

- 初次启动的内核 9.766 秒挂载实体 `sda11`，16.375 秒调用 vold 的 `encryptFstab`，16.920 秒 F2FS 格式化完成，16.981 秒挂载 `dm-49`，sysfs 确认底层为 `sda15`。`init_user0` 返回 0，56.32 秒取得 `sys.boot_completed=1`。已同步写入 CE 和 DE 测试文件。
- Normal 通过 `mountFstab` 打开同一加密卷，16.401 秒挂载 `dm-49`，36.64 秒读到 `sys.boot_completed=1`。boot ID 改变，CE 和 DE 文件的摘要都和初始化轮一致。通过 `FS_IOC_GET_ENCRYPTION_POLICY_EX` 确认两目录使用 fscrypt v2、AES-256-XTS 数据、AES-256-CTS 文件名、flags `0x2` 及各自独立的密钥标识。已登记专用测试 PIN，记录不含凭据和密钥。
- 同一个 Normal 镜像再次以新的 boot ID 启动，37.23 秒读到 `sys.boot_completed=1`。PIN 验证前，DE 文件摘要正确而 CE 文件不可读。通过 Android `locksettings verify` 验证登记的 PIN 后，CE 变为可用，两份摘要均与初次写入一致。这轮通过已认证 ADB 驱动 Android 的正式凭据接口，触屏输入 PIN 和 Keystore 应用级持久性尚待单独验收。

| 启动阶段 | 重启应答到完成 | 开始刷 `boot_a` 到完成 |
|---|---:|---:|
| 初始化新卷 | 70.87 s | 73.85 s |
| 已有持久卷 | 51.28 s | 54.17 s |
| 已有持久卷，带 PIN | 51.76 s | 54.64 s |

后两行是系统完成启动事件，带 PIN 的一轮解锁在该事件之后。此轮同时从临时数据切至真实卷，并跨越数据初次初始化阶段，不能以其计时和 280 直接归因某项单独优化。完整 CDC、主机 ETW、认证 ADB 和凭据实测输出保存在三个候选目录。

三轮结束均通过 Android ADB 回同机 bootloader，恢复并从独立 TWRP 读回原始 `boot_a`、`dtbo_a`、`recovery_a` 的摘要。平板停留在 TWRP，UFS 上保留新建的加密测试卷供下一轮复用，旧两卷的回退副本仍在私有目录。

## 281 · 持久加密与快速启动合并

281 将 276 normal 的持久数据 initramfs 与 277 的无 DSI 延时命令行组合，并使用 280 的 Android FunctionFS 延迟绑定方式。离线比对两份输入的 Image/DTB，并读回保留的实体 fstab、存储 guard 和 vendor 配置。镜像 `D:/capture/test-281-native-fast-persistent/test-281-native-fast-persistent.img` 的 SHA-256 为 `ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112`。

实机从内核计时 4.008 秒进入 Android init，4.069 秒挂载实体 metadata，10.822 秒挂载既有加密 F2FS，32.91 秒读取 `sys.boot_completed=1`。Fastboot 重启应答到启动完成为 **47.42 秒**，从开始刷 `boot_a` 计 **50.34 秒**。通过认证 ADB 再次验证同一个 PIN，CE 在验证前不可读，在验证后可读，CE 和 DE 两份摘要均与 276 初始化轮匹配。此组合同一镜像目前实测一轮。

主机 ETW 仅记录 31.67 秒出现 Android 复合 USB 的 `1d6b:0106`。结束时认证 ADB 请求回 Fastboot，原 TWRP 读回三个启动相关分区的摘要均匹配原备份。

## 281 第二轮 · 同镜像复现

2026-12-05，北京时间。以同一候选镜像和既有机内加密卷再次启动，不格式化。Fastboot 重启应答到认证 ADB 首次采到 boot_completed=1 为 **45.54 秒**（首轮 47.42 秒），内核 uptime 31.03 秒。这是重复性确认，不用于归因两轮之间的时差。新 boot ID 下，PIN 前 CE 不可读，验证后可读，CE/DE 两份摘要与首轮吻合。

USB ETW 在同一端口记录 31.62 秒出现 Android 的 1d6b:0106，未观察到 1d6b:0104 的早期枚举；63.76 秒见 Fastboot。之后恢复原 boot_a、dtbo_a，保留原 recovery_a，在原 TWRP 独立读回三项 SHA-256 全部吻合。采集路径：D:/capture/test-281-native-fast-persistent/dot-repeat-2/。

截图、DRM connected、60/120 Hz 模式及触控设备枚举通过。尚未验收物理触控、实际 120 Hz 输出、拔线冷启动或 SELinux enforcing。该轮为 Permissive；日志重现 poweropt-service 的标签或域转换告警，应与 AIDL 安全 HAL 和 GSI 策略合并问题分开定位。
