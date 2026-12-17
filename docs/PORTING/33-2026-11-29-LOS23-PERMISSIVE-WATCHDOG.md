# LineageOS 23 的软件 HAL 与看门狗诊断

2026-11-29，北京时间。研究分支接续 `b33e99f0a3adf5dd3c2498cb9b4c0ad355d051c4`。协作证据截至 [`0d4ee16`](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/0d4ee1644c88a358a2145eb7a025097c2b113be4/handoff/2026-11-28-los23-native.md)，其中 test-012 确认 Gatekeeper APEX 能在 bootstrap 阶段挂载，KeyMint 的执行标签类型无效，Gatekeeper SharedSecret 注册被拒，早期 BusyBox 看门狗续喂在 enforcing 切换后失败。

## 本机输入与构建

- 在原板级 Linux 6.18.64 源码上增加 [Qualcomm 看门狗诊断补丁](../../host-work/session-helpers/2026-11-28-codex/los23-local/qcom-wdt-arm-at-probe.patch)。原配置已有 `CONFIG_WATCHDOG_HANDLE_BOOT_ENABLED=y`。新命令行以 `qcom_wdt.arm_at_probe=1` 显式启动 Qualcomm 看门狗，标记硬件已运行，由内核 core 续喂。`watchdog.open_timeout=480` 设置等待首次用户态打开的窗口。诊断 initramfs 不再用 BusyBox 打开看门狗。Android 原生 watchdogd 负责用户态阶段。
- 原 GSI 确认为 userdebug，本轮命令行加 `androidboot.selinux=permissive`，留待板上确认模式。使用已有 Windows ADB 授权公钥、`ro.adb.secure=1` 及诊断 USB 配置。原始密钥文件和定制镜像仅本机使用。
- 重打包 RAM vendor，保持原策略正文。用有效的 `hal_keymaster_default_exec` 标记 KeyMint 并加路径规则，把 Gatekeeper APEX 目录和文件标为 `vendor_apex_file`，加入 `ISharedSecret/gatekeeper` 的服务上下文。EROFS 读回逐项比较文件内容和标签。沿用 SDK 36 软件 HAL 和 RAM data。详见[准备脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-prepare-permissive-transport.sh)。
- 系统原镜像策略包含 `hal_keymaster_default_exec`、`hal_sharedsecret_service` 和 `android.security.maintenance` 的服务上下文。系统的 `keystore2` 可执行文件包含该服务名。Android 16 源码里的 SharedSecret 协商在后台线程运行，维护服务在主线程创建默认 KeyMint 安全级别后才注册。 [AOSP Keystore 主程序](https://android.googlesource.com/platform/system/security/+/refs/tags/android-16.0.0_r1/keystore2/src/keystore2_main.rs) · [默认安全级别初始化](https://android.googlesource.com/platform/system/security/+/refs/tags/android-16.0.0_r1/keystore2/src/service.rs)
- recovery 为 `local-test-013-permissive/tb371fc-android16-firststage.img`，boot v2，80,076,800 字节，SHA-256 为 `a31055f86373e706d3c591a702cc2113e33535b6e1f9bc82a41becb645b659ed`。独立回读两级包，第二阶段 Image、DTB、initramfs 及 cmdline 与输入一致，板级 `gpio-reserved-ranges` 为 `1c 4`，保留 wakeup-parent。

复现时固定上述源码与输入，应用看门狗诊断补丁并构建内核。使用具备已授权 ADB 公钥的本机测试 system 作为输入，生成新版 transport。使用 `TB371FC_ANDROID_WATCHDOG=kernel` 为 `los23-pack-local.sh` 执行 `prepare-ncm`，然后用同一参数连同 `TB371FC_ANDROID_KERNEL`、`TB371FC_ANDROID_TRANSPORT` 和 `TB371FC_ANDROID_DEBUG=1` 执行 `pack`。主机采集器补丁基于协作分支 `0d4ee16`。[诊断脚本与补丁](../../host-work/session-helpers/2026-11-28-codex/los23-local/)

## test-013 实机结果

**PARTIAL**。核对同一台解锁的 spinel A 槽和 100 MiB 同机回退备份后，只写入 `recovery_a`。R108 切入 Linux 6.18.64，六个 UFS LUN 和 97 个实体块节点为只读，NCM 传输的 system、vendor、data 分别在板上 160.707、196.564、257.773 秒校验通过。随后看到 `TB371FC_NATIVE_WATCHDOG_KERNEL` 和 SELinux 编译起点 257.879 秒。

337.415 和 410.447 秒均报告 CPU 6 的 RCU stall。回溯请求发往 CPU 6，日志记录的寄存器与调用栈来自 CPU 5 和 CPU 0。两份栈都包含 `cpuidle_enter`，CPU 6 自己的栈没有出现在保留的控制台记录里。479.221 秒出现看门狗预超时，随后同机重新枚举为 bootloader Fastboot。该轮越过此前约十几秒的看门狗窗口，Android `watchdogd` 接管和 ADB 均未验证。[板端摘录与回退记录](../../evidence/los23/local-test-013-permissive/)

同一批 CIL 输入以主机 `secilc` 3.5 编译为策略版本 30，约 0.385 秒成功。这验证了主机上这组策略文本能够合并。下一轮保持内核、DTB、initramfs、RAM 镜像和看门狗配置不变，仅增加 `cpuidle.off=1` 定位实机卡点。test-014 recovery SHA-256 为 `b1435c3a85b839c3685cd465b64d61b46c50050222e6e2516a9523f478b72d51`。

## test-014 关闭 cpuidle 的单变量对照

主机回读逐项比较两轮的 Image、board.dtb、initramfs 和 RAM 镜像清单。第二阶段 cmdline 只追加了 `cpuidle.off=1`。同机只刷 `recovery_a`。六个 UFS LUN 和 97 个实体块节点仍为只读，三份 RAM 镜像均通过设备校验。

test-014 在 254.719 秒停在 SELinux 编译。276.547、349.571、422.591 秒的 RCU stall 均点名 CPU 7。控制台没有留下 CPU 7 回溯，CPU 6 能响应回溯请求，其调用栈经过 `arch_local_irq_enable` 和 `do_idle`。这轮没有消除 stall，故障 CPU 从 CPU 6 变为 CPU 7。CPU 6 的空闲栈不能代替 CPU 7 的故障现场，也不能判定高频 OPP、供电或总线为根因。479.223 秒记录硬件看门狗预超时，同机正常枚举为 bootloader Fastboot。[实机日志与哈希](../../evidence/los23/local-test-014-cpuidle-off/)

两轮配置均未开启 `CONFIG_ARM64_PSEUDO_NMI` 和 `CONFIG_HARDLOCKUP_DETECTOR`。日志里的 `Sending NMI` 来自通用回溯代码。ARM64 的 `arch_trigger_cpumask_backtrace()` 在本轮配置依靠普通 IPI。伪 NMI 独立诊断需要编入支持，并验证当前 GICv3 能按预期路由和接收高优先级 IPI。`maxcpus=4` 对照使用 test-014 原输入和 `cpuidle.off=1`，只追加 CPU 数量约束。[ARM64 回溯实现](https://github.com/gregkh/linux/blob/v6.18.64/arch/arm64/kernel/smp.c)

另一款 SM8250 设备的移植者记录了关闭深度空闲后依然丢核，并观察到大小核均可受影响。其关于切频卡住的解释目前仍属假设。[r8q 实机调查](https://github.com/sitsirK/r8q-arch/blob/main/INSTALLATION.md#11-the-cpu-wedge--an-open-bug-and-its-partial-mitigation)

## test-015 四核对照的传输阻塞

test-015 对比 test-014 只追加 `maxcpus=4`，保持 DTB、Image、initramfs 和 RAM 输入相同。recovery SHA-256 为 `2bc571d46848df0c738f6035381e7ba0f2800160fb6c63b3d0572fbcfb10d8eb`。首轮仅写 `recovery_a`，复测从同机 Fastboot 复用已刷镜像。两轮均锁定 6 个 UFS LUN 和 97 个实体块节点为只读，system 分别在 139.584 和 139.239 秒校验通过。

两轮都收到 vendor 的长度确认，随后 Windows NCM 发送超时。保留的控制台记录里没有 vendor 首批数据标记，也没有 Android 首阶段。复测在主机超时后重新打开同一 CDC 端口，281.029 和 354.049 秒两次捕获 `ncpus=4`、CPU 1 的 RCU stall。291.031 秒另报 CPU 3 的定时器 softirq 可能没有唤醒 RCU 线程。没有 CPU 1 的回溯。此前有采集空窗，首条已保留的 RCU 记录不能定位故障起点。该证据表明四核配置下也可在进入 Android 前触发卡死。[两轮传输摘录](../../evidence/los23/local-test-015-maxcpus4/transport-excerpts.txt) · [复测 RCU 回溯](../../evidence/los23/local-test-015-maxcpus4/stage2-followup.txt)

test-013、014、015 均报告 `qcom-cpufreq-hw: Failed to find icc paths`。板级 DTB 的 CPU interconnects 将 phandle `0x08` 指向 `interconnect@18590000`，其兼容项为 `qcom,sm8250-epss-l3`。当前 `CONFIG_INTERCONNECT_QCOM_OSM_L3=m`，上述早期 initramfs 未包含该驱动。`qcom-cpufreq-hw` 在找 ICC 路径失败时从 probe 返回，频率驱动注册位于后续。下一轮可将该 provider 改为内建，核对 ICC 注册、CPU 频率策略是否出现以及能否越过编译。[匹配的 L3 驱动](https://github.com/gregkh/linux/blob/v6.18.64/drivers/interconnect/qcom/osm-l3.c) · [CPUFreq 探测过程](https://github.com/gregkh/linux/blob/v6.18.64/drivers/cpufreq/qcom-cpufreq-hw.c)

## test-016 伪 NMI 取证

独立内核开启 `CONFIG_ARM64_PSEUDO_NMI` 和 `CONFIG_HARDLOCKUP_DETECTOR_PERF`，保留八核、`cpuidle.off=1`、test-014 DTB 和 RAM 镜像。加入 `irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1` 和早期串口探针。recovery SHA-256 为 `c98d1c58c0a6b8937745f629433bb80ac699d867fcf2fe5ef99674e772a1dfe2`。只刷 `recovery_a`。Windows 从 R108 切换到 COM5 时曾无法打开新端口，重新挂到同一启动完成 NCM 传输和板端校验。[本轮证据](../../evidence/los23/local-test-016-nmi/)

控制台确认 GICv3 启用伪 NMI，ARMv8 PMU 使用 NMI，内核硬锁死检测器占用一个 PMU 计数器。八核在线，传输后 `arm-pmu` 一行读取到 `13 6 1 3 52 15 0 19`，CPU 6 此次为零。串口探针未读到 `nmi_watchdog` sysctl。328.864 秒停在 SELinux 编译，344.302 秒出现硬件看门狗预超时，同机经 R108 回到 bootloader Fastboot。在保留日志中，这两段之间未见远程回溯请求或故障核 PC。当前已验证 GIC 和 PMU 的初始化路径，故障时的逐核投递仍待取证。

## test-017 EPSS L3 内建与三簇 CPUFreq

以 test-014 为基线。`olddefconfig` 后的内核配置差异只有 `CONFIG_INTERCONNECT_QCOM_OSM_L3=m` 改为 `y`。确认 `CONFIG_INTERCONNECT` 和 `CONFIG_INTERCONNECT_QCOM` 同为 `y`，`modules.builtin` 列出 `icc-osm-l3.ko`。DTB、cmdline 和三份 RAM 镜像经过比对与 test-014 字节一致。initramfs 增加只读的 CPUFreq 串口探针。封装回读通过，recovery SHA-256 为 `80504a9455882595886b599bf2384ffdcd35d7c76f669093c350190729ae1a71`。

test-017 真机只写 `recovery_a`。2.545 秒读到八核 `0-7` 在线，随后从 sysfs 确认 `policy0` 管理 CPU 0–3、`policy4` 管理 CPU 4–6、`policy7` 管理 CPU 7，三者 `scaling_driver` 均为 `qcom-cpufreq-hw`。这是先前 deferred probe 问题的实机验收。57.212 秒板端校验 system 通过。vendor 已收到首批数据，随后 Windows 发送端报告 TCP connection reset（WinError 10054）。尚无越过 SELinux 编译或调频长期稳定的证据。[配置、三簇状态和传输摘录](../../evidence/los23/local-test-017-l3/)

持续串口采集在 337.546 和 410.570 秒两次记录 `ncpus=8`、CPU 1 的 RCU stall。CPU 2 和 7 能回栈，CPU 1 的 PC 缺失。故障发生于 Android 首阶段以前，说明缺少 L3 provider、SELinux 编译和大核在线都不是复现的必要条件。system 校验完成时间包含 USB 传输、解压、写 RAM 和哈希，不能据此单独量化 CPU 校验提速。[持续串口摘录](../../evidence/los23/local-test-017-l3/rcu-followup.txt)

对解包后的同一 DTB 逐段比对同机 R108 运行时原厂 DTB 和 `/proc/iomem`。候选有 19 个 RAM 区间，共 7,702,966,272 字节。原厂活动固定保留区共 23 段，其中 20 段是 `no-map`，均不与候选 RAM 相交。原厂 FDT header 无独立 reserve-map 区间。R108 日志中的动态 `no-map` mailbox 基址为 `0xffc00000`，DTB 大小 `0x20000`，恰位于候选两段 RAM 间的缺口。19 个区间也都落在原厂 `iomem` 的可用集合中。这次比对覆盖了已测得的保留表，DMA/SMMU 及运行时物理页问题仍需实机对照。[逐段比对与哈希](../../evidence/los23/local-test-017-l3/reserved-memory-audit.txt)

### test-017 复用镜像并限制 NCM 发送速率

从同机 Fastboot `--reuse` 启动，复用此前刷入的 `test-017`，主机发送采用 `--pace`（速率上限 8 MiB/s）。system、vendor、data 分别在板上 191.535、244.651、260.629 秒通过 SHA-256，传输结束后维持八核和三组 CPUFreq 策略。261.541 秒加载 SELinux，261.651 秒进入第二阶段，确认 `Permissive`。Android 原生 `watchdogd-gsi` 启动，串口读取硬件看门狗 `active`、超时 30 秒，设备在本轮 365 秒仍可执行串口命令。

`service check` 发现 `IGatekeeper/default` 和 `ISharedSecret/gatekeeper`。`IKeyMintDevice/default`、`ISecureClock/default`、`ISharedSecret/default`、`android.security.maintenance` 均未注册。KeyMint 服务能被 init 拉起，随后以退出码 1 重启；`keystore2` 主线程日志显示反复尝试取默认 KeyMint。常规 apexd、adbd 和 zygote 没有启动证据。CDC 向 Android 请求回同机 bootloader Fastboot，ADB 未枚举。单次限速成功尚不能确认长期稳定或证明无限速故障原因。[Android 串口实测](../../evidence/los23/local-test-017-l3/paced-android-probe.txt) · [Fastboot 末态](../../evidence/los23/local-test-017-l3/paced-returned-fastboot.json)

## KeyMint 依赖核对与 test-020 候选

从实测 RAM vendor 回读到 KeyMint v4、RKP v3、SecureClock v1 和 SharedSecret v1 的默认实例声明。该检查覆盖镜像里的片段，运行时 VINTF 合并还需要单独验收。对比该系统挂载的 VNDK 30 与官方 ARM64 SDK 36 vendor ELF，SDK KeyMint 和其私有库引用 `std::__1::__libcpp_verbose_abort` 以及 `ECDSA_SIG_get0_r`、`ASN1_TIME_set_posix` 等符号。SDK 36 的 `libc++.so` 和 `libcrypto.so` 有这些符号，VNDK 30 版本缺失。`exit(1)` 本身无法确定动态链接加载了哪一份库。CDC 探针记录 `linker64 --list` 的输出，若进程存活则从 `/proc/<pid>/maps` 获取实际库路径。[Android 动态链接命名空间](https://source.android.com/docs/core/architecture/vndk/linker-namespace)

test-020 从同一个 SDK vendor 提取这两份库，放入 KeyMint 的服务级 `LD_LIBRARY_PATH` 指向的 `/vendor/lib64/tb371fc-soft-security`。EROFS 回读比对了原有 2,747 项的字节、链接、权限和 xattr，只新增两份库。复用 test-017 的内核、DTB、命令行及 system、data 镜像，ramdisk 的镜像清单更新 vendor 大小和哈希。新 boot v2 recovery 为 80,080,896 字节，SHA-256 `0f47b59280005dbb150246a902321ffd7d6b233744e5c3c4c32bcfed42ea02a1`。[打包与读回校验](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-pack-keymint-sdk-libs.sh)

长期目标是由固定版本的产品源码构建 `com.android.hardware.keymint.rust_nonsecure`，并用现有 Gatekeeper APEX 配套。Android 16 r1 的模块为 `soc_specific: true`，运行时包名 `com.android.hardware.keymint`，启用 vendor bootstrap。源码的 `file_contexts` 使用本轮旧策略里验证过不可用的 `hal_keymint_default_exec`。移植需要和 SELinux 策略一并构建，检查生成包的 ELF 依赖、VINTF 与实际启动次序。[Android 16 KeyMint 构建定义](https://android.googlesource.com/platform/hardware/interfaces/+/refs/tags/android-16.0.0_r1/security/keymint/aidl/default/Android.bp) · [包内文件标签](https://android.googlesource.com/platform/hardware/interfaces/+/refs/tags/android-16.0.0_r1/security/keymint/aidl/default/file_contexts)

## test-019 同轮验证 EPSS L3 与伪 NMI

test-017 原镜像的一次限速复测通过全部镜像校验，在 252.417 秒进入第二阶段，随后 269.229 秒触发硬件看门狗预超时。同机回 bootloader Fastboot。该轮确认限速后仍有早期失稳。[test-017 复测摘录](../../evidence/los23/local-test-017-linker/)

test-019 合入 EPSS L3 和伪 NMI，保持 test-017 板级 DTB 和三份 RAM 镜像，采用 8 MiB/s 传输上限。只写 `recovery_a`，boot v2 recovery SHA-256 `71c1ccc3bf1b67f0c58e86865e5ecc681a4826d2b21d533da34d08496e97e3cf`。三份 RAM 镜像于 184.398、235.364、251.326 秒通过校验。板上读到 `nmi_watchdog=1`、`watchdog_thresh=4`，且三簇仍由 `qcom-cpufreq-hw` 管理。八核 `arm-pmu` 计数从全零变为 `17 52 17 36 5 4 3 45`。

Android init 在 253.254 秒同步等待 `boringssl_self_test64`，274.264 秒和 357.288 秒两次 RCU stall 均点名 CPU 2 和 3，两者均为本轮 grace period 中零 tick。回溯请求没有留下这两核的寄存器或 PC。CPU 5 和 7 报告的 soft lockup 位于正在处理 RCU 的线程，306.6 秒 CDC 串口仍可执行部分命令。没有获得 `linker64 --list` 输出或 KeyMint 启动现场。同机随后重新枚举为 bootloader Fastboot。伪 NMI 在启动时已验证能计数，本轮故障发生时的投递路径仍未取全，不能据此定位到单一硬件环节。[串口摘录、哈希和设备身份](../../evidence/los23/local-test-019-l3-nmi/)

## test-020 真机到达 KeyMint 之前

限速实测三份 RAM 镜像于 184.685、235.861 和 251.769 秒通过板端 SHA-256，六个 UFS LUN 和 97 个实体块节点均受只读保护。252.856 秒进入 Android 第二阶段，253.604 秒 `boringssl_self_test64` 正常退出。初始化在 253.772 秒同步等待 `/system/bin/vndk-detect`，269.221 秒硬件看门狗预超时。同机随后回到 bootloader Fastboot。串口中没有 KeyMint 进程启动、库加载或 Binder 注册的证据。该轮复现 test-017 限速复测的早期停滞，仍需越过这一阶段来验证两份私有库。[实机日志和镜像哈希](../../evidence/los23/local-test-020-keymint-libs/)

从同一 system 镜像回读 `/system/bin/vndk-detect`，它是 GSI 的 shell 脚本，读取 vendor 策略和属性，并为特定平台设置兼容属性。其 SHA-256 为 `8db8fe9e27ede835f988ded909218cdd4ae8da7dc2b9cc8917fcf757a65d7e55`。已有成功的 test-017 限速启动中，两次调用分别在 85 和 69 毫秒正常退出。停在这条日志只能定位到当时的 init 步骤，仍需查进程与 CPU 的具体等待原因。

## test-021 停用 CPUFreq 的单命令行对照

沿用 test-020 的 Image、DTB、initramfs、三份 RAM 镜像和 8 MiB/s NCM 限速，第二阶段命令行只追加 `cpufreq.off=1`。保持八核与 EPSS L3 内建。停用 Linux CPUFreq 同时影响其频率和带宽投票路径，因此结果用于缩小排查范围。boot v2 recovery SHA-256 为 `7ac96e1f154822899f8c66b1d84539b7829d03e876d0ad575b67b593b1991b52`。[命令行与产物哈希](../../evidence/los23/local-test-021-cpufreq-off/) · [Linux 6.18.64 CPUFreq 参数](https://github.com/gregkh/linux/blob/v6.18.64/drivers/cpufreq/cpufreq.c)

真机确认八核在线，三组 CPUFreq 策略均不可用。三份镜像在 221.032、279.212 和 340.362 秒通过板端校验。两次 `vndk-detect` 正常返回，344.099 秒 Android `watchdogd` 开始运行。349.182 到 349.185 秒，`servicemanager` 记录 KeyMint 进程 PID 387 提供的默认 KeyMint、SecureClock、SharedSecret、RKP 均有对应的 VINTF 声明。Gatekeeper 和其 SharedSecret 随后登记，Gatekeeper 开始计算共享密钥。`vdc keymaster earlyBootEnded` 在 349.302 秒以状态 0 返回。该轮首次跨过软件安全服务的开机门槛。相同 vendor 仍需取得加载库路径，隔离对照也仍需验证此前状态 1 的具体链接报错。[真机串口与 ADB 观察](../../evidence/los23/local-test-021-cpufreq-off/)

常规 `apexd` 启动，开始解开 Wi-Fi 压缩 APEX。370.446 秒 RCU 点名 CPU 5 在当前 grace period 零 tick，未取得 CPU 5 回溯。380.447 秒 RCU 另报 CPU 1 定时器唤醒逾期。ADB 没枚举，控制台没有完成后续探针。主机无法重新打开诊断 CDC，用户用平板物理键重进 Fastboot。主机重新确认同一台 `spinel`、相同序列号、A 槽和 bootloader Fastboot。此轮实测表明关闭 Linux CPUFreq 后仍可复现 RCU 停滞。[真机串口与设备恢复记录](../../evidence/los23/local-test-021-cpufreq-off/)

test-022 保持 test-021 的镜像载荷，只追加 `nohz=off`，单独观察周期 tick 对本次 RCU 问题的影响。主机采集器在 KeyMint 的 VINTF 日志出现时立即读取库映射和动态链接器输出。boot v2 recovery SHA-256 为 `986f9dfc8d33eb5e23d9e071e123413b27d5fd76829b2f64ae348f679bf5c3e3`。[命令行与产物哈希](../../evidence/los23/local-test-022-nohz-off/) · [Linux 6.18.64 tick 调度参数](https://github.com/gregkh/linux/blob/v6.18.64/kernel/time/tick-sched.c)

## test-022 真机链接器与 CSD 等待

三份 RAM 镜像在 220.149、276.808、331.915 秒通过板端 SHA-256。第二阶段 334.143 秒启动。KeyMint PID 372 进入服务注册，CDC 提前执行 `linker64 --list`，退出状态为 0。链接器从 `/vendor/lib64/tb371fc-soft-security/` 解析 `libc++.so` 和 `libcrypto.so`，同时通过系统命名空间解析其他库。稍晚 `service check` 验证四个 KeyMint 相关实例、Gatekeeper 的两个实例及 `android.security.maintenance` 均存在。控制台的 shell 无权读取 HAL 的 `/proc/372/maps`。本轮未取得旧组合同一路径的链接失败原文，因此仍保留原先 `exit(1)` 的验证缺口。[真机链接器与 Binder 输出](../../evidence/los23/local-test-022-nohz-off/stage2-excerpts.txt)

361.502 秒 RCU 报告 CPU 7 未推进，364.014 秒 CPU 4 上的 PID 1 soft lockup。使用同次构建的 `vmlinux` 将 `smp_call_function_many_cond+0x470` 定位到 `csd_lock_wait`。调用链经 `invalidate_bh_lrus`、`blkdev_flush_mapping` 和 `bdev_release`，起点是 `close(2)`。该栈确定 init 在等待跨核请求完成。CPU 7 同时失去 RCU 进展，仍需要 CSD 的发送核与目标核日志确认两者关系。常规 `apexd`、adbd 和框架没有启动证据，同机随后重新枚举为 bootloader Fastboot。[解符号结果](../../evidence/los23/local-test-022-nohz-off/resolved-kernel-trace.txt) · [Fastboot 记录](../../evidence/los23/local-test-022-nohz-off/returned-fastboot.json) · [Linux 6.18.64 CSD 路径](https://github.com/gregkh/linux/blob/v6.18.64/kernel/smp.c)

## 时钟、互联、QCE 与 6.12 对照输入

test-022 的最终 `.config` 与 `modules.builtin` 均确认 `qnoc-sm8250` 和 EPSS L3 已内建。命令行含 `clk_ignore_unused`，未设置 `pd_ignore_unused`。QCE 节点在 DTB 中存在，`CONFIG_CRYPTO_DEV_QCE=m`，同次内核的内建清单、第二阶段 initramfs 与 RAM vendor 均没有 QCE 模块，运行日志仅记录 interconnect 在等该节点绑定。这轮没有 QCE 参与数据处理的证据。[Linux 6.18.64 参数定义](https://github.com/gregkh/linux/blob/v6.18.64/Documentation/admin-guide/kernel-parameters.txt)

同机型 R226 v2 的 6.12.114 桌面基线来自另一台 TB371FC，使用定制内核、microSD 和 `recovery_b`。本对照采用官方 Linux 6.12.114 源码归档，SHA-256 `7a8589912bd7a8adb07fed074283652cf482a35facef8954554654f0154b4af3`，以 test-022 的配置和看门狗诊断补丁构建。保持本机 R108 `recovery_a`、板级 DTB、initramfs 和三份 Android RAM 镜像。6.12 的 DWC3 驱动匹配测试板级 DTB 的 `qcom,dwc3` 回退项。比较时先验 USB CDC、八核、UFS 只读与板端镜像校验，再核对 KeyMint、init、APEX 和 ADB，到达同一负载阶段后才比较内核表现。[R226 实测和构建限制](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/r226/README.md) · [内核官方哈希清单](https://cdn.kernel.org/pub/linux/kernel/v6.x/sha256sums.asc)

## test-023 与 test-024 离线打包

本节全部为 2026-11-29 夜间（Asia/Shanghai）的离线结果。平板仍停在 bootloader Fastboot，本轮没有查询、刷写、重启或改变设备状态。recovery_a 仍是 test-022，真机验收留到明早。下列已确认的真机事实保持不变，不要改写成离线推测：KeyMint 与 `android.security.maintenance` 已在真机可查；test-021 的 `earlyBootEnded` 返回 0；test-022 的 init 栈在等跨核调用，目标核仍待 CSD 诊断确认；ADB 和桌面仍待验收。

复用已完成的本机构建，没有重编内核，也没有重做三份 Android RAM 镜像。打包使用仓库脚本 `host-work/session-helpers/2026-11-28-codex/los23-local/los23-pack-cmdline-contrast.sh`，通过环境变量 `TB371FC_SESSION_ROOT` 与 `TB371FC_ROLLBACK` 指向本机会话和同机回退镜像，没有把写死本机路径的临时脚本入仓。两套候选都独立回读了第二阶段 Image、board.dtb、initramfs 和 cmdline，并核对 `image-list` 与 test-022 一致。大镜像留在本机，未提交。

test-023 是 Linux 6.18.64 的 CSD 诊断内核。构建日志 `work/los23-build-csd-debug.log` 于 02:09:25 结束。`android-image.sha256` 核验通过：`.config` 为 `975e7b4fbf392f23b4b9bbd028dd637cde925faffd9120d19bc95fcd3e0af074`，Image 为 `9d53c2636c64a5135eff15ab6f3038d4e6aa99af1e83640aacd791951f578b72`，与交接给出的哈希一致。配置相对 test-022 仅打开 `CONFIG_CSD_LOCK_WAIT_DEBUG=y`。02:16:53 至 02:17:13 完成打包与回读。recovery 为 `local-test-023-csd-debug/tb371fc-android16-firststage.img`，80,080,896 字节，SHA-256 `90dee1395c044ba4859b03737ff794c1d7ccbce23f75675e28c59db33efde187`。第二阶段 Image、board.dtb、initramfs、cmdline 的 SHA-256 分别为 `9d53c2636c64a5135eff15ab6f3038d4e6aa99af1e83640aacd791951f578b72`、`9ba8cf9dd03b04b862e5c2966f0540091da0da1369ba4ed8ee714a4c1d50d504`、`4d58ff46ba3b7bef3d922c743ae9648aa1ff3245a734dea40f46cd36a380659e`、`b80983fe14a619f77a98b863c327a4918dbab34eaac11544a3e4728eaf236f64`。cmdline 在 test-022 载荷上增加 `csdlock_debug=1`。明早目标是用这份镜像确认 CSD 发送核、目标核和回溯，而不是把本次打包当成真机结果。[离线哈希与 cmdline](../../evidence/los23/local-test-023-csd-debug/)

test-024 是官方 Linux 6.12.114 的同载荷对照。上次检查时仍在编译，本轮没有杀掉或并行另开构建，等待 `work/los23-build-linux612.log` 于 02:16 自然结束。随后核验 `android-image.sha256`：`.config` 为 `97f8498190a03bf39bbf5a87ad95fd6ef91a25e14d86ea32ce63433c8663c47a`，Image 为 `75ecbc7d9219069acccb316ccbdf7e1015d0eb1dc8878f77b23f48b37f7ccca1`。`kernel.release` 为 `6.12.114-tb371fc-android16-firststage`。02:18:07 至 02:18:26 完成打包与回读，Image 哈希与 test-022 的 6.18.64 Image 不同。recovery 为 `local-test-024-linux612/tb371fc-android16-firststage.img`，79,065,088 字节，SHA-256 `64a8b5483828056dabdc9876fce121055cb776efb3c0303be834726dcb17abb9`。第二阶段 Image、board.dtb、initramfs、cmdline 的 SHA-256 分别为 `75ecbc7d9219069acccb316ccbdf7e1015d0eb1dc8878f77b23f48b37f7ccca1`、`9ba8cf9dd03b04b862e5c2966f0540091da0da1369ba4ed8ee714a4c1d50d504`、`4d58ff46ba3b7bef3d922c743ae9648aa1ff3245a734dea40f46cd36a380659e`、`bc27f894025452d770a70aa8401653b5ea2868357371e775bb90bb59b4d75cc9`。cmdline 与 test-022 相同，不含 `csdlock_debug=1`。三份 RAM 镜像哈希仍与 test-022 相同：system `6bcc3cc42f832a844d00f5204535e09346fd314635df784a42f8d7d227ef7567`，vendor `59a1dc82ebc0a6ee4120446dbc454aeb785acada6f9db4d241b74e525b5a0c6a`，data `fc6d5931c51bd28d0073ee0b07d87a04352e0ac73161893fab39335d966ac148`。[离线哈希与 cmdline](../../evidence/los23/local-test-024-linux612/)

本机候选目录为 `<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-023-csd-debug\` 与同目录下的 `local-test-024-linux612\`。内核 Image 仍在 WSL `/var/tmp/tb371fc-los23-local-20261128/kernel-boot-watchdog-l3-csd/out/` 与 `linux-612-reference/out/`。

## test-023 和 test-024 实测入口

先测 test-023，再测 test-024。刷写前确认 `<DEVICE-SERIAL>`、产品 `spinel`、当前槽 A、已解锁、处于 bootloader Fastboot，且 `recovery_a` 分区大小为 104,857,600 字节。核对本机 OEM TWRP 回退镜像 SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`，并核对待写入候选的 recovery SHA-256。写入范围仅限 `recovery_a`。test-021 曾需现场按键才回到同机 Fastboot，实测时保留已校验的回退镜像。

采集器基于协作分支 `0d4ee16`，应用 [test-013-host.patch](../../host-work/session-helpers/2026-11-28-codex/los23-local/test-013-host.patch) 后支持提前采集 KeyMint 链接器结果。并行启动 [Windows NCM 配置](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-ncm-windows.ps1)，同 test-022 以 8 MiB/s 上限发送同一份 RAM 镜像。在会话根目录用 PowerShell 运行采集器。

```powershell
$env:TB371FC_DEVICE_SERIAL = '<DEVICE-SERIAL>'
$env:TB371FC_FASTBOOT = 'D:\TB371FC\platform-tools\fastboot.exe'
$env:TB371FC_ADB = 'D:\TB371FC\platform-tools\adb.exe'
$env:TB371FC_ROLLBACK = '<HOST-HOME>\Documents\Codex\2026-11-20\new-chat-6\outputs\tb371fc-overnight-20261128\run-a-001\recovery-original.img'
$env:TB371FC_LOS_RUN = (Resolve-Path 'outputs/tb371fc-linux618-android16').Path
$env:TB371FC_LOS_TRANSPORT = (Resolve-Path 'work/los23-inputs/keymint-sdk-libs-transport').Path
$env:TB371FC_CANDIDATE = 'local-test-023-csd-debug'
python -u work/TB371FC-los23-collab-review/scripts/los23/host/test-native-los.py local-test-023-device --ncm --pace --security-probe
```

test-023 的观察重点是 CSD 发送核、目标核和回溯，确认其与 test-022 中等待 `csd_lock_wait` 的 init 栈及失去 RCU 进展的 CPU 7 的关系。同一套环境把 `TB371FC_CANDIDATE` 改为 `local-test-024-linux612`，输出目录改为 `local-test-024-device`，即可做 6.12.114 同载荷对照。先验 USB CDC、八核、UFS 只读与板端镜像校验，再比较 KeyMint、init、APEX 和 ADB。

## test-023 真机对照

板端确认 `csdlock_debug=1`、八核在线、6 个 UFS LUN 和 97 个实体块设备只读。以 8 MiB/s 上限发送相同的三份 RAM 镜像，system、vendor、data 分别在 220.788、279.052、340.201 秒通过板端 SHA-256。Android 第二阶段在 342.693 秒开始。软件 KeyMint 的四个实例通过 VINTF，板端链接器探针返回 0，`vdc keymaster earlyBootEnded` 在 349.187 秒以状态 0 退出。常规 `apexd` 已开始解压 Wi-Fi APEX，未观察到完成激活或启动 ADB。

370.447 秒 RCU 报告 CPU 3、4 落后一个 grace period。两核未留下回溯。390.452 秒 CPU 7 回传 `arch_local_irq_enable → do_idle` 的空闲栈。串口没有 `non-responsive CSD lock` 日志，无法用本轮确定 test-022 的等待目标。USB ADB 未枚举。用户以按键将平板送回 Fastboot，主机验证为同一台已解锁的 `spinel` A 槽。[真机串口摘录与回到 Fastboot 的记录](../../evidence/los23/local-test-023-csd-debug/)

## test-024 的 6.12.114 真机对照

同台机器以相同 DTB、initramfs、命令行、RAM 镜像和 NCM 限速启动 6.12.114。八核在线，6 个 UFS LUN、97 个实体块节点只读。早期 UFS 控制器报告非致命链路异常，约 3.121 秒恢复 operational。系统、vendor、data 在 227.161、285.397、346.586 秒通过板端校验。

348.816 秒进入 Android 第二阶段。最后串口在 349.197 秒停于 `apexd-bootstrap` 预分配 50 个 loop 设备，已在用的 loop 0–2 对应三份 RAM 镜像。Android 16 的预分配循环也会安静跳过内核预分配但尚未占用的设备，日志无法确定阻塞的具体设备编号。未见软件 KeyMint 启动、常规 apexd 激活、ADB 或 CSD/RCU 诊断。同机随后重新枚举为 bootloader Fastboot。此轮未到达 test-023 的常规 APEX 解压阶段，因此不能把 6.12.114 标成该故障的 GOOD 端点。[首轮真机证据](../../evidence/los23/local-test-024-linux612/) · [Android 16 loop 预分配实现](https://android.googlesource.com/platform/system/apex/+/refs/tags/android-16.0.0_r1/apexd/apexd_loop.cpp)

复用已刷入的 recovery 独立启动，没有再次写分区。三份 RAM 镜像在 211.576、269.727、330.932 秒通过校验，333.160 秒进入第二阶段。预分配通过，六个 bootstrap APEX 均已挂载，包括 Gatekeeper。最后停在 333.967 秒的 vendor 32 位 BoringSSL 自检同步等待，未观察到自检退出、软件 KeyMint 运行或 ADB 枚举，同机再次回到 bootloader Fastboot。两轮停止位置不同，均缺少可与 test-023 比较的故障栈。当前还无法建立回归二分的好坏端点。[复测串口](../../evidence/los23/local-test-024-linux612/repeat-stage2-excerpts.txt) · [复测 Fastboot 记录](../../evidence/los23/local-test-024-linux612/repeat-returned-fastboot.json)

## test-025 的 6.18 IPI 追踪候选

沿用 test-023 的 6.18.64 CSD 内核、DTB、initramfs 和 RAM 镜像。只增加已启用的内核追踪参数，记录 IPI 发出与进入及 CSD 排队、回调开始和退出。每核追踪缓冲 32 KiB。RCU 检出停滞后触发诊断 panic，尝试通过既有日志路径保留缓冲和调用栈。按请求指针与 CPU 对照发送端和处理端。单个日志缺口仍需结合缓冲覆盖、串口有无丢失以及目标核是否出栈解释。镜像为 80,080,896 字节，SHA-256 `d5ff02dd3dca6a87a34065ec1c47c8c4dbf5266ef2a8b5eefab38aee1d6671f6`，boot v2 回读校验通过。[镜像哈希与参数](../../evidence/los23/local-test-025-ipi-trace/) · [Linux 6.18.64 跨核调用实现](https://github.com/gregkh/linux/blob/v6.18.64/kernel/smp.c)

真机 CDC 确认命令行含追踪参数，八核在线、实体 UFS 仍受只读保护。三份 RAM 镜像于 220.130、278.300、333.569 秒通过校验。336.049 秒进入第二阶段，`earlyBootEnded` 在 342.498 秒返回 0，342.557 秒常规 `apexd` 开始解压 Wi-Fi APEX。此后串口停止在未输出完的 KeyMint 链接器探针。此次没收到 RCU、panic、watchdog 预超时或 ftrace 转储，因而没有请求指针或目标核的新增证据。USB ADB 未枚举。主机随后识别同机 bootloader Fastboot。当前不能确定 USB 断开的原因。[实机串口与回到 Fastboot 记录](../../evidence/los23/local-test-025-ipi-trace/)
### 去掉早期探测的复测

用 `--reuse --ncm --pace` 启动已刷入的 test-025，主机全程只读 CDC，另以 USB 枚举观察 ADB。三个 RAM 镜像均通过校验，332.849 秒进入 Android 第二阶段，339.346 秒的 `earlyBootEnded` 返回 0。339.415 秒开始解压 Wi-Fi CAPEX，其后 init 还完成了 `chattr +F /data/media` 的等待与清理。原厂 `vendor.boot-hal-1-1` 首次以状态 1 退出，第二次在 344.191 秒启动，其 SELinux permissive 审计是串口最后两条消息。主机随后确认同机回到 bootloader Fastboot。没有 USB ADB、RCU stall、panic 或 ftrace 转储。Boot HAL 的退出和 Wi-Fi APEX 的完成状态仍需各自验证。[被动复测串口与设备末态](../../evidence/los23/local-test-025-ipi-trace/passive-stage2-excerpts.txt)

## test-026 的 Wi-Fi APEX 缓存对照

从本轮 system 的 `com.android.wifi.capex` 提取其原始已签名 APEX，在试验用 RAM data 的标准解压目录中预置。板端 apexd 仍会验证包版本、密钥、verity 摘要和 SELinux 标签，并走正常激活流程。离线回读验证预置文件与签名包字节一致，镜像仍为 2 GiB 并通过 `e2fsck -fn`。保持 test-025 的 Image、DTB、cmdline、system 和 vendor，逐成员比对确认 initramfs 只变更 RAM 镜像清单中的 data 一项。boot v2 recovery 大小为 80,080,896 字节，SHA-256 为 `9777541e114a32f9a5336ef5730d42a40ba6905f72cb60e74d63f03626c510b6`。[脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-prepare-wifi-apex-cache.sh) · [回读哈希](../../evidence/los23/local-test-026-wifi-apex-cache/) · [AOSP 常规 APEX 激活源码](https://android.googlesource.com/platform/system/apex/+/refs/tags/android-16.0.0_r1/apexd/apexd.cpp)

真机确认八核在线，6 个 UFS LUN 和 97 个实体块节点只读。system、vendor、data 分别于 220.060、278.308、340.181 秒通过板端校验。340.286 秒开始编译 SELinux，359.232 秒出现硬件看门狗预超时，期间未到 Android 第二阶段、软件 KeyMint 或常规 apexd。USB ADB 未枚举，现场按键后主机确认同机 bootloader Fastboot。该轮无法判断 Wi-Fi APEX 缓存是否会被接受。[实机串口](../../evidence/los23/local-test-026-wifi-apex-cache/stage2-excerpts.txt) · [回 Fastboot 记录](../../evidence/los23/local-test-026-wifi-apex-cache/returned-fastboot.json)

## test-027 的单核运行对照

从 test-025 的无探针复测出发，仅在第二阶段 cmdline 插入 `maxcpus=1`。回读已确认 Image、DTB、initramfs 与三份影像清单一致。这个试验检查启动能否在 CPU0 独立完成，并为观察多核参与时的故障提供对照。boot v2 recovery 大小为 80,080,896 字节，SHA-256 为 `4d6030aa1bc662e3502eb826d09ff0c270ec23dfa626caf85a9ea6e2eb4e7d90`。[回读哈希与命令行](../../evidence/los23/local-test-027-single-cpu/)

真机确认传输前后均仅 CPU0 在线，6 个 UFS LUN、97 个实体块节点只读。三个 RAM 镜像校验均通过，336.577 秒进入 Android 第二阶段，345.608 秒的 `earlyBootEnded` 返回 0。apexd 在 345.772～346.616 秒相继开始解压 Wi-Fi、adservices 和 permission。串口最后停在 permission CAPEX，没有常规 APEX 激活、ADB 枚举、RCU stall 或看门狗预超时记录。复位后重新枚举了 R108 载体串口，采集器沿原路径请求回 Fastboot，并确认同机身份。载体 PMIC 报告 Hard Reset 和冷启动，具体复位来源待确认。单核已经越过 025 记录的 Wi-Fi 解压位置，仍未完成 Android 启动。[实机串口与 ADB 观察](../../evidence/los23/local-test-027-single-cpu/) · [复位后载体日志摘要](../../evidence/los23/local-test-027-single-cpu/stage1-reset-excerpts.txt)

## test-028 的 SELinux 预编译策略对照

在 WSL 使用原有 `secilc` 离线重建同一组合的策略。十份 CIL 输入与之前审计的哈希一致，策略二进制 SHA-256 为 `b5104c3b84aa86725ee51edf3a00ad32b2652c653e9958b4ed2c1e1d98b297f9`。候选 RAM vendor 仅增加预编译策略和三份系统策略 ID，读回逐一确认原有 2,749 项的内容、符号链接、权限及 xattr。保持 025 的八核 Image、DTB、cmdline、system 和 data，对 initramfs 逐成员回读，确认只更新镜像清单的 vendor 一项。boot v2 recovery 为 80,080,896 字节，SHA-256 `27e04331ddbbdefd5a45a144ad72bed4815e9c29ba59095689a7771c45d8f771`。[镜像、策略及工具哈希](../../evidence/los23/local-test-028-policy-cache/) · [编译脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-offline-compile-policy.sh)

八核真机三份 RAM 镜像通过校验。334.379 秒打开策略，334.383 秒直接加载，未运行现场编译，334.525 秒进入 Android 第二阶段。6 个 bootstrap APEX 激活后，`earlyBootEnded` 在 340.963 秒以状态 0 返回。341.005 秒开始解压 Wi-Fi CAPEX，345.859 秒最后记录到原厂 Boot HAL 再次启动。未收到常规 APEX 激活、ADB 枚举、RCU 栈或看门狗预超时。复位后采集器经重新枚举的 R108 载体将同机带回 Fastboot。这轮真机确认预编译策略可用，Android 启动仍在后续阶段中断。[真机串口和回退记录](../../evidence/los23/local-test-028-policy-cache/)

## test-029 的 6.12.114 预编译策略对照

在 test-024 的 6.12.114 Image、DTB 和 cmdline 上仅加入与 test-028 相同的预编译策略 RAM vendor。test-028 和 test-029 的 DTB、initramfs 和三份 RAM 镜像完全一致。6.18 轮额外启用了 CSD 和 IPI 追踪，版本对照时须保留这项观测差异。boot v2 recovery 为 79,065,088 字节，SHA-256 `d8b085c5474e70f63fec6218768c186b87ea9cd96cca5f27720f56bd080ed63a`。[镜像与回读](../../evidence/los23/local-test-029-linux612-policy-cache/)

6.12.114 八核实机三份 RAM 镜像分别在 220.208、278.437、329.999 秒通过板端校验。330.109 秒直接加载预编译策略，330.259 秒进入 Android 第二阶段，system 与 vendor 的 32/64 位 BoringSSL 自检均返回 0。336.846 秒的 `earlyBootEnded` 返回 0，336.907 秒开始解压 Wi-Fi CAPEX。串口最后也记录到原厂 Boot HAL 再次启动，ADB 未枚举，随后经 R108 载体回同机 bootloader Fastboot。6.12 已能到达八核 6.18 的同一启动阶段，尚无跨过故障窗口的 GOOD 端点。两轮均缺少可比较的 RCU/CSD 故障栈，无法用这两轮确认复位来源相同。[真机串口与回退](../../evidence/los23/local-test-029-linux612-policy-cache/)

## test-030 与 test-031 的 CDC-only RAM loop 对照

保持 test-025 的 6.18.64 Image、板级 DTB 和 cmdline。Linux 第二阶段只创建 CDC ACM，不启用 NCM 或接收镜像，以 initramfs 内同一份 32 MiB ext4 作只读 loop 负载。启动仍通过实体盘只读保护，6 个 UFS LUN 与 97 个实体块节点保持只读。030 完成三轮，首次采集器的日志过滤未保留 CSD 追踪。031 为每行追踪加诊断日志前缀，镜像回读校验通过。[打包脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-pack-bdev-probe.sh) · [030 回读与真机](../../evidence/los23/local-test-030-bdev-probe/)

031 的每轮都将 ext4 元数据读取固定在八个 CPU 上，再在 CPU0 卸载。三轮均捕获 `invalidate_bh_lru` 向 CPU1–7 入队，以及 CPU0–7 的回调进入与退出。三次卸载均返回，镜像 SHA-256 不变，同机回 bootloader Fastboot。它覆盖的是短时 RAM loop 卸载触发的跨核调用，完整 Android 负载和大文件传输仍需分别验证。boot v2 recovery 为 80,113,664 字节，SHA-256 `c0462ddd7fc598acbd46874aec15c9fdc11faa7e3ccef795c209337addf46c42`。[031 实机证据](../../evidence/los23/local-test-031-bdev-trace/) · [Linux ext4 卸载路径](https://github.com/gregkh/linux/blob/v6.18.64/fs/ext4/super.c)

## test-032 在启动 Android 前卸下 NCM

沿用 test-028 的 6.18.64 Image、DTB、cmdline、RAM 镜像和预编译 SELinux。三份 RAM 镜像通过板端校验后，额外执行 USB gadget 解绑、删除 NCM 功能并重新绑定 CDC ACM，随后才启动 Android。回读确认 initramfs 中仅有 `init` 变更。它用于测试启动进入 Android 时仍启用 NCM 的影响，前段仍走相同的 NCM 批量传输。boot v2 recovery 为 80,080,896 字节，SHA-256 `6b7ebbe62d60e0e8c1f4a6fad11b495dee61015e7a13296d42e755bb8cbdc113`。[镜像哈希和命令行](../../evidence/los23/local-test-032-ncm-detach/) · [NCM 卸载脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-ncm-detach.sh)

真机三份镜像均经 NCM 传输并通过板端解压哈希。338.741 秒卸载 NCM 后 CDC ACM 重新枚举，Android init 随即启动；KeyMint 与 Gatekeeper 注册服务。345.392 秒 init 启动 `vdc keymaster earlyBootEnded` 后等待，未捕获其返回值。350.311 秒再次启动原厂 Boot HAL。ADB 未枚举，随后主机确认同一设备回到 bootloader Fastboot；日志中没有 RCU stall 或看门狗预超时。此次说明 Android 阶段已不再带 NCM，但没有找到 init 停滞的根因。[真机结果](../../evidence/los23/local-test-032-ncm-detach/host-result.txt)

## test-033 经 CDC 传送原 Android 载荷

从 test-028 改为仅启用 CDC ACM，全部三份 Android 镜像使用已经验证过的 CDC 接收器。沿用八核 Image、DTB、预编译 SELinux 和同一份镜像清单。initramfs 仍仅变更 `init`。既有按小块限速的 CDC 测试约 985 秒完成传输与校验，第二阶段 cmdline 因此将内核等待用户态首次打开看门狗的窗口从 480 秒延长至 1,120 秒，期间保留硬件看门狗。NCM 网卡从本轮启动链中移除，USB 控制器和线缆继续用于 CDC。boot v2 recovery 为 80,080,896 字节，SHA-256 `799808e2ae10b2e49360eb25c420fbb5b859eebe5f71d35d84d82d4eaeff8a70`。[哈希、清单与命令行](../../evidence/los23/local-test-033-cdc-transfer/)

### test-033 真机结果

CDC 将 system 与 vendor 分别传完整，板端解压哈希在 696.061 秒和 894.814 秒通过。传送 9,375,921 字节的 data 时，Windows CDC 写入在确认 2,965,504 字节后超时；本轮没有取得 data 的板端哈希，也没有启动 Android。ADB 未枚举，主机随后重新识别同机 Fastboot。该结果证实本轮 CDC 大文件路径不可靠，但还不能区分设备 gadget、USB 控制器和主机串口发送器的责任。后续 Android 启动对照继续用已通过板端三镜像校验的 NCM 路径，并单独审查 Redwood 6.18 移植记录中的 IOMMU/UFS 与 USB 修正。[真机结果及失败边界](../../evidence/los23/local-test-033-cdc-transfer/host-result.txt)

## test-034 至 test-037：NCM 后的 Android 控制台停滞

034 在 test-032 载荷上运行安全服务与链接器探针；035 运行普通启动探针。两轮三份 RAM 镜像都走 NCM 并完成板端校验，Android 至少进入 apexd / Boot HAL 阶段，随后回同机 Fastboot。探针与持续 CDC 控制台共用同一输入通道，未取到完整属性；不能将探针失败归因于 KeyMint 或某个安全服务。[034](../../evidence/los23/local-test-034-ncm-security-probe/) · [035](../../evidence/los23/local-test-035-ncm-console-probe/)

036 只将 `watchdog.open_timeout` 从 480 调为 1120 秒，恢复镜像 SHA-256 `60c56e2732776999c938c290c5083cd3e5bbc89637be2e9d4bfd06619ae7698b`。system、vendor、data 分别在 220.084、278.366、339.598 秒通过设备端解压校验，341.733 秒进入 Android 第一阶段 init。控制台停在 `stty -echo`，之后同机回 Fastboot。037 沿用相同镜像，主机探针缩短为 `echo`、`id`、`getprop`；CDC 确认收到命令并输出 `TB371FC_ANDROID_CONSOLE_BEGIN`，但 `id` 和结束标记均未返回，设备再次回 Fastboot。两轮均未记录 RCU stall、内核 panic 或看门狗预超时；返回原因仍未定。[036](../../evidence/los23/local-test-036-ncm-long-watchdog/) · [037](../../evidence/los23/local-test-037-short-console-probe/)

## test-041 / test-042：ramoops 实机诊断

test-036 的 `.config` 已包含 `CONFIG_PSTORE_RAM=y` 与 `CONFIG_PSTORE_CONSOLE=y`，缺项是 ramoops 设备树内存区。对同机 R108 `/proc/iomem`、OEM runtime DTB、候选 19 段 RAM 和 R108 kexec 窗口逐项审计后，在候选 DTB 的 `0x9e400000–0x9e500000` 加 1 MiB ramoops 区，记录区 64 KiB、console 区 512 KiB。该段在实测可用 RAM 内，不与 OEM 固定保留区或 `--mem-min=0xa4000000 --mem-max=0xae1fffff` 的 R108 kexec 装载区重叠；回删 DT 节点后，其余规范化 DTB 与基线一致。离线审计无保留区重叠。

041 recovery SHA-256 为 `db1037c0220f5b78cc3a1ce86fc73d2524ccfb776b31b8e115ea6fedb75c0748`，80,084,992 字节。首轮和同镜像再次启动都报告 pstore 可挂载，但没有历史记录。第二次启动的 R108 阶段记录 PMIC `Power-on reason: Triggered from Hard Reset and 'cold' boot`，`Power-off reason: Triggered from PS_HOLD`。这表明这条回 Fastboot 路径会冷启动；ramoops 的 RAM 记录没有跨越该路径，不能把挂载成功当成现场持久化成功。[041 真机日志](../../evidence/los23/local-test-041-ncm-ramoops/) · [无记录复测](../../evidence/los23/local-test-041-readback/)

042 沿用同一 RAM 区和内核，只增加将 ramoops/pstore 驱动日志、文件名与长度直接发到 CDC 的诊断输出。真机确认：`OF: reserved mem` 接受 `0x9e400000–0x9e4fffff`，`ramoops-1` 控制台启用，`pstore: Registered ramoops as persistent store backend`，并报告 `ramoops: using 0x100000@0x9e400000`。042 同镜像再次启动时 pstore 仍为空；R108 将上次复位报告为 PMIC Hard Reset + cold boot，关机原因 PS_HOLD。此路径会丢失 ramoops RAM 内容；保留它作为已验证的内核后端/暖复位诊断能力，但停止将其作为本机 Fastboot 冷启动路径的主要日志出口。后续重点转到实时 CDC 日志、断连前缓冲与 PMIC 复位原因的同步采集。[042 候选与复测日志](../../evidence/los23/local-test-042-ramoops-report/) · [042 复测](../../evidence/los23/local-test-042-readback/)
## test-043 / test-044：分别对照 Boot HAL 重试与 Wi-Fi CAPEX 解压

协作分支 [ec6ae09](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/ec6ae09210fa6deac280f2bb6499dd671a59c44f) 的 NCM 卸载轮在 Boot HAL 再次启动前就失去了 CDC。研究 test-042 的两轮最后均看到 Boot HAL 再次启动。把这两个行为拆成独立对照，共用 test-042 的 Linux Image、DTB、命令行、限速 NCM 和串口路径。

- test-043 只在 RAM vendor 的 `android.hardware.boot@1.1-service.rc` 添加 `oneshot`。第一次启动照常，Android init 不再安排退出后的自动重试，显式的 HIDL 接口启动仍可能发生。EROFS 读回审计覆盖 2,753 个路径的文件字节、链接、权限和扩展属性。打包读回除 vendor 清单外的 initramfs 成员均一致。镜像为 80,084,992 字节，SHA-256 `4947d6594ef918d923c24f40d23363395d6adc02347614e713a3a5c7571f4365`。[RAM vendor 制作脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-prepare-boot-hal-oneshot.sh) · [AOSP init 服务选项](https://github.com/aosp-mirror/platform_system_core/blob/android-16.0.0_r1/init/README.md#service-options)
- test-044 保持原 Boot HAL 配置，只在 RAM data 预置 Wi-Fi CAPEX 自带的 `original_apex`。离线读回核对签名包字节、SELinux xattr 和 ext4 完整性，板端仍由 apexd 校验公钥、版本和 verity 摘要。实机以 `Skipping decompression for /system/apex/com.android.wifi.capex` 为缓存被接受的判据。镜像为 80,084,992 字节，SHA-256 `df5359efb6889325c7c248c242f457829dcb66355bda3c79db6ccfd75562d2a8`。[RAM data 制作脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-prepare-wifi-apex-cache.sh) · [LineageOS 23 APEXd 实现](https://github.com/LineageOS/android_system_apex/blob/lineage-23.0/apexd/apexd.cpp)

Windows 先启动 [USB/ADB 观察器](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-watch-usb.ps1)，用 UTC 和单调时间记录设备枚举变化及当时已写入的第二阶段串口字节数。现有采集器单独占用 CDC，限制 NCM 为 8 MiB/s，Android 启动段保持被动采集。只读 USB 枚举能识别 CDC 消失与新 recovery 载体出现的时间；复位的发起方需要同时看到设备侧关机证据。

### test-043 真机结果

仅写同机 A 槽 `recovery_a`。第二阶段报告八核、6 个 UFS LUN 和 97 个受只读保护的块节点。system / vendor 板端校验分别在 244.809 / 306.938 秒通过，data 主机传完后设备按既定脚本通过校验门槛并在 366.649 秒完成 NCM 卸载和 CDC 重绑定。data 的单独校验行落在 CDC 重绑定的采集空窗。373.274 秒 Boot HAL 第一次启动，373.319 秒以状态 1 退出，init明确标识 `oneshot service`。373.435 秒 `earlyBootEnded` 返回 0，373.503 秒开始解压 Wi-Fi CAPEX，最后一条带内核时间戳的记录是 373.518 秒开始 `chattr +F /data/media`。未采到 Boot HAL 第二次启动、常规 APEX 激活、ADB、RCU stall、panic 或看门狗预超时记录。

主机在 05:38:01 UTC 观测到第二阶段 CDC 消失，约 18 秒后枚举出 R108，PMIC SID0 记录 Hard Reset / cold boot / PS_HOLD。采集器把设备带回同机 Fastboot。此次启动证明在禁用 Boot HAL 的自动重试时，原先的早期失联仍可复现；常规 APEX、采集尾部空窗与复位起因仍需区分。[043 真机、USB 时间线及哈希](../../evidence/los23/local-test-043-boot-hal-oneshot/)

### test-044 真机结果

system 和 vendor 分别在 232.493 / 295.839 秒通过设备校验，RAM data 通过原有校验门槛后在 359.586 秒完成 NCM 卸载。366.268 秒 `earlyBootEnded` 返回 0。366.330 秒 apexd 明确跳过 Wi-Fi CAPEX 解压，随后开始解压 `com.android.adservices.capex`。最后两条 CDC 消息是 371.152 秒 init 开始第二次启动 Boot HAL，未见该包解压完成、常规 APEX 激活、ADB、RCU stall、panic 或预超时。05:49:10 UTC CDC 消失，约 18 秒后回到 R108。SID0 仍报告 Hard Reset / cold boot / PS_HOLD，采集器随后带回同机 Fastboot。缓存通过了板端校验，失联仍出现在常规 CAPEX 处理窗口；单个 Wi-Fi CAPEX 解压不是复现的必要条件。[044 真机、USB 时间线及哈希](../../evidence/los23/local-test-044-wifi-apex-cache/)

### test-045 看门狗观察候选

基于 test-042 只修改 initramfs 的 `init`，三份 RAM 镜像与其他启动输入一致。只在 NCM 卸载后创建独立 tracefs 实例，把看门狗 ping、超时设置等事件实时写入 CDC，同时输出内核 boot ID 并补报重绑定前的三项校验已过。原有 CSD/IPI 跟踪和看门狗控制路径保持原配置。镜像为 80,084,992 字节，SHA-256 `4d956b1f4174c6d891f7d8d60a6793c5c27883044d0eabeeb1314a3e08f4a64c`。[采集脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-watchdog-trace.sh)

真机在 354.774 秒确认三份 RAM 镜像都通过设备端校验，并提交内核 boot ID。356.300 秒 `watchdogd` 的 `watchdog_set_timeout timeout=30` 成功，366.300 和 376.300 秒各有一次成功 ping。361.472 秒 `earlyBootEnded` 返回 0，apexd 在 361.754 秒开始解压 adservices，最后一条 Android 消息是 366.356 秒 Boot HAL 开始重试。成功 ping 的最后一条比 Android 日志晚约 10 秒。

把 354.774 秒的 CDC 重新绑定结果和主机当时记录的 05:57:14.932 UTC 对齐，05:58:06.066 UTC 消失约对应设备 405.908 秒。它比最后记录的 ping 晚约 29.6 秒，这个估算有 PnP 轮询和串口重绑定的误差，符合 30 秒超时。随后 R108 报告 Hard Reset / cold boot / PS_HOLD，设备回同机 Fastboot，ADB 未出现。证据支持看门狗在系统失去进展后执行了复位，仍缺让 ping 停止的原因和直接的 bark 记录。[045 真机与 watchdog 事件](../../evidence/los23/local-test-045-watchdog-trace/)

### test-046 完整 system CAPEX 缓存候选

test-044 跳过 Wi-Fi 解压后立即开始处理 adservices，因此改为一次预置该 system 的 24 个 CAPEX 内的原始签名 APEX。用 `protoc 3.21.12` 读取内外包的 ApexManifest，核对名称、版本和公钥，逐包读回 ext4 文件字节及 SELinux 标签，运行 `e2fsck -fn`。对照以 test-042 为基线，只有 RAM data 和 initramfs 的 data 摘要发生变化。板端仍须报告跳过解压，之后才判断常规 APEX 激活和认证 ADB。镜像为 80,084,992 字节，SHA-256 `8cc3e286537fef7780794e03b680293dbae60450feb33e25b3d5991b161bb04d`。[CAPEX 提取脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-extract-system-capex.py) · [ApexManifest 源码](https://github.com/LineageOS/android_system_apex/blob/lineage-23.0/proto/apex_manifest.proto)

真机 system / vendor 分别在 224.028 / 287.560 秒通过 SHA-256。158,011,760 字节 data 在 287.605 秒被设备接受，287.731 秒记录首个 TCP 数据块，随后主机写入超时。没收到 data 哈希，也没进入 Android。06:05:52 UTC 两个 USB 接口同时消失，约 18 秒后 R108 重现，随后回到同机 Fastboot。完整缓存仍未上机验收。[046 真机、NCM 错误和末态](../../evidence/los23/local-test-046-all-apex-cache/)

### test-047 看门狗预超时对照

只在 test-045 的 initramfs `init` 增加 `watchdog0/pretimeout` 写入和读回。设为 15 秒，保留 Android watchdogd 设置的 30 秒硬超时和 10 秒喂狗间隔。记录 sysfs 是否接受配置，并对照最后一次成功 ping、内核 bark 日志和主机观察到的 USB 消失。镜像已完成 boot v2 和同载荷读回校验，80,084,992 字节，SHA-256 `3bfadc2a1feedf66af5280510f938785aaa2a07e6a3d84bfbc980c126ea320a7`。[预超时片段](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-watchdog-pretimeout.sh)

真机通过三镜像校验和 `earlyBootEnded`，但 initramfs 打印 `WATCHDOG_PRETIMEOUT_UNAVAILABLE`。固定的 6.18.64 内核把 `pretimeout` 注册成只读 sysfs 属性，应由 `WDIOC_SETPRETIMEOUT` 设置，sysfs 用作读回。此次未改变实际 bark 窗口。watchdogd 在 CPU0 成功设置 30 秒并持续喂狗至 375.970 秒。按重新绑定与断开的 USB 时间对齐，最后一次成功 ping 后约 29.8 秒 CDC 消失。设备再次枚举 R108 后回同机 Fastboot，ADB 未出现。与 test-045 在 CPU7 的时间线相符。[内核接口](https://github.com/gregkh/linux/blob/v6.18.64/drivers/watchdog/watchdog_dev.c) · [047 真机与时间线](../../evidence/los23/local-test-047-watchdog-pretimeout/)

### test-048 完整缓存传输顺序对照

复用 test-046 原始与压缩的三份 RAM 镜像，只把 initramfs 中的镜像请求顺序改为 data → system → vendor。打包后逐项比较 Image、DTB、cmdline、排序后的镜像清单和 initramfs 成员。优先观测同一份 158 MB data 在 system 和 vendor 尚未分配页时能否通过板端 SHA-256，再看 Android 中 24 个缓存是否被接受。主机使用协作 `0d4ee16` 上的 [采集器改动](../../host-work/session-helpers/2026-11-28-codex/los23-local/test-043-host.patch)，允许设备按清单逐一请求，8 MiB/s 限速和 Android 被动采集仍然适用。镜像为 80,084,992 字节，SHA-256 `6fab2f72351fd079ee177dc4c9f3f1a7671696384c5b6f526bdb35e16f8f4dde`。

data 在 80.519 秒、system 在 308.986 秒通过板端 SHA-256。第三份 vendor 在 311.002 秒被接受，311.164 秒收到首个 TCP 数据块，随后发送超时，未取得 vendor 校验或 Android 启动证据。06:25:57 UTC CDC/NCM 消失，约 18 秒后 R108 恢复枚举，采集器把设备带回同机 Fastboot。test-046 和 test-048 的超时随第三份传输改变了文件名。这个对照支持检查接收轮次、已驻留的 RAM 页、USB gadget 与解压/写入流水线，尚无法区分这些路径。[048 真机、USB 时间线与哈希](../../evidence/los23/local-test-048-data-first/)

### test-049 看门狗 ioctl 候选

基于 test-045 的同一内核和三份 RAM 镜像，在 Android 接管 PID 1 前，用短时打开的 watchdog 文件描述符查询 `WDIOF_PRETIMEOUT`、设置和读回 15 秒，退出时关闭描述符。读取 sysfs 确认数值，再让 Android 原生 watchdogd 设置正常的 30 秒超时与 10 秒喂狗间隔。首次打包发现新增成员改变了后面成员的 CPIO inode 编号。将 helper 排到文件清单末尾后，r2 解包逐项比较确认只新增该 helper 并修改 `init`。镜像已完成离线验收，80,347,136 字节，SHA-256 `1f79eed75db536cfb3d6668ff84b4b14bbdb0ba59bf9413b9a40c69d29017989`。[ioctl 工具](../../host-work/session-helpers/2026-11-28-codex/los23-local/tb371fc-set-watchdog-pretimeout.c)

真机三份 RAM 镜像通过校验，360.134 秒确认通过标准 ioctl 设置并读回 15 秒，原生 watchdogd 仍在 361.658 秒成功设为 30 秒硬超时。366.852 秒 `earlyBootEnded` 返回 0，最后一次成功 ping 为 381.658 秒。以 USB 重绑定对齐，约 29.7 秒后主机观测到 CDC 消失。未收到 bark、RCU stall 或 panic，随后回同机 Fastboot。15 秒是 Android 接管前的读回值，仍需核对接管后的实际预超时阈值及 IRQ 是否送达。[049 真机](../../evidence/los23/local-test-049-watchdog-pretimeout-ioctl-r2/)

### test-050 NCM 接收诊断候选

沿用 test-048 的 data → system → vendor 顺序、相同镜像和哈希。每 5 秒从 procfs 读取可用内存、shmem、slab、脏页、上下文切换总计和 NCM TCP 队列。接收器仅在该候选额外打印每 16 MiB 已写入解压管道的字节数，在 NCM 卸载前停止采样任务。解包对照仅变更 `init` 和接收器两个成员。已完成离线检验，80,084,992 字节，SHA-256 `0a79c3522b7c90cc9ba9fb26147b8042edba29508b79ec27300158d029a00e4c`。[NCM 采样片段](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-ncm-observe.sh)

050 r2 在上述基础上增加每份镜像校验前后的 tmpfs 实占、NCM 网卡 RX 统计与新近内核错误摘录。保持阶段和载荷不变。有效 r2 镜像为 `ef4d4fdee56e288fdc252de248176b8d9e28d9fb4c3ffa8781fec2158e6a57c3`。

050 r2 真机通过 data / system。system 校验后 tmpfs 已用 2,916,168 KiB（62%），剩余 1,794,232 KiB。vendor 开始后板端接收器在 344.315 秒报告至少 234,881,024 字节进入解压管道。348.061 秒的最后一次采样显示可用内存 3,775,120 KiB、TCP 接收队列 1,341,408 字节、RX errors=0 / dropped=4，drop 数量与 vendor 传输前一致。随后主机超时，CDC 采样也停止，未取得 vendor SHA-256 或 Android 启动证据。设备回同机 Fastboot。已用量和最后可用内存不足以支持 tmpfs 饱和，具体阻塞路径仍需观察。[050 r2 真机](../../evidence/los23/local-test-050-ncm-observe-r2/)

### test-051 两份小载荷加原 vendor

前两份各 1 MiB，第三份仍为 048 的 388,797,253 字节 gzip vendor，走相同 CDC 协商、NCM 接收、解压、稀疏写入、设备端 SHA-256 的路径。通过后返回 Fastboot。051 r2 镜像 SHA-256 为 `f2bc5cdf6c79c1a2270d685ebda2c0fa27cecbbd1c3d32dc83bb42a0525c7498`。

真机前两份均通过，第三份 vendor 在 65.726 秒通过，另收 `NCM_FIXTURE_OK` 并回同机 Fastboot。此时 tmpfs 用量 513,080 KiB（11%），可用内存 6,544,500 KiB，网卡 RX errors=0 / dropped=4。第三次连接能在前两份负载很小的情况下完成。继续用完整载荷的 050 r2 区分累计流量、驻留内存和其他时序因素。[051 真机](../../evidence/los23/local-test-051-ncm-fixture-r2/)

### test-052 microSD 只读探针

当前 DTB 的 `mmc@8804000` 含同机范围内的供电、卡检测和红驱动器参数，原候选为 disabled。052 保留 GPIO/供电和 Linux Image，启用 SDCC2 并限制在 25 MHz，并禁用 1.8 V 切换，保留原厂 UFS 只读防护和 CDC。用同一构建目录编译原配置下的 `sdhci-msm.ko`，核对 vermagic、模块依赖和 Image 原有哈希。只重新打开 SDCC2 路径下类型为 SD 的唯一块节点，置只读后对卡的头 1 MiB 重复读取并比较 SHA-256，随后回 Fastboot。镜像离线验证通过，80,261,120 字节，SHA-256 `f24cb2fc2990fd380b21e732a9e4f509e88a8eb445936fcd4891e772d3659038`。[SDCC2 走线证据](../../evidence/dtb/2026-11-20-sdcc2-wiring.md) · [探针](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-sdcc2-readonly-probe.sh)

052 真机在 2.692 秒记录卡检测 GPIO，2.740 秒注册 `mmc0: SDHCI controller on 8804000.mmc ... using ADMA 64-bit`。25 秒内未出现 SD 块设备，是否已插卡未现场确认。回到同一设备 Fastboot，只验证了控制器和驱动能够工作到注册阶段。插卡后复用同一载荷，读取两次卡头并比较摘要。后续只需一次把只读 system/vendor 原镜像和压缩 data 放到卡中，合计约 3.37 GB。FAT32 能容纳这三个文件和当前内核可读取，保留实体 UFS 只读。[052 真机](../../evidence/los23/local-test-052-sdcc2-readonly/)

用户插卡后重跑同一 052。控制器识别高速 SDXC，`mmcblk0` 为 122,138,624 个 512 字节扇区。卡保持只读，头 1 MiB 的两次读取 SHA-256 一致。设备回同机 Fastboot。[插卡实机结果](../../evidence/los23/local-test-052-with-card/)

### test-053 分块 NCM 与断线恢复

沿用 050 r2 的完整载荷与顺序。按固定 8 MiB 分割原始 gzip 字节流，打包器核对各流原 SHA-256，initramfs 保存每块大小及摘要。每块用独立连接，设备验证后才将数据追加给同一个解压管道。失败时公布相同序号，当前启动内可重传该块，最多三次。设备最终仍核对完整 raw 镜像，冷复位后 tmpfs 进度消失。候选 80,093,184 字节，SHA-256 `31836526b79a1564d246f438b73ce6e49c6f7fdda4ce26e054cefe6582b878b5`。主机取协作分支 `0d4ee16` 应用 [053 采集器补丁](../../host-work/session-helpers/2026-11-28-codex/los23-local/test-053-host.patch)，可设置 `TB371FC_VERIFY_SHORT_CHUNK=data.00001`，第一次故意只发 32 KiB，以真机第二次接收及完整 data SHA-256 验证续传。

旧 4.19 下游修复 `79d300d` 以原厂 DTBO、绑定和 PHY 日志确认 PS5169 的使用情况，保留为 USB3 / DP / 正反插参考。当前 6.18 候选 DTB 校验要求 `dr_mode=peripheral`、`maximum-speed=high-speed` 和主 USB2 PHY，NCM 在 Android 之前超时。旧 ADB WinUSB 路径和 FunctionFS 重置与本轮 NCM TCP 路径分别验证。后续改动 USB3 或 DP 时，按当前 QMP 布局和 Type-C 驱动接口核对旧寄存器表和信号时序。[当前 DTB 校验](../../scripts/verify-tb371fc-linux618-source.py)

### test-054 / test-055 microSD 启动载荷和准备流程

054 保持 046 的三份镜像摘要。system 和 vendor 以只读 loop 直接从卡上读取，data 压缩镜像从 SD 展开到 tmpfs。三份镜像按 recovery 内部的不可变 SHA-256 清单验收后，才进入 Android PID 1。054 recovery 80,261,120 字节，SHA-256 `93a388d0a47a6c4655605881f576ea988978345e45ef11dc4e56dbe554f40ccf`。[SD 载荷装载器](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-sdcc2-load-android.sh)

055 专用于已授权清理的测试卡。先比对 SDCC2 物理路径、容量和 052 的头部指纹，随后将此卡作为唯一 USB Mass Storage LUN 向 Windows 导出。Windows 再锁定 0107 设备的父节点与容量，格式化卡上的 8 GiB FAT32 分区，复制三个文件并逐文件回读验证，卸载后才向 CDC 通知完成。保留内部 UFS 只读。055 recovery 80,261,120 字节，SHA-256 `f10a0838f680463f108e2572766896ef074bfdd797e7486cf8c68c73abfdcd55`。主机用 [055 补丁](../../host-work/session-helpers/2026-11-28-codex/los23-local/test-055-host.patch) 从协作基线 `0d4ee16` 接手 CDC。[Windows 准备脚本](../../host-work/session-helpers/2026-11-28-codex/los23-local/los23-populate-sd.ps1)

055 真机成功导出卡并清除旧分区。Windows 清理后仍显示 GPT，但分区总数为 0，因此在空表上直接建 8 GiB FAT32。主机完成前两项复制后，在写 `data.gz` 时 USB 断开，随后设备回同机 Fastboot。052 再次只读核对同容量的卡，内核只看到 `p1`，头部新指纹两次一致。056 保持清理后的分区，只重传未通过 SHA-256 的文件，已验证文件直接复用。056 recovery 80,261,120 字节，SHA-256 `9dba29ddd973e0692ea76023c0a5b71649e8d82c6b3945ee90d7f9f75c72f073`。[055 首次写卡](../../evidence/los23/local-test-055-sdcc2-export/) · [格式化后只读复核](../../evidence/los23/local-test-052-card-after-format/)

056 续写时 data 和 vendor 通过卡端 USB 导出的回读 SHA-256 校验。已有 system 文件读回后未通过校验，重写时再次出现 USB 错误 433 和设备断开，未完成卸载握手。设备随后经 R108 回到同机 Fastboot。旧分区已清除，FAT32 分区已验证，启动载荷尚未齐备。下一步使用独立读卡器补齐文件并做完整回读，再把卡插回平板。[056 实机证据](../../evidence/los23/local-test-056-sdcc2-export-resume/)

独立读卡器核对卡容量、头 1 MiB 指纹及 FAT32 卷后，从主机重新写入 system，复用已校验的 vendor 和 data。刷新卷后，三份文件均通过完整 SHA-256 回读，Windows 卸载卷，平板保持同机 Fastboot。卡插回平板后先运行 054，记录板端镜像校验与 Android 启动。此对照同时改变大镜像传输和 system/vendor 的 loop 后端，判读时保留这一差异。[读卡器回读结果](../../evidence/los23/local-test-054-microsd-reader/)

054 真机从 microSD 识别 FAT32 p1，保留 6 个 UFS LUN 与 97 个内部块节点只读。system 和 vendor 分别于 230.245 秒、274.347 秒通过板端 SHA-256。此后未收到 data 完成解压、SHA-256 或 Android 首阶段标记。主机看到 CDC 断开，R108 报 Hard Reset / cold boot / PS_HOLD，设备自动回同机 bootloader Fastboot。当前无证据判定 data 解压卡住还是启动被提前复位。057 用同一镜像按 data → system → vendor 验证，并在 data 解压期间记录进度，区分解压问题与累计 I/O 或启动时限。[054 实机](../../evidence/los23/local-test-054-sdcc2-android/)

057 固定 054 的 Image、DTB、cmdline 和三份镜像内容，将校验顺序改成 data → system → vendor。在 data 解压期间加串口进度。可用 RAM 在采样期间保持约 6.3 GiB，37.516 秒进入 data 哈希，75.327 秒校验通过，301.806 秒 system 校验通过。第三份 vendor 校验未完成，CDC 断开并经 R108 冷启动回同机 Fastboot，未进入 Android。054/057 共同证明这条复位路径不需要 NCM 大载荷传输，也不需要把 system 或 vendor 写进 tmpfs。现有日志无法认定具体复位源。057 SHA-256 为 `ee52d00a0afde9048c77d1f0ff4d79c0fb4e817b1d32acc103bd1eff3ae526d2`。[057 实机](../../evidence/los23/local-test-057-sd-data-first/)

058 为只改 SD 频率上限的候选，保持 `no-1-8-v` 和只读守护，Image、initramfs、cmdline 和镜像清单与 057 一致，SHA-256 `43552f4724e28fd0a510b889c450f35e4c100bedc41b15c40ad047b3ab78af3d`。059 沿用 058 的 DTB，在各镜像验证阶段采样 tmpfs 余量、可用内存、运行时间、SD 读取扇区和驱动公开的看门狗状态。取不到的字段保留为 `unavailable`。[Linux MMC 设备树绑定](https://github.com/gregkh/linux/blob/v6.18.64/Documentation/devicetree/bindings/mmc/mmc-controller-common.yaml)

059 的 recovery SHA-256 为 `eac3bb9de0e487a4c2720f6565cb76cd49c4e155ac125f22182d547f8e73b06e`。50 MHz 上限候选在 73.510 秒通过 data、190.282 秒通过 system，system 哈希时间约 117 秒，之前约 226 秒。启动 vendor 校验时 tmpfs 剩余 4,382,924 KiB、MemAvailable 为 6,683,808 KiB。watchdog0 timeout 为 30 秒，sysfs state 为 inactive，此项反映 WDOG_ACTIVE，不能反推出物理看门狗未运行。驱动未公开 timeleft。随后在 vendor 校验期间冷复位并自动回同机 Fastboot。没有观察到 OOM、ENOSPC、SD I/O 错误或 Android 首阶段标记。[059 真机](../../evidence/los23/local-test-059-sd-health/) · [Linux 看门狗 sysfs](https://github.com/gregkh/linux/blob/v6.18.64/drivers/watchdog/watchdog_dev.c)

060 保持 059 的 Image、DTB、cmdline、完整 data 校验与只读存储设置。电脑已经验证此卡的完整 system/vendor SHA-256，候选改为板端核对文件长度和每份三处各 1 MiB 的哈希再直接建立只读 loop，检验省掉开机前连续读盘后 Android 是否能启动。它是定位用的候选。板端样本与完整板端哈希在日志中使用不同标记。060 镜像 80,261,120 字节，SHA-256 `ce2859a0e0682e249e2591f2a4d8a6363b0c13c8dfaaeb843a962d226a29f643`。

060 真机在 74.882 秒完成所需载荷检查并开始 Android 首阶段，76.193 秒进入第二阶段。data 完整哈希通过，system/vendor 通过长度及各三处样本，保持卡只读。84.842 秒 `earlyBootEnded` 返回 0，85.139 秒常规 apexd 完成 44 个包激活，BPF loader 成功。87.381 秒进入 `zygote-start`，同步等待 `update_verifier`。已证实 AIDL Boot Control 无 VINTF 声明，客户端随后等待旧 HIDL，供应商进程反复以状态 1 退出。观察期 ADB 未出现，现场按键回到同机 bootloader Fastboot。[060 真机](../../evidence/los23/local-test-060-sd-host-verified/) · [Android 16 init 启动顺序](https://android.googlesource.com/platform/system/core/+/refs/tags/android-16.0.0_r1/rootdir/init.rc)

061 保留同一内核、命令行、SD 流程和 Android 镜像，只在测试 DT fstab 添加与原 ramdisk 一致的 system/vendor 条目，另加 64 KiB RAM 后端的 raw `/misc`，供现有 Boot Control HAL 初始化。Android 首阶段跳过 emmc 类型挂载，bootloader_message 可从默认 fstab 找到节点。镜像经解包和两阶段清单比较，只动第二阶段相关 DT 节点和 init，SHA-256 `65d53cae9e9e5a374eb87357c8c61cfce894be1de18a635a457c1cf618b4e6a6`，80,261,120 字节。读到 HAL 注册和 `update_verifier` 结束后再验 Zygote 与 ADB。[AOSP Boot Control 实现](https://android.googlesource.com/platform/hardware/interfaces/+/09d70a56f4002f7577469cfa6dd9a9b39e6fa291/boot/1.1/default/boot_control/libboot_control.cpp)

061 真机在 68.849 秒完成 data 全量和 system/vendor 分段校验，刚进入新 RAM misc 的准备区间便自动回同机 Fastboot。未出现 RAM misc 成功标记和 Android 首阶段。解包确认 061 init 试图从 /dev/zero 分配临时镜像，但此 initramfs 只打包 console、kmsg、null 和 loop0–2。062 在早期创建一个私有零源字符节点，并从 sysfs 读取 loop3 major/minor，失败时先直接输出 CDC 再回退。061 仍未检验 Android 对 RAM misc 的反应。[061 真机与 initramfs 节点](../../evidence/los23/local-test-061-sd-volatile-misc/)

062 真机在 74.853 秒验证 `/misc` 由 RAM 的 loop3 提供，保留全部实体 UFS 节点只读。87.815 秒 `update_verifier` 使用 HIDL 1.1 的 IBootControl，报告 fixture 的槽位状态为未确认，随后退出 0。87.861 秒 Zygote 启动，随后 SurfaceFlinger、adbd 启动。原厂 QTI Composer 在 94.294 秒首次 SIGSEGV，init 随即停止 SurfaceFlinger，后续触发 Zygote 重启。未验收 `sys.boot_completed` 或可见桌面。[062 真机](../../evidence/los23/local-test-062-sd-volatile-misc/)

062 的 `sys.usb.ffs.ready=1` 已触发。板端 `UDC none` 返回 EBUSY，后续 FFS symlink 失败，主机只看到 CDC。Linux 6.18.64 的 configfs 只将空值识别为 UDC 解绑，Android 通用内核 6.18 另外识别 Android init 使用的 `none`。063 将单独验证此兼容改动，先取得认证 ADB 和图形崩溃堆栈。原厂 Composer 的 SIGSEGV 已实测，具体驱动调用现场仍待补齐。[Linux 6.18.64](https://github.com/gregkh/linux/blob/v6.18.64/drivers/usb/gadget/configfs.c) · [Android 通用内核](https://github.com/aosp-mirror/kernel_common/blob/android17-6.18/drivers/usb/gadget/configfs.c)

062 到采集窗口末仍见 Composer / SurfaceFlinger / Zygote 重启循环，Windows 未观察到 ADB，在约 19 分钟的设备侧到期窗口自动回同机 Fastboot。063 已在独立 WSL ext4 输出目录构建完成，.config 与 062 相同，同次编译生成 Image、sdhci-msm.ko 和 Module.symvers。回读核对 063 沿用 062 的 cmdline、DTB 和相同 Android 载荷，仅 Image 和同次构建的 SDCC2 模块改变。063 recovery 是 boot v2，80,261,120 字节，SHA-256 `c4a744ab3703bb6a48c249ab444e0289b4cb36d9e9c30eed026bb11fb265cd4e`。先运行实机 USB 重枚举与正常 ADB 认证。

063 真机 Android 16 在同一 microSD 载荷上完成 Boot Control 和 APEX，回移 ACK 的 UDC none 后重新枚举为 1d6b:0106。Windows 原生 ADB 后端未枚举，PnP 将父设备绑定为 winusb.inf。用独立 Windows ADB server TCP 5038 与 ADB_LIBUSB=1 成功看到 TB371FC-LINUX618-DIAG 为 device。shell 实测内核 6.18.64、SDK 36、ro.adb.secure=1、SELinux permissive、FFS ready=1，实际 UDC 为 a600000.usb。FFS ep0–2 属主均为 shell:shell。已取得 dmesg、logcat 和 tombstone 摘录。Linux 检查 97 个 UFS 块节点均只读。实测 `adb -P 5038 -s TB371FC-LINUX618-DIAG reboot bootloader` 返回同机 Fastboot。Windows 同时保留 ACM 与 ADB 的接口枚举另需验证。[063 ADB 及回退证据](../../evidence/los23/local-test-063-android-configfs/)

同一 063 启动在经核对的 RAM /data 传输匹配内核的两份面板模块。先加载 tb371fc-ktz8866，再加载 panel-novatek-nt36523。Android 出现 card0、renderD128，DSI-1 为 connected、2944×1840，背光实际回读 128 → 512 → 128。原厂 Composer 在 DRM 节点出现后仍复现空指针 SIGSEGV，回溯到其 main.cfi+2192，Zygote/SurfaceFlinger 继续重启，sys.boot_completed 未置位。该轮不包含桌面或 Android GLES 验收。下一路是 Android 16 对齐的 drm_hwcomposer、minigbm 与 Mesa，继续保留同机 Linux 已验的面板、背光、GPU固件和模块链。

063 通过 ADB 回 Fastboot 后复用已刷 recovery，再完成一次独立 R108 冷启动与 microSD 引导。91.93 秒取得 SDK 36、ro.adb.secure=1、ADB shell、FFS ready、boot ID 与 RAM /data 证据。随后再次从认证 ADB 回到 <DEVICE-SERIAL> bootloader Fastboot。Android USB 认证与回退两次通过，框架和桌面仍待图形链。[063 复测](../../evidence/los23/local-test-063-android-configfs/repeat-adb-identity.txt)
