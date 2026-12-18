# TB371FC · 2026-12-13 配置、交付和实机核对

## 先看结论

当前保留 Venus01 + C208。A 槽已开机，AOSP 17 API 37，实机 /data 为 F2FS、文件级加密，/vendor 为 EROFS。两次读取原始配置相同，111 个在用模块的 Build ID 清单稳定。此次只读实机，无刷写、重启、音频播放或音量操作。离线候选禁止与旧模块混用。

## 这轮做完

- 从实机 /proc/config.gz 保存 320216 B 配置。与内核输出、olddefconfig 重放、1824 行精简配置重新展开逐字节相同。另校验 9 个嵌入固件哈希、实机 vendor 18 个模块和 29 份 VINTF 清单。
- 同树同工具链展开 ACK arm64 GKI 及 M3 候选。348 个目录分组、18421 个不同的有类型 Kconfig 项全部入表。9741 项写入实机配置，其中 3420 y、1203 m、4988 n、130 个参数。另有 8680 项未写入。14672 项与 GKI 相同，632 项仅 GKI 开，2963 项仅板级开，91 项链接形式不同，63 个参数不同。632 项中 401 项当前可选，231 项派生或隐藏。A17 本地 202604 矩阵引用 kernel_config_c_6.18，对应 android-base.config 为空，条件 XML 仅标 6.18.0。不能把 632 项当作 632 个故障。
- 建立可复跑的独立检查。223 条当前保留规则匹配，其中 175 个配置值、48 个交付模块名。另有 13 条 M3 目标和 51 条人工评估项。回归测试能识别 BTF 丢失、缺 Wi-Fi 模块、CRC 变化和导入记录缺行。脚本尚未自动接入所有打包和 CI 入口。规则匹配只验证输入。
- 独立编译 M3 全量 Image.gz 和 1355 个树内模块，KCFLAGS=-Werror 构建退出 0。三处 cpustats BTF 原型通过。modpost 留下 5 条警告，严格检查已拦截。没有打包 boot 或做设备端性能验收。

## 未解决，按处理顺序

| 优先 | 证据与风险 | 下一步及通过条件 |
|---|---|---|
| P0 内核与交付一致性 | 101 个启动包模块加 18 个 vendor 模块，共 119 个文件、113 个名字。现用配置与 6717 条已有 CRC 匹配，但 cfg80211 强引用 inet_csk_get_port 缺少版本行。原版和 M3 均存在四个零 CRC 导出，另三个为 cpufreq_frequency_table_verify、inet_rcv_saddr_equal、inet_sk_get_local_port_range。 | 查 GENKSYMS 输入、导出声明与定义，核对两套输出。强引用完整且匹配才通过。还没有证据将熄屏 Wi-Fi 故障归因于这条警告。 |
| P0 M3 整包重建 | module_layout 由 0x97e160b5 变为 0xbaaeffb4。旧包的 119 个文件均不兼容，2901 条已有记录不匹配。另有 15 个交付模块名在基线 modules.order 外。 | 先锁定这些模块的来源和补丁，再按同一输出重建全套，保留驱动加载次序并复核 depmod、CRC、固件、DTB 和回滚。严禁只换 Image。 |
| P0 来源漂移 | 6 组重名。led_class_flash、leds_qcom_flash、qcom_q6v5_pas 的两份 Build ID 一致。sg、tb371fc_goodix_fp、tb371fc_qseecom_compat 的两份不同，实机匹配启动包。111 个在用名字中 110 个至少匹配一份，s5k4h7 为当前 RAM 试验版。 | 按功能确定唯一来源，逐项清理重复打包，保留开机必需项。后摄 272 MHz 试验结果还未固化，禁止现场热卸载。hi1339_raw、tb371fc_gt9772 已交付但采样未加载。 |
| P0 相机和能力声明 | 系统声明前后摄、闪光、RAW、手动和 FULL 等 9 项，CameraService 枚举 0，vendor.camera-provider-2-4 持续 restarting。后摄底层出帧已有证据。 | 接通 A17 provider 到真实传感器，先验普通 App 可枚举、预览、拍照与重复开关。逐项实测后再声明能力。 |
| P1 休眠与 Wi-Fi | PM_SLEEP、SUSPEND 已启用，仅有 s2idle。缺 PM_WAKELOCKS。system_suspend 已打开 wakeup_count 和 state，wake_lock 和 wake_unlock 均缺。USB 连线下 success/fail 0/0，旧记录有熄屏重连失败。 | 先单独验证 wake 版全 ABI 和两个节点。断开供电干扰后测 20 次睡醒、唤醒原因、重连和待机电流。不能据此断言已有故障根因。 |
| P1 调度与内存 | cpu、cpuset、blkio 在 v1，v2 仅列 memory、hugetlb、pids，子树仅启用 memory。A17 task_profiles 定义 cpu.uclamp.min/max，实机两处均无。THP 当前 always，MGLRU 未开。zRAM 4194300 KiB 用 lzo-rle。 | UCLAMP_TASK 和 GROUP 同验。按实际控制器路径核对进程分组。M3 保留现有压缩默认值，逐项比较 LZ4/ZSTD、MGLRU、THP madvise。采 144 Hz 帧时间 P95/P99、超帧率、内存压力、LMKD 杀进程和温升，不承诺提速。 |
| P1 USB、DP、蓝牙及存储 | C208 的叠加后 DT 实测 dr_mode=peripheral、maximum-speed=high-speed、仅 usb2-phy，USB3/DP PHY 和 DP 控制器 disabled。UDC 两个 speed 都为 high-speed，系统仍声明 USB host 和 accessory。PS5169、Type-C DP、QMP combo、FSA4480 编为模块未交付。Android USB 事件接口、附件模式、UHID 和 exFAT 未开。 | 分开对账控制器、供电角色、实际板上芯片、连接器、驱动及用户态。USB2 与 ADB 已可用。USB 音频模块已加载，外接音频尚待实测。蓝牙普通连接不能替代 HID 输入验证。两项 exFAT 工具已在，内核未注册该文件系统。 |
| P1 HAL 与框架 | 29 份 vendor 文件有 71 个 HAL 声明，按类型内名称去重有 HIDL 50、AIDL 17、native 1。25 个 android.hardware.* Binder 服务名是另一个统计口径。supplicant 的 AIDL 6 与 HIDL 1.3 并存声明。Health 2.1、Sensors 2.0、软件 Gatekeeper 1.0、Memtrack 1.0 旧进程可见。 | 校对 APEX、manifest、rc、进程、调用方和实际能力，按依赖移除旧入口。保留工作的原生 Boot、Power、USB、Thermal、Audio 等 AIDL。用 VINTF、VTS 和应用回归验收。 |
| 发布前 安全与复现 | SELinux Permissive，实际 LSM 是 capability,selinux，命令行有 lsm=。旧标签、旧域及两个 GPT 库的 Soong/对齐问题延续。保留 4 KiB 页和旧 localversion 的基线，尚未完成三仓冷构建。 | 收敛最小策略并验证 enforcing 冷启。按产品需求单独评估 BPF_LSM、模块签名、随机化和编译期保护。核对 OTA 数据持久、A/B 成功标志和故障回滚。公开源码与固件授权分别列账，锁定工具链、源码、闭源输入与哈希，干净环境冷构建两次。 |

