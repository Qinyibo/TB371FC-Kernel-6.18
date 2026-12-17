# 276 · 机内 UFS 持久加密验证

同机 HA1W0JA3、A 槽、原厂 R108 ABL 和未修改的 TWRP。276 沿用 273 的 ACK 6.18.65 Image、板端模块、早期 CDC 和 274 的设备树覆盖。从 bootloader Fastboot 写入候选 `boot_a` 后普通重启。Android 16 / LineageOS 23 从 UFS 读取 system 和 vendor。两种候选均保留 RAM misc/PDB 诊断配置及 Permissive。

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

## 281 第三轮 · 当前 SELinux 策略取证

本轮沿用 281 候选与实体加密测试卷，只改主机采集器，不改设备策略或数据。Fastboot 重启应答至认证 ADB 采到 boot_completed=1 为 47.28 秒（内核 uptime 32.75 秒）。通过认证 ADB 实测软件 KeyMint、SecureClock、SharedSecret 两实例、Gatekeeper、维护服务均注册；PIN 前后 CE 和 CE/DE 摘要复核通过。

真机取到 18 个可与 258 归档对应的策略文件，逐文件 SHA-256 完全一致；vendor 的 system、system_ext、product 三组预编译标记与对应分区匹配。内核导出的运行策略与 vendor 预编译文件大小同为 1,246,485 字节、哈希不同，不能仅以原始字节异同判定加载分支。运行内核导出头和 vendor 策略头均报告二进制策略 v30；sysfs policyvers=35 是内核支持上限。

运行是 Permissive。KeyMint 实际运行在 hal_keymaster_default；真机 AVC 显示该域向 IKeyMintDevice、SharedSecret 和 RKP 注册均被拒绝。Gatekeeper 的 SharedSecret 添加被拒绝，keystore 查找 SharedSecret、调用 Gatekeeper 的 Binder 也有拒绝。另观察到无域迁移的旧 poweropt-service；这应独立解决，不能用宽权限掩盖。对同批 CIL 的旧样本离线严格校验有 1,617 个 neverallow、24 个 neverallowx 失败块；仅移除调试域 146 条直接宽授权，仍剩 377 个 neverallow。没有把试验策略装上真机。

同一设备回 Fastboot、恢复原 boot_a 与 dtbo_a、进入独立原 TWRP。三个原分区 SHA-256 读回匹配。隐私受控原件、采集及分析在 D:/capture/test-281-native-fast-persistent/dot-policy-live-3/：live-policy-compare.json、live-security-evidence.txt、normal-0 USB/CDC、dtbo-transaction.log。下一步按匹配的 Android 产品源码收敛域和分区映射，运行严格构建后再单独验收 enforcing；拔线冷启动另立实测。

## 281 第四和第五轮 · 运行态、音频链路及亮度边界

第四轮同一镜像已用认证 ADB 复现启动，qcom_wdt 为 active，超时 30 秒；实际服务 watchdogd-gsi，不标记发布版看门狗验收。请求打开 Settings 返回 ok，但实际 resumed 是 SetupWizard，焦点仍在 NotificationShade，不能记作可交互设置界面通过。实体背光读数为 102/255。

Android AudioFlinger 与 AudioPolicy 存在，公布 Speaker 端口，但没有取得 ALSA 卡或 PCM 输出，也未做出声测试。281 真机 FDT 的 ADSP remoteproc 禁用，未见四颗 TFA 功放节点，而 test-246 原厂运行 FDT 在 I2C 0x884000 控制器下四个地址 0x34–0x37 启用。离线编译并合并 ADSP-only 对照，排序反编译只差该节点 status；没有打包或上机。281 嵌入配置将 Q6 PAS、APR、ALSA/ASoC 和 SM8250 声卡构建为模块，实际 ramdisk 清单里未见音频/ADSP 模块。匹配的对象缓存有 PAS/Q6/ APR/SM8250 模块文件；仍待验证完整依赖、版本/签名和实际固件路径。项目存档中 adsp.mdt 和 19 个段的 SHA-256 已全部校验。

第五轮重新进入同一 Android 候选。输出现有亮度读数，但往返探针未能确认全部门禁，未发送亮度调整，不标记通过。修正版只在归档样本上通过帮助文本和原值解析，尚未上机。第四、五轮均回原 TWRP，原 boot_a、dtbo_a 和 recovery_a SHA-256 读回一致。原始证据目录：D:/capture/test-281-native-fast-persistent/dot-runtime-smoke-4 和 dot-brightness-roundtrip-5。

## 281 音频专项 · PAS 驱动已加载，晚期固件读取仍报 ENOENT

281 实际使用的是 251 隔离构建的 Image，不是原缓存中的原始 Image。对 251 已链接的符号表、全量原始 Module.symvers 与当前缓存做交叉验证，7 个 PAS 模块 246 项 CRC 均一致，21 个 PAS/APR/ASoC 依赖模块 1098 项 CRC 均一致。临时文件校验和源码检查不是出声验收。

第六轮只改变 ADSP 的设备树状态，启动后向暂存目录送入 7 个模块与原厂 20 份 ADSP 固件，板端哈希通过。7 个模块均已在内核中，remoteproc0 注册为 adsp。内核通过临时搜索路径读取 adsp.mdt 仍报 -2，未进入 running。本轮已回原 TWRP，原三个启动相关分区读回一致。

第七轮内核与 FDT 等同第六轮，initramfs 只新增 20 份 lib/firmware/adsp.*，逐件回读一致。仍于内核 40.849099 秒出现 request_firmware failed: -2。北京时间 10:50:38 ADB 和 CDC 后续均消失，重启请求未送达。截至 10:52:30 未观察到同机重新枚举，不能记作已恢复；设备当前状态必须以独立的最新读回为准。没有开启功放。

本机源码的固件加载使用 init_task 初始根目录；开发机已经复现的 Wi-Fi 做法是在 Android 接管前第一次请求 initramfs 的标准固件目录。第八轮只离线准备同一套 ADSP 固件和受限的前置 PAS 取证，未刷写：663db2537093c093bd42e09ee674aa53272cc39f39e58b20940be3e374d002e7。后续必须先确认第七轮原分区安全回退，再审查早期回退和取证覆盖。原始证据在 D:/capture/test-281-native-fast-persistent/dot-adsp-probe-6、dot-adsp-nativefw-7、dot-adsp-earlyfw-8。