## 配置对照与取舍

- wake 单组 module_layout 保持 0x97e160b5，已编译电源代码。它只证明该单个 CRC 一致。AOSP system/hardware/interfaces/suspend/aidl/default/main.cpp 第 160 行启用用户态计数，SystemSuspend.cpp 第 177、211、295 行附近仍需内核中止与解锁接口。PM_AUTOSLEEP 保持关闭，PM_USERSPACE_AUTOSLEEP 单独审阅。
- sched 单组 0x6ab8654c，memory 单组 0xbd7bff0a。旧 0001 实验设分桶 5 并关闭组级 UCLAMP，M3 对照用 ACK 的 20 并启用组级。M3 合并实际改变 14 个有效值。BPF_LSM 单独展开只动一行，BTF 与 cpustatsd 已可用，无理由把它当作前置。
- 只保留高通平台的对照展开变化 2054 行，y 项从 3420 降到 2392，m 项从 1203 降到 797。实机 CPU 0–7，单 NUMA 节点。关 NUMA 加 NR_CPUS=8 触发 18 行变化。两组都只做了配置展开，不能据此宣称性能改善或直接部署。接口补齐对照变 6 行，未与 M3 混编。
- 参考源码位点包括 hardware/interfaces/compatibility_matrices/Android.bp 第 135 行，system/core/libprocessgroup/profiles/task_profiles.json 第 88 和 93 行，frameworks/base/services/usb/java/com/android/server/usb/UsbDeviceManager.java 第 163–175 行，packages/modules/Bluetooth/system/btif/co/bta_hh_co.cc 第 176 行，system/vold/fs/Exfat.cpp 第 33–38 行。

## 如何提速

每次开工先比较实机和上次通过的配置指纹。内核改动走配置展开、模块依赖、导入版本、BTF 和实际 DT 检查。只改 HAL 时复用已验内核，检查服务声明、库依赖、标签、权限和真实调用。按同一依赖链批量解决，遇回归再分组。启动、流畅度、睡醒和应用长稳记录原始数据，区分 USB 供电、温度、刷新率及编译缓存条件。对设备声明的每项能力都安排一个真实调用验收。

## 文件索引

- CONFIG-ALL.csv、CONFIG-REVIEW.csv、LOADED.csv、HAL-VINTF.csv 是按上述顺序整理的表。
- live-check.txt、board-state.txt、services.txt、live-buildids.tsv、final-abi/ 是现场和离线比较。gate-final.log、trial-final.log 是最终拦截记录，regression-final.log 为测试。experiments/ 只保留初步记录。
- 当前 boot SHA-256 a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240
- 当前 vendor SHA-256 2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80
- 实机 .config SHA-256 4ab9a21a70fbf35e8f88245f5ce5bed6a0f83e83d33c1618481ee682ba588f27
- 未刷候选 /var/tmp/tb371fc-power-1212a/kconfig-1213/merged/arch/arm64/boot/Image.gz，SHA-256 4924c61ef722a6c9a5642343cacfa3e99b5ead711b1607275a035174aa84c1e6。编译和哈希见 merged-full.log、merged-full.sha256、modpost.txt、merged-btf.txt。

本地提交 1521eb945b52fc04de4122c801cceef59ebd9747
