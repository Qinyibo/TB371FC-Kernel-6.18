# 2026-11-29 云端复现与本机验收

本轮使用旧 SSH 构建机和本机 `device01`。北京时间执行当日首次分支同步，核对了以下分支树及 [第一阶段跟踪 Issue](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1)。

| 分支 | 同步时的提交 | 结果 |
| --- | --- | --- |
| `collab/twrp-pstore-readback` | `0d4ee1644c88a358a2145eb7a025097c2b113be4` | 本轮协作基线，包含本机 test-012 和迁移前记录 |
| `exp/native-display-6.18` | `9ae8564d2bb961dc32ed95da5c4d776c1bf8749f` | 与上次同步一致 |
| `exp/linux618-source-rebuild` | `8df2a0de28ba14b8af6a5f310c13847fa472f76b` | 自 `519686f` 新增 14 笔，含软件安全服务、CSD 和 6.12 对照 |
| `exp/android16-6.12` | `c09f2734e3d7eb74d4f5e4145d576ed302607e89` | 与上次同步一致，属于 ACK 集成线 |

研究分支的 test-022 确认 SDK 私有库解析及 KeyMint、Gatekeeper、`android.security.maintenance` 注册，随后 init 堆栈停在 `csd_lock_wait`。test-023 通过三份 RAM 镜像校验和 `earlyBootEnded`，在常规 APEX 解压阶段报告 CPU 3、4 的 RCU 停滞，未得到 CSD 目标核。test-024 使用官方 Linux 6.12.114，两轮分别停在 bootstrap APEX 的 loop 预分配与 32 位 BoringSSL 自检；均未到达 test-023 的故障阶段。test-025 加入 IPI/CSD 追踪，研究分支目前记录为离线打包。ADB 和框架启动仍待验收。[研究分支交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/8df2a0de28ba14b8af6a5f310c13847fa472f76b/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

接续时通过 GitHub 核对到研究分支新提交 `c64f9ae`、`643e108e0ea41bea42856be7da43e46db33af63c`。test-025 的两轮真机均通过三份 RAM 镜像校验和 `earlyBootEnded`。被动轮在 Wi-Fi CAPEX 开始解压后继续到 `vendor.boot-hal-1-1` 第二次启动，随后回到同机 Fastboot。两轮均未观察到 ADB、panic 或 ftrace 转储。test-026 预置了原始签名 Wi-Fi APEX，test-027 仅增加 `maxcpus=1`，两者在该提交均为离线候选。本机首轮保留八核与原始 RAM data，并以被动串口采集对照 test-025。[最新研究交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/643e108e0ea41bea42856be7da43e46db33af63c/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

研究分支随后在 `081d50bcd580b4ea62b548810c420f0fb53314cb` 发布 test-026 真机结果。三份镜像通过校验，SELinux 编译开始后约 19 秒出现硬件看门狗预超时（内核计时 359.232 秒）。未到达 Android 第二阶段，因而 Wi-Fi APEX 缓存接收仍待验证。该提交里的 test-027 仍待真机验证。[test-026 串口摘录](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/081d50bcd580b4ea62b548810c420f0fb53314cb/evidence/los23/local-test-026-wifi-apex-cache/stage2-excerpts.txt)

研究分支 `ce327472ecba09e78074d314fd9207f2de9fbc3e` 补录 test-027 真机。仅 CPU0 在线时通过 `earlyBootEnded`，APEX 解压推进到 permission，随后由 R108 载体记录到 PMIC Hard Reset 与冷启动。该轮依然缺少 ADB、RCU stall 和看门狗预超时证据，具体复位来源待确认。test-028 保持八核，仅在 RAM vendor 预置匹配的 SELinux 策略，当前提交记录为离线打包。[test-027 与 test-028 交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/ce327472ecba09e78074d314fd9207f2de9fbc3e/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

## test-012 云端重打包与本机只读验收

云端沿用 `native-test-010-apex-label` 的载荷与天马历史打包环境。在独立目录中以硬链接副本提供上一轮打包输入，运行 [原打包脚本](../scripts/los23/native/build-test-011.sh) 的 `--retain-watchdog`。输出的 recovery SHA-256 为 `247e7908816b29398fc98b2522a7c935895119d70621e5142e53ee382d86fd34`。内核 Image、DTB、initramfs 和命令行均与原本机 test-012 一致。本机用 [第二阶段载荷提取脚本](../scripts/extract-tb371fc-qemu-inputs.py) 独立解包原镜像，四项 SHA-256 全部通过。[复现记录](../evidence/2026-11-29/cloud-resume/test-012-reproduction.txt)

本机 ADB 匹配已登记的 `device01`，系统为 C15 `OPD2413_15.0.1.801(CN01)`，启动槽 A。只读检查 `recovery_a` 为 104,857,600 字节，回读 SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`，与同机回退镜像一致。本轮设备验证覆盖身份、启动槽和恢复分区回读。test-012 的启动证据仍来自 [11 月 28 日真机轮次](../evidence/los23/test-012-retained/)。

## test-025 复现输入

固定的研究分支给出了 [test-025 镜像清单和哈希](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/tree/8df2a0de28ba14b8af6a5f310c13847fa472f76b/evidence/los23/local-test-025-ipi-trace)。当前 SSH 历史目录和迁移归档保留 test-012；其 DTB、initramfs、system、vendor、data 与 test-025 清单逐项都不同。GitHub Release 仅提供此前的 11 月 21 日诊断产物，Actions 无归档。研究分支交接所指的 test-023 载荷与 test-025 镜像在协作者的 Windows／WSL 会话目录。

用户确认复现目标是研究分支的诊断方法。本轮候选 `device01-ipi` 使用本机天马／Adreno DTB、同机 R108 载体和重新生成的 LOS 载荷。使用候选自己的 SHA-256 和运行记录与上游对照。原始厂商镜像、恢复分区备份和云端大产物按项目规范留在私有存储。

## device01-ipi 构建入口

- [CSD 内核构建](../scripts/los23/native/build-csd-cloud.sh) 从 Linux Stable `fd7cfd39c88596fec816639ad83cbf3e9d316372` 的干净树依序应用 [天马有效补丁](../patches/archive/2026-11-28/tianma-effective.patch) 与 [看门狗补丁](../patches/archive/2026-11-29/qcom-wdt-arm-at-probe.patch)。配置以 [协作分支 023](../configs/los23/kernel-023.config) 为底，内建 EPSS L3 和 CSD 等待调试。看门狗补丁来自 [固定研究分支](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/8df2a0de28ba14b8af6a5f310c13847fa472f76b/host-work/session-helpers/2026-11-28-codex/los23-local/qcom-wdt-arm-at-probe.patch)。
- 使用 [vendor 构建脚本](../scripts/los23/native/prepare-soft-security-vendor.py) 的 `--sdk36-runtime`，基于 4.19 vendor B 与官方 SDK 36 ARM64 vendor 输入。EROFS 完整回读并核对 xattr、原策略内容及 SDK 私有库符号。
- 在历史 test-010-apex-label 的 system 载荷上应用研究分支的 [ADB 构建脚本](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/8df2a0de28ba14b8af6a5f310c13847fa472f76b/host-work/session-helpers/2026-11-28-codex/los23-local/los23-prepare-authenticated-adb.sh)。仅使用本机 ADB 公钥，保持 ADB 认证。data 沿用该轮独立的 RAM ext4 输入。三份载荷同时保存 raw 与 gzip 摘要。
- [R108 IPI 候选打包脚本](../scripts/los23/native/build-ipi-cloud.sh) 复用同机板级 DTB 和只读守护程序。按上游方法使用早期内核续喂、USB NCM 与限速传输、CSD/IPI 事件、每核 32 KiB 跟踪缓冲和 RCU 停滞 panic。MAC 固定为 USB 链路本地地址，由板端 BusyBox DHCP 为本机 USB 接口分配 `192.168.237.1/30`。候选命令行使用 permissive 诊断模式，系统与 vendor 均由 RAM 提供。运行前使用 [采集器](../scripts/los23/host/test-native-los.py) 核对同机 recovery 备份与载荷哈希。

首次重建使用 Ubuntu 22.04.5、Linux 5.15.0-161、XFS、Clang/LLD 21.1.8、AArch64 GCC 12.3.0 和 gzip 1.10。内核以 `ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/`、`-j40` 构建 Image，输出目录独立，`KBUILD_BUILD_TIMESTAMP=2026-11-28 00:00:00 UTC`。增量编译时保留该轮的 `source/` 与 `out/`。[有效配置](../evidence/2026-11-29/cloud-resume/csd-kernel.config) · [相对基线差异](../evidence/2026-11-29/cloud-resume/csd-config.diff)

本机使用 macOS 15.8.2、Python 3.12、pyserial 3.5、Platform-Tools 37.0.3。system 以旧本地镜像解压后 SHA-256 `fbbfe5bea432f0df8277f93fd94434c0b5d784f6e220ecc395ada4d9ed247e3d` 为基线，通过 SSH 取 12 个变更的 4 KiB 块，复原出的 raw SHA-256 `cdc5951d485e078e5bbf612ab541afdbbeae1438ce5ff3372d65c51ca0ea85e5` 与云端一致。macOS 重压后的 gzip 使用本机的传输清单。vendor 从 SSH 传入，data 复用本地缓存。构建和采集器修改同步在 `6357e1ef7265b9ad90dbaab3631be4c1666809de`，限速和串口采集逻辑沿用研究分支的 [主机补丁](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/8df2a0de28ba14b8af6a5f310c13847fa472f76b/host-work/session-helpers/2026-11-28-codex/los23-local/test-013-host.patch) 及 [板端接收器](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/8df2a0de28ba14b8af6a5f310c13847fa472f76b/host-work/session-helpers/2026-11-28-codex/los23-local/tb371fc-cdc-receive.c)。

旧 SSH 会话的打包等待超时后继续执行，首次打包报 `sha256sum: android-image.sha256: No such file or directory`。当时内核仍在编译。接续使用原 `csd/source` 与 `csd/out`，等待包含配置与 Image 的完整两项清单后再打包。云端与本机完整配置均为 `8e3ebb72afa2144ea42f6db18ef5cdbd562c7e01cc4de533fb4811a38ed37dae`。本机重压后的 system 长度由主机通过 CDC 协商，板端仍校验相同的 raw SHA-256。

云端完成链接和打包，生成 80,105,472 字节的 boot v2 recovery，SHA-256 为 `a94f7780ae2e2a4a6f9fdeb27f6d000126590aa99fd8762bcaf3d36540b7e06a`。云端独立解包并逐字节核对 Image、DTB、initramfs 和 cmdline。本机通过 SSH 取回 recovery 并验证整镜像摘要及有效配置。Clang 将 `csd_lock_wait_toolong` 内联，重建脚本改用实际链接产物的 CSD 等待入口、命令行参数注册和五个 IPI/CSD tracepoint 验收。[构建输出、符号与产物清单](../evidence/2026-11-29/cloud-resume/device01-ipi/)

## device01-ipi 被动真机轮次

**PARTIAL**，2026-11-29 北京时间 10:38:48–10:47:06。设备 `device01`，bootloader 报告 `spinel`、A 槽、已解锁，`recovery_a` 容量 104,857,600 字节。内核 `6.18.64-tb371fc-android16-firststage`，源码基线 `fd7cfd39c88596fec816639ad83cbf3e9d316372`，包装与采集脚本取自 `6357e1ef7265b9ad90dbaab3631be4c1666809de`。[有效配置](../evidence/2026-11-29/cloud-resume/csd-kernel.config) · [镜像与载荷摘要](../evidence/2026-11-29/cloud-resume/device01-ipi/)

采集器以 `device01-ipi-passive-103848 --ncm --pace` 执行。启动前验证原 recovery 回读、同机备份、候选与载荷摘要。Fastboot 客户端预读 `super` 返回 `unknown command`，`recovery_a` 写入与 recovery 重启均返回 OKAY。R108 经 CDC 触发 kexec。macOS 通过板端 DHCP 获得 USB NCM 地址，使用 8 MiB/s 上限推送 RAM 镜像。Android 阶段全程被动采集 CDC，另记录主机侧 ADB 枚举。[Fastboot 前置记录与采集日志](../evidence/2026-11-29/cloud-resume/device01-ipi/)

| 内核时间 | 实机证据 |
| --- | --- |
| 2.675 s | 6 个 UFS LUN、97 个实体块节点受只读保护 |
| 219.836 / 276.109 / 337.337 s | system、vendor、data 分别通过板端 SHA-256 |
| 339.866 s | 进入 Android 第二阶段 |
| 346.298 s | Boot HAL 首次退出，状态 1 |
| 346.319–346.322 s | Gatekeeper、SharedSecret 和软件 KeyMint 实例通过 VINTF 查询 |
| 346.433 s | `earlyBootEnded` 退出，状态 0 |
| 346.509 s | 常规 apexd 开始解压 Wi-Fi CAPEX |
| 351.264 s | Boot HAL 第二次启动，串口最后一条带时间戳的消息 |

本机复现了研究分支 test-025 被动轮的最后可见阶段。串口随后重新枚举为 R108，载体出现新的 boot ID，PMIC SID0 记录 `Hard Reset`、`cold` 及 `PS_HOLD`。采集器按既有流程从载体请求回到同机 A 槽 Fastboot，候选继续保留在 `recovery_a`。本轮尚缺 ADB 枚举、常规 APEX 激活、框架启动，以及 IPI/CSD、RCU stall、panic 或看门狗预超时证据。Boot HAL 首次退出和第二次启动与上游被动轮一致；两次载体启动都报告 Hard Reset，日志只能确认发生新一轮载体启动。云端回读的 Boot HAL 服务配置没有 `reboot_on_failure`，具体复位来源仍待确认。[Android 串口摘录](../evidence/2026-11-29/cloud-resume/device01-ipi/stage2-excerpts.txt) · [载体复位摘录](../evidence/2026-11-29/cloud-resume/device01-ipi/stage1-reset-excerpts.txt) · [末态](../evidence/2026-11-29/cloud-resume/device01-ipi/returned-fastboot.json)

收尾同步到研究分支 `23860141a2afdc5a5104d1aae1d7368f40a658cb`。test-028 真机直接加载预编译策略，`earlyBootEnded` 仍返回 0，随后同样最后记录到 Boot HAL 第二次启动。test-029 已打包 6.12.114 与同一份预编译策略的版本对照，实机待验。[最新研究交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/23860141a2afdc5a5104d1aae1d7368f40a658cb/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

本机下一项单变量对照是仅在 RAM vendor 的 Boot HAL 服务加 `oneshot`，保留第一次启动、SELinux 实时编译、八核及其余镜像，用来区分自动重启和 APEX 解压所处阶段。恢复镜像、ROM、RAM 镜像、编译目录及未脱敏 CDC 原始日志留在 SSH 私有构建目录或本机 `artifacts/2026-11-29/resume/`，GitHub 归档可分发的配置、脚本、脱敏摘录和哈希清单。

## test-031 / test-032 的本机复现

接续时研究分支为 `e58fc26d6f4ed0f1859b55bddd3b8f0d077f3da9`。test-029 将 6.12.114 推进到与 6.18 相同的 Android 启动阶段。test-031 在 CDC-only 的短时 RAM loop 卸载中观察到八核 CSD 回调。test-032 验证 Android 前可以卸下 NCM，仍在 Boot HAL 重启附近中断。test-033 使用 Windows CDC 发送，system 与 vendor 通过校验，data 传送至 2,965,504 字节后超时。按研究分支的后续路线，先在本机复验 test-032 的 NCM 卸载和 test-031 的短时 CDC 对照。[研究分支结果](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/e58fc26d6f4ed0f1859b55bddd3b8f0d077f3da9/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

[云端重打包脚本](../scripts/los23/native/repack-ipi-cloud.sh) 的输入为上轮 `device01-ipi` 构建目录、同一天马硬件构建目录、新输出目录、实验模式及固定的上游脚本。本轮在原 SSH 运行目录下生成 `device01-ncm-detach` 和 `device01-bdev-probe`，复用上轮 Linux 6.18.64 Image、DTB、cmdline、R108 载体、有效配置和隔离的打包工具。两轮镜像经云端解包逐项校验，本机通过 SSH 取回并核对整镜像。并发写校验记录曾使 SSH 的目录 tar 报 `file changed as we read it`，本机对两份完整镜像重新核验 SHA-256 通过。[NCM 脱离构建清单](../evidence/2026-11-29/cloud-resume/device01-ncm-detach/) · [RAM loop 构建清单](../evidence/2026-11-29/cloud-resume/device01-bdev-probe/)

- `ncm-detach` 使用 [上游卸载片段](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/e58fc26d6f4ed0f1859b55bddd3b8f0d077f3da9/host-work/session-helpers/2026-11-28-codex/los23-local/los23-ncm-detach.sh)。在板端校验三份 RAM 镜像后停止 DHCP 和旧日志进程，解绑 gadget、移除 NCM、重新绑定 CDC ACM，然后交给 Android。归档成员比较显示仅 `init` 变化。system、vendor、data 从本机上轮传输目录复用，保留实时 SELinux 编译。
- `bdev-probe` 使用 [上游 fixture 探针](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/e58fc26d6f4ed0f1859b55bddd3b8f0d077f3da9/host-work/session-helpers/2026-11-28-codex/los23-local/los23-bdev-probe.sh)。initramfs 包含用 e2fsprogs 1.46.5 生成并通过 `e2fsck -fn` 的 32 MiB ext4，八个目录各有 400 个空文件。探针禁止实体盘写入，经 CDC 采集 tracefs，执行三次固定 CPU 的只读目录读取与卸载。归档成员比较显示只有 `init`、探针脚本及 fixture 三项有变化。精确 fixture 文件及原始打包输入留在 SSH 上的构建目录。

### NCM 卸载真机轮次

**PARTIAL**，北京时间 13:07:50–13:15:44。候选 SHA-256 为 `bdb21af51eb497b0e7e6e7f133eef26dbaf448024653a10043f4cc2561ee1431`，构建配方 `f9afd07abd5e6e6327f6adf9af2e9d8768be22b2`，Linux 6.18.64 基线和有效配置沿用 `device01-ipi`。本机 `spinel` A 槽的 `recovery_a` 写入成功，使用 `test-native-los.py device01-ncm-detach-passive-130750 --ncm --pace`。Android 阶段被动读取 CDC，并观测主机 ADB 枚举。[真机与哈希记录](../evidence/2026-11-29/cloud-resume/device01-ncm-detach/)

6 个 UFS LUN、97 个块节点保持只读。system、vendor、data 分别在 224.626、280.890、342.132 秒通过板端 SHA-256。344.258 秒记录 CDC 在移除 NCM 后重新枚举，346.474 秒进入 Android 第二阶段。首次 Boot HAL 在 352.877 秒退出，状态 1。353.001 秒的 `earlyBootEnded` 返回 0，353.078 秒开始解压 Wi-Fi CAPEX，最后记录到 `chattr +F /data/media` 的退出和 cgroup 清理（353.125 秒）。没有采集到 Boot HAL 再次启动、常规 APEX 激活、ADB、框架启动、CSD/RCU 堆栈或看门狗预超时。随后新一轮 R108 载体通过 CDC 枚举，PMIC SID0 报 Hard Reset / cold / PS_HOLD，采集器把设备带回 A 槽 Fastboot。

本机结果说明，Android 开始前卸下 NCM 后仍会在常规 APEX 阶段中断。NCM 大块传输已经发生，USB 控制器仍负责 CDC。研究 test-032 使用预编译 SELinux，本轮保留本机实时编译。Boot HAL 再次启动只在部分轮次的可见日志中出现，复位原因仍未定位。[第二阶段摘录](../evidence/2026-11-29/cloud-resume/device01-ncm-detach/stage2-excerpts.txt) · [复位摘录](../evidence/2026-11-29/cloud-resume/device01-ncm-detach/stage1-reset-excerpts.txt)

### CDC-only RAM loop 真机轮次

**DEVICE_VERIFIED**，范围为短时 ext4 RAM loop 卸载的跨核调用。北京时间 13:15:55–13:17:01，候选 SHA-256 为 `c67e851a505f4dee029f376364dcdf513b38ac01c844e2c3c9c8de64c27fc552`，构建配方 `f9afd07abd5e6e6327f6adf9af2e9d8768be22b2`，内核和有效配置同上。采集器执行 `test-native-los.py device01-bdev-probe-131555`，写入同机 A 槽 recovery、经 CDC 触发 R108 kexec，6.18 只通过 CDC 发送诊断日志。实体 UFS 仍为 6 个 LUN 和 97 个块节点受只读保护。

三次只读 loop 卸载均返回。每次均记录 `invalidate_bh_lru` 向 CPU1–7 入队和 CPU0–7 的回调进入及退出。板端 fixture SHA-256 在探针结束时一致，4.420 秒报告完成，随后同机返回 A 槽 Fastboot。这轮未加载 Android RAM 镜像，短时路径结论适用于该 fixture 和负载。最后一轮的 CDC-only 探针保留在 `recovery_a`，NCM 卸载候选在本机和 SSH 构建目录均有副本。[CSD 覆盖](../evidence/2026-11-29/cloud-resume/device01-bdev-probe/csd-coverage.txt) · [板端日志与末态](../evidence/2026-11-29/cloud-resume/device01-bdev-probe/)

下一阶段以 NCM 卸载版和相同 RAM 载荷扩展复位前日志保留，优先覆盖 Wi-Fi CAPEX 解压到串口中断的窗口。完整 CDC 传送的 data 超时仍是研究分支 Windows 轮次的观察，本机这两轮覆盖的是 NCM 传送后卸载和 CDC-only 短时探针。

## NCM 卸载后的完整 kmsg 对照

本轮开始时 GitHub 研究分支仍为 `e58fc26`。在同一 SSH 目录用 [重打包脚本](../scripts/los23/native/repack-ipi-cloud.sh) 的 `ncm-kmsg` 模式，从 `device01-ipi` 和固定的上游 NCM 卸载片段构建 `device01-ncm-kmsg-r2`。相对上一轮 `device01-ncm-detach`，生成的 `init` 仅将 CDC 重新绑定后的中继切换为 `relay-kmsg`。内核 Image、DTB、cmdline 和三份 RAM 镜像沿用上轮。实体盘只读守护、内核 CDC console 和回 Fastboot 路径保留。对照镜像 SHA-256 为 `ff76362878f7b51115aec6e37c790b04c9c0ae92f47c3f8f9a6b6ccf6d9a4420`。[打包回读与差异](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg/)

中继转发带序号和内核时间戳的完整 `/dev/kmsg` 记录，每秒报告进程存活、内核环缓冲溢出及未完成的 CDC 写入数。旧 SSH 构建的守护程序在 kmsg 读权限丢失后停止轮询该描述符，这项历史状态已补入受跟踪源码。若本轮遇到权限丢失，中继会先报告再关闭读取端，随后继续报告存活。内核直接输出和用户态中继共用 CDC，仍须检查交织与截断。最初未补入旧行为的 `ddc6848c` 打包仅留作离线记录。[守护程序来源](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg/guard-provenance.txt)

本机运行期间同步到研究分支 `a618450bb24b2a8bff30b717abdd9434427c0e15`。上游 034–037 的交互探针即使延长 `watchdog.open_timeout` 仍未完整返回。041/042 真机证实 ramoops 1 MiB 保留区和 console 可注册，但同镜像经 PMIC 冷启动后回读为空。本机这一轮的 DTB 保留 NCM 卸载对照的原始布局，使用实时 CDC 日志覆盖复位窗口。[上游控制台和 ramoops 证据](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/a618450bb24b2a8bff30b717abdd9434427c0e15/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

### 被动 kmsg 真机结果

**PARTIAL**，北京时间 13:25:07–13:33:26。构建与采集基点为 `539d4cf8e3ac28dc38038f2e0cf13129605f88ba`，内核仍为 `6.18.64-tb371fc-android16-firststage`，有效配置沿用 `device01-ipi`。通过 `test-native-los.py device01-ncm-kmsg-r2-passive-132507 --ncm --pace` 在 `device01` 的 A 槽写入 `recovery_a`，经 R108 kexec 并保持实体 UFS 只读。三份镜像板端校验通过，349.314 秒 CDC 重新枚举，351.533 秒进入 Android 第二阶段。

`earlyBootEnded` 于 358.005 秒返回 0，358.090 秒开始解压 Wi-Fi CAPEX。最后一条内核消息是 362.840 秒的 Boot HAL 第二次启动。CDC 共收到 961 条连续的 kmsg 序号（621–1581），中继仍逐秒报告心跳到 373 秒，最后的环缓冲溢出和 CDC 写入未完成计数均为 0。由此可确认最后一条 Android 消息之后，至少该用户态进程和 CDC 输出继续工作约 10 秒。随后新一轮 R108 记录 PMIC Hard Reset / cold / PS_HOLD，并返回同机 A 槽 Fastboot。ADB 和框架启动仍未观察到，串口也没有 RCU/CSD 栈、panic 或看门狗预超时。[采集统计](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg/capture-summary.txt) · [实机摘录](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg/stage2-excerpts.txt)

### 阻塞任务快照对照

基于上轮约 10 秒的心跳窗口，`device01-ncm-kmsg-w` 保持相同 Image、DTB、命令行和 RAM 载荷。唯一实验变化是中继第一次看见 Wi-Fi CAPEX 解压消息后约 8 秒，另起一个子进程向 `/proc/sysrq-trigger` 写一次 `w`，请求内核报告阻塞任务。守护进程继续采集 CDC，这个探针不写设备分区。云端镜像 SHA-256 为 `16776b5cf0f51757b0aa87efa2cc3472426b1bb3d798dd0e2f8846a26741e8e0`，已通过独立解包校验。[构建及 init 差异](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg-w/)

第二轮运行期间，研究分支更新到 `fd5f5011758d744b572554b062640fa05324b157`。上游已分别打包 RAM vendor 的 Boot HAL `oneshot` 对照 043 与 RAM data 的 Wi-Fi APEX 缓存对照 044，并准备将 USB 枚举时间与串口字节数同步记录。该提交只有两个对照的打包验证，真机结果待归档。[上游 043/044 交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/fd5f5011758d744b572554b062640fa05324b157/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

### 阻塞任务快照实机结果与上游更新

**PARTIAL**，北京时间 2026-11-29 13:35:41–13:43:49，设备标识在记录中匿名化为 `device01`。产品 `spinel`，A 槽，已解锁。Linux `6.18.64-tb371fc-android16-firststage`，候选 SHA-256 `16776b5cf0f51757b0aa87efa2cc3472426b1bb3d798dd0e2f8846a26741e8e0`，源码基线沿用 `539d4cf8e3ac28dc38038f2e0cf13129605f88ba`，对照打包自 `device01-ncm-kmsg-w`。从恢复载体启动，`recovery_a` 写入和重启均返回 `OKAY`；候选大小约 80.1 MB，小于该槽记录的 100 MiB。6 个 UFS LUN、97 个实体块节点维持只读守护。system、vendor、data 三份镜像均传完并有板端 SHA-256 通过记录，NCM 在 Android 首阶段前卸下并切回 CDC。[候选及分量哈希](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg-w/images.sha256) · [构建回读](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg-w/build.txt) · [本机原始采集](../artifacts/2026-11-29/resume/device01-ncm-kmsg-w-133541/)

Android 阶段在 `347.482` 秒进入首阶段 PID 1。首个带时间戳的 kmsg 是 `347.477918` 秒 NCM 卸载后的 CDC 重枚举。日志连续记录到至少 uptime 384 秒，期间心跳的 `ring_overruns=0` 且 `incomplete_writes=0`。在 uptime `377.404068` 秒，内核报告 `rcu_preempt detected stalls on CPUs/tasks`，列出 CPU 3，并记录 CPU 0 向 CPU 3 发送 NMI。CDC 接收随后仍有心跳和服务日志。完整中继日志只有 Wi-Fi CAPEX 的 `Found pre-installed` 记录，没有 guard 所等待的 `apexd: Decompressing ... com.android.wifi.capex` 消息。因此八秒触发条件未满足，sysrq 子进程没有启动，`/proc/sysrq-trigger` 写入和阻塞任务快照均未执行。本轮确认了触发器过度依赖单一启动日志这一具体失败原因。Boot HAL 服务于约 356、361、366、371、376、381 秒多次以状态 1 退出后重启。日志摘录未显示同一格式的 Wi-Fi CAPEX 解压启动消息。最后可见日志后，R108 载体再次启动，PMIC SID0 报 Hard Reset / cold / PS_HOLD，随后采集器返回同一设备 A 槽 Fastboot。ADB 观察文件无新增事件。复位发起方仍未确定。

检查上游时，本地直连 GitHub 超时；复用 SSH 配置中的 `gpushare-tb371fc` 与本机已有 GitHub 凭据，在云服务器对 GitHub 执行只读查询并以 Git bundle 增量取回研究分支。协作分支与远端仍同为 `e8fe6a43d1fca46d954f01601e97159d4d3d8c46`。研究分支已从已记录的 `fd5f5011758d744b572554b062640fa05324b157` 前进到 `2b6f01055a8f0e9cae2bb3046409ddf96a0251f0`，仅包含本地缺少的后续交接和证据，未合并研究分支源码到协作分支。上游 test-043 的 Boot HAL oneshot 与 test-044 的 Wi-Fi APEX 缓存真机对照均已复现早期 CDC 失联，且 044 表明跳过 Wi-Fi CAPEX 解压并未阻止失联。其上游记录未见 RCU stall。下一轮避免重做这两项对照，优先将 sysrq 快照触发改为可观测的宽时间窗定时探针，并在 CDC 输出明确记录触发、写入结果及完成状态，再按上游 test-045 的看门狗 trace 候选路线补充设备侧事件；此处只记录上游已有的 test-045 构建交接，尚未实机验证。

### 续接定时 sysrq 实验

研究分支更新至 `0eda9fe9b3600f67d3d109c1ae60c480b2542465`。上游 test-045 真机记录 Android watchdogd 设置 30 秒超时，并在设备时间 366.300 和 376.300 秒成功喂狗。估算的 USB 失联比最后一条成功 ping 晚约 29.6 秒，符合 30 秒超时，尚缺直接 bark 记录。test-046 完整 CAPEX 缓存在 NCM 传送 data 时超时，未进入 Android。test-047 已打包预超时对照，test-048 已打包 data 优先的传输顺序对照。本地继续补充阻塞任务与 RCU 证据。[上游交接](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/0eda9fe9b3600f67d3d109c1ae60c480b2542465/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

**PARTIAL**，2026-11-29 北京时间 14:31:14–14:39:25。`device01` 为已解锁的 `spinel` A 槽，候选 `device01-ncm-kmsg-w-timed-r2` 镜像 SHA-256 为 `0f0a8431320bbd52ad2cea56c163fa8d8ae7bd2d72d3b0ee166f22d0ddd311e7`，对应诊断源码 `60830ceae123c89a90acf853c5cceca47928bfa6`。沿用 Linux `6.18.64-tb371fc-android16-firststage` 和前轮有效配置。`recovery_a` 写入和 recovery 重启均成功。经 R108、限速 NCM 传输和板端 SHA-256 校验后，三份 RAM 镜像均通过，343.350 秒切回 CDC，343.354 秒执行 Android 首阶段，SELinux 编译开始。6 个 UFS LUN 和 97 个块节点保持只读。三次定时请求在 uptime 约 360、370、380 秒执行，均返回 `ENOENT`，快照未取得。

381.072 秒检测到 CPU 7 的 RCU stall，CPU 1 尝试向 CPU 7 发送 NMI。391.074 秒又记录 RCU GP 线程饥饿及 CPU 5 的 NMI 回溯，采样栈经过 `arch_local_irq_enable` 和 `do_idle`，该回溯属于 CPU 5。串口没有记录进入 Android 第二阶段，ADB 轮询始终为 absent。随后 R108 记录 PMIC Hard Reset、cold boot 和 PS_HOLD，采集器返回同机 A 槽 Fastboot。复位发起方仍待确认。[定时探针证据与构建清单](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg-w-timed-r2/)

**PARTIAL**，2026-11-29 北京时间 14:40:54–14:48:42。候选 `device01-ncm-kmsg-w-procfd` SHA-256 为 `4b0df4d63d320951ab6fa620d3e987d57a110348127929c6d2ffcfb678b62be7`，诊断源码 `aa0077b6b782ad4e56df83e6439574a6a483e78f`。同机 A 槽 recovery 写入成功，三份 RAM 镜像通过板端校验，338.766 秒切回 CDC。诊断程序提前打开 sysrq 文件并输出排程，341.250 秒进入 Android 第二阶段，342.606 秒启动 watchdogd，347.819 秒开始解压 Wi-Fi CAPEX。最后心跳为 353 秒，首个定时请求预期约 356 秒，串口未捕获请求或快照。随后 R108 重现并回到同机 Fastboot，ADB 轮询为 absent。由此将首个快照提前至中继就绪后 10 秒，覆盖本轮失联前的窗口。[提前打开文件的实机日志](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg-w-procfd/)

**DEVICE_VERIFIED（SysRq 快照）／PARTIAL（Android 启动）**，2026-11-29 北京时间 14:50:28–14:58:38。候选 `device01-ncm-kmsg-w-early` SHA-256 为 `e3ec112d8048a6ce132417e0be6af5126a896d944f6a2009ad22b6d36f03647e`，诊断源码 `03dcfd571b7f8464c9fc4fa83132e7522e1c2203`。同一 `device01` 的 `recovery_a` 写入与重启成功，6 个 UFS LUN、97 个实体块节点保持只读。三份 RAM 镜像在 219.776、277.945、339.126 秒通过板端校验，341.238 秒切回 CDC，343.763 秒进入 Android 第二阶段。10、20、30 秒的定时请求均有写入完成和内核 `Show Blocked State` 记录，分别发生在内核时间 350.024、360.194、370.196 秒。[构建和脱敏串口记录](../evidence/2026-11-29/cloud-resume/device01-ncm-kmsg-w-early/)

后两次快照中，PID 1 在写 `cgroup.procs` 时，经 `percpu_down_write` 和 `rcu_sync_enter` 等待 `synchronize_rcu`。`cgroup_release` worker 在 `css_release_work_fn` 等待 mutex，`binder:385_2` 在缺页路径等待 folio。371.248 秒，CPU 5 报告 CPU 1 和 CPU 7 的 RCU stall，并向 CPU 1 发出 NMI 请求。CDC 心跳持续至 391 秒。随后 R108 报告 Hard Reset / cold boot / PS_HOLD，采集器返回同机 A 槽 Fastboot，ADB 观察期内一直未枚举。保留该候选于 `recovery_a`。下一阶段以 RCU 宽限期停滞与目标 CPU 的回溯作为取证重点，并复用上游预超时对照的结果判断复位路径。

## USB/RAM 启动与 ARM64 回溯对照

本机以 USB NCM 传输 RAM 镜像，Android 接管前切换到 CDC。真机验收以 `sys.boot_completed=1` 为准。GitHub 协作分支在本轮开始时与本地同为 `232cb13290398db9036be99d38db7fec18d490d9`。经既有 SSH 云端直连取回研究分支 `f39345d0d6487a7354dd5f899410e12fb8b36186`，新增提交涉及 SDCC2 介质准备。本机测试路径使用 USB 和 RAM。

上轮原始 CDC 日志补充确认 CPU 5 在 371.248 秒请求 CPU 1 回溯，并于 381.251 秒请求 CPU 7 回溯。两次请求后均未取得相应目标核堆栈。

[构建脚本](../scripts/los23/native/build-csd-cloud.sh) 的 `pseudo-nmi` 参数在原固定 Linux 基线及板级、看门狗补丁上编入 `ARM64_PSEUDO_NMI`，并应用 [ARM64 回溯 IPI 诊断补丁](../patches/archive/2026-11-29/arm64-backtrace-ipi-diagnostics.patch)。补丁在目标 CPU 记录处理器入口、NMI 上下文、采样 PC 和回溯函数返回状态。原 CSD/IPI 跟踪保留。使用原 Clang 21 工具链、可复现时间戳和独立输出目录，`TB371FC_BUILD_JOBS=16`。首次云端启动构建缺少看门狗补丁，补齐固定输入后在新目录完整构建成功。配置和 Image 哈希见证据目录。

[打包脚本](../scripts/los23/native/repack-pseudo-nmi-cloud.sh) 以 `device01-ncm-kmsg-w-early` 为输入，替换 Image 并追加 `irqchip.gicv3_pseudo_nmi=1`。云端及本机解包验收第二阶段四项输入，板级 DTB、initramfs 和三份 RAM 镜像与上一轮一致。恢复镜像及原始串口日志留在私有存储。

北京时间 2026-11-29 15:52 轮次，采集器核对同机 A 槽和回退镜像后写入 `recovery_a`，以 `--ncm --pace` 启动。三份 RAM 镜像于 214.313、274.085、331.889 秒通过校验，六个 UFS LUN 和 97 个实体块节点只读。336.282 秒进入 Android 第二阶段，342.964 秒 `earlyBootEnded` 返回 0。352.079 秒的第二次 SysRq 快照片段记录 `khugepaged` 等待 workqueue。随后 CDC 失联，新一轮 R108 报告 PMIC Hard Reset、cold boot、PS_HOLD，设备回到同机 A 槽 Fastboot。保留日志中没有 GIC 伪 NMI 初始化标记、目标核探针、RCU stall 报告或 Android 启动完成证据。Android 启动为 `PARTIAL`。本轮末段堆栈只支持把透明大页作为对照变量，复位发起方仍待确认。[构建摘要与实机证据](../evidence/2026-11-29/cloud-resume/device01-pseudo-nmi/)

北京时间 16:02 轮次使用同一诊断内核。打包脚本增加 `thp-off` 参数，回读确认仅在上一候选命令行追加 `transparent_hugepage=never`。三份 RAM 镜像于 219.971、278.437、339.821 秒通过板端校验，344.531 秒进入 Android 第二阶段。360.200 和 370.013 秒两次 SysRq 记录 PID 1 写 `cgroup.procs` 时经 `rcu_sync_enter` 等待 `synchronize_rcu`。372.090 秒 CPU 3 报告 CPU 6 RCU stall 并请求该核回溯。CDC 持续到 382 秒，未收到目标核入口、返回或堆栈，随后新一轮 R108 报告 Hard Reset、cold boot、PS_HOLD 并返回同机 A 槽 Fastboot。ADB 观察期仅为 absent，`sys.boot_completed=1` 未获验证。Android 启动为 `PARTIAL`。本轮继续复现了 RCU 等待，下一实验应先取得健康核回溯作为投递对照，再检查故障核是否响应。候选保留于 `recovery_a`。[命令行、哈希和实机证据](../evidence/2026-11-29/cloud-resume/device01-thp-off/)

北京时间 16:19 轮次以 `ncm-kmsg-w-backtrace` 打包 initramfs，在 CDC 绑定且 Android 接管前追加一次 SysRq `l`，保留原三次 SysRq `w`。第二阶段 Image、DTB、命令行和三份 RAM 镜像与关闭透明大页轮次一致。349.848 秒 CPU 0 向 CPU 1–7 发出请求，七个目标核均记录 `nmi=1` 和 `handled=1`，采样 PC 均在 `cpu_do_idle`。内核按默认策略跳过空闲核的完整堆栈。故障前的伪 NMI 投递及探针路径已在真机验证。353.158 秒进入 Android 第二阶段，359.814 秒 `earlyBootEnded` 返回 0，末段 369.156 秒只留下 `jbd2/loop2-8` 等待缓冲区的部分 SysRq 堆栈。随后 R108 重新枚举并返回 A 槽 Fastboot。缺少这一轮的故障核回溯和 Android 启动完成证据。[真机证据](../evidence/2026-11-29/cloud-resume/device01-backtrace/)

北京时间 16:27 轮次使用 `single-cpu` 打包。相对最初的八核伪 NMI 候选，回读确认仅追加 `maxcpus=1`。本轮保留该八核候选的 initramfs，未引入后续 SysRq `l` 和 THP 对照的变更。三份 RAM 镜像在 220.243、278.037、334.792 秒通过设备校验，340.163 秒进入 Android 第二阶段，349.700 秒 `earlyBootEnded` 返回 0。常规 apexd 依次开始解压 Wi-Fi、adservices 和 permission CAPEX。CDC 最后记录 351 秒心跳，随后 R108 报告 Hard Reset、cold boot、PS_HOLD，设备回同机 A 槽 Fastboot。串口确认 Linux 6.18 收到了 `maxcpus=1`，本轮采集未读回在线 CPU 掩码。保留日志未出现 RCU stall、完整 APEX 激活或 ADB 枚举，`sys.boot_completed=1` 仍未验证。该参数未能在本轮绕过启动失败。故障核证据和复位来源仍是待验证项。候选保留于 `recovery_a`。[单核参数对照与实机证据](../evidence/2026-11-29/cloud-resume/device01-single-cpu/)

## 无 TF 卡移植上游 test-063

通过 SSH 云服务器核对 GitHub。协作分支基线为 `f137cb6436988406bb9fbfe6021b1ac95f865347`，`main` 为 `d2b9cf8`，实机进展来自 `exp/linux618-source-rebuild` 的 `3541415e5ba7fbade73d1f6a0d446cd861a83835`。test-062 用 RAM loop3 提供 `/misc`，使 Boot Control 和 `update_verifier` 通过并到达 Zygote。test-063 再回移 USB configfs 对 `UDC=none` 的处理，两次实机取得认证 ADB。上游还验证了 DRM 节点、DSI 模式及背光回读，原厂 Composer 仍崩溃，未观察到 `sys.boot_completed=1`。[上游试验记录](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/3541415e5ba7fbade73d1f6a0d446cd861a83835/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md)

本机以 `device01-ncm-detach` 为基线，使用它原有的 system、vendor 和 data，通过 USB NCM 装入 tmpfs 并完整校验，随后重绑 CDC。与上游 test-063 的载荷摘要不同，因此结果用于验证同一修复在本地 USB 启动路径上的效果。新增 64 KiB RAM `/misc` 在写入前读回 loop3 指向，设备树保留原 system/vendor 的 fstab 参数。实体 UFS 由现有守护程序保持只读，写入范围为同机 A 槽的 `recovery_a`。

[增量内核构建](../scripts/los23/native/build-configfs-cloud.sh) 从 [CSD 构建](../scripts/los23/native/build-csd-cloud.sh) 的 Linux 6.18.64 基线及配置出发，应用 [上游 configfs 补丁](../patches/archive/2026-11-30/configfs-android-udc-none.patch)。[重打包](../scripts/los23/native/repack-configfs-ncm-cloud.sh) 读取 `device01-ncm-detach`、`tianma-ha1ybasn-73193d6` 及新内核结果，生成 boot v2 恢复镜像。打包器验证设备树差异限于 Android fstab，kexec 载荷经独立解包逐项回读，主机逐份验证 gzip 和 raw 载荷。将 `transfer/` 复制到测试主机后，使用 Python 3.12 的 [采集器](../scripts/los23/host/test-native-los.py) 按既有设备环境执行 `test-native-los.py <run-id> --ncm --pace`，同时观察认证 ADB 和 Android 启动属性。工具链和基线步骤沿用本交接前段。完整 ROM、固件、候选和串口原始日志保留于私有存储。

### 原 RAM data 真机轮次

**PARTIAL**。测试主机记录北京时间 2026-11-29 19:21–19:29，设备为 `device01`，构建起点为 `f137cb6`。system、vendor、data 分别在 219.243、277.336、332.561 秒通过板端 SHA-256。334.674 秒 NCM 卸载后重枚举 CDC，334.683 秒读回 RAM loop3，337.182 秒进入 Android 第二阶段。Boot Control HAL 启动后访问了 `/dev/block/loop3`，SELinux 审计为 permissive，尚未采到 `update_verifier` 运行。343.674 秒 `earlyBootEnded` 返回 0，随后 apexd 开始解压 Wi-Fi CAPEX，init 启动 `chattr +F /data/media` 并等待。设备复位，经 R108 返回同机 A 槽 Fastboot。观察期 ADB 未枚举，未取得常规 APEX 激活、Zygote、`sys.boot_completed=1` 或复位源证据。[启动摘录、哈希与回退记录](../evidence/2026-11-29/cloud-resume/device01-configfs-ncm/)

### 签名 APEX 缓存对照

复用上游 test-046 的 [提取和注入脚本](../scripts/los23/native/apex-cache/los23-prepare-wifi-apex-cache.sh)。云端以基线 `transport/` 的 system.raw 和 data.raw 为输入，在 ext4 副本中预置 24 个原始签名 APEX，核对清单和公钥、逐包读回字节和 SELinux 标签，并通过 `e2fsck -fn`。本次使用 `libprotoc 3.13.0` 和 e2fsprogs 1.46.5。命令为 `bash los23-prepare-wifi-apex-cache.sh transport configfs-apex-transport all`，再把生成目录作为重打包脚本的第五个参数。主机本轮复用原 system/vendor gzip，替换 data.gz 并记录实际传输文件的摘要。回读确认二轮 Image、DTB、命令行相同，initramfs 仅改变 `tb371fc-image-list` 中的 data 摘要及压缩大小，传输顺序保持 system → vendor → data。

**BLOCKED**，范围为含完整 CAPEX 缓存的第三份 NCM 载荷。北京时间 2026-11-29 19:35–19:42，候选构建起点为 `f137cb6`。system 和 vendor 于 226.067、285.758 秒通过板端校验，158,011,822 字节 data 在 285.782 秒被接受，285.887 秒记录首个 TCP 数据块，随后主机发送超时。未取得 data 摘要或 Android 首阶段证据，设备经 R108 返回同机 A 槽 Fastboot。该结果复现了上游 test-046 的第三份载荷超时。下一轮使用同一批镜像和 `data-first` 参数，仅把传输顺序改为 data → system → vendor。[对照证据](../evidence/2026-11-29/cloud-resume/device01-configfs-apex/)

**BLOCKED**，范围为 data 优先后的第三份 NCM 载荷。北京时间 2026-11-29 19:44–19:53，构建起点仍为 `f137cb6`。回读核对三份镜像摘要、Image、DTB 和命令行一致。data 在 79.684 秒通过 SHA-256，system 在 293.120 秒通过校验，vendor 在 293.121 秒被接受，293.224 秒记录首个 TCP 数据块，随后主机发送超时。未取得 vendor 摘要、Android 首阶段或 ADB，设备经 R108 返回同机 A 槽 Fastboot。两轮超时随传输次序移到第三份镜像，印证上游 test-046/048 的现象。板端仍缺接收阻塞前的队列、内存及线程证据。后续可复用上游 test-053 的分块校验和重传协议，核对在本机能否完整交付三份载荷，或记录在哪个块停止。当前 recovery_a 保留 data 优先候选。[data 优先启动证据](../evidence/2026-11-29/cloud-resume/device01-configfs-apex-data-first/)

### 8 MiB 分块和看门狗窗口对照

复用上游 test-053 的分块方式。在本机 Python 3.12 下运行 [分块脚本](../scripts/los23/native/split-ncm-transport.py) 并传入实际用于 NCM 的 gzip 目录，将生成的 `chunk-list` 放到云端重打包所用的 transport 目录。板端每块先核对 SHA-256，再追加到同一个解压管道。保留整份 raw 镜像校验和同一启动内最多三次的重传。两轮都未观察到板端请求重传，重传恢复效果待真机验证。测试基点为 `1cf9795`，继续使用同一 Image、DTB、有效配置和 data → system → vendor 载荷。主机用本分支采集器执行 `--ncm --pace`。私有云端目录为 `/hy-tmp/tb371fc-migration/runs/resume-20261129.CJPjIV`。

- **BLOCKED**。北京时间 2026-11-29 19:58–20:07，data 和 system 分别在 94.566 和 437.048 秒通过整图校验。vendor 前 22 个块通过，共 184,549,376 字节。478.415 秒记录第 23 块开始接收，随后硬复位返回同机 A 槽 Fastboot。[480 秒窗口证据](../evidence/2026-11-29/cloud-resume/device01-configfs-chunks/)
- **BLOCKED**。北京时间 2026-11-29 20:09–20:20，命令行将 `watchdog.open_timeout` 从 480 改为 1120。data 和 system 分别在 99.550 和 448.118 秒通过整图校验。vendor 前 29 块通过，共 243,269,632 字节。499.833 秒记录第 30 块开始接收，随后硬复位返回同机 A 槽 Fastboot。该候选保留在 `recovery_a`。[1120 秒窗口证据](../evidence/2026-11-29/cloud-resume/device01-configfs-chunks-long/)

分块使第三份镜像取得了可核验的进度。延长看门狗窗口后仍有早于配置值的硬复位，复位来源待确认。两轮均无 vendor 整图摘要，均在 Android 接管前终止。后续需要在停滞时获取接收线程和设备侧看门狗状态。完整镜像、分块文件及原始日志留在私有存储。

### 第三份 NCM 镜像停滞与看门狗采样

经 SSH 核对 GitHub 和跟踪 Issue #1。研究分支从 `3541415` 前进到 [`950e0aa`](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/950e0aa045e2b47ebd1710efa75b6ae1c5cfc610)。TF 卡路径的 test-067 和 test-070 取得认证 ADB。test-070 的 DRM 名称对照使原厂 Composer 越过之前的崩溃位置，随后在 `DRMPlane::GetTypeInfo()` 崩溃，`sys.boot_completed` 为空。

本机测试以 `482fc618e90672c6b53c7683187eb38eca333d79` 为起点。沿用 1120 秒轮的内核、DTB、命令行、镜像及分块清单。为[重打包器](../scripts/los23/native/repack-configfs-ncm-cloud.sh) 增加 `TB371FC_OBSERVE_NCM=1`，与 `TB371FC_WATCHDOG_OPEN_TIMEOUT=1120` 一同设置，沿用上一轮其余输入。复用上游的 NCM 采样和独立 tracefs 实例，vendor 传输期间每五秒读取网卡、TCP、内存和最新 watchdog0 ping。相邻采样的 RX 相同时发出一次 SysRq `w`。对回读的 initramfs 逐成员比较，内容变化仅在 `init`。有效内核配置与已归档的 [configfs kernel.config](../evidence/2026-11-29/cloud-resume/device01-configfs-ncm/kernel.config) 字节一致。

**BLOCKED**。北京时间 2026-11-29 20:55–21:06，仅写入 `device01` 的 A 槽 `recovery_a`，6 个 UFS LUN 和 97 个块节点保持只读。data 和 system 分别在 96.794、438.093 秒通过整图校验。vendor 前 29 块通过，合计 243,269,632 字节。489.559 秒请求第 30 块，随后收到首批 1,448 字节。493.164 到 498.170 秒两次采样的 NCM RX 均为 1,804,052,909 字节，RX 错误和丢包为 0，最后可用内存 3,244,160 KiB。内核 watchdogd 在 495.233 秒记录 `watchdog0 err=0`，处于两次 RX 持平的采样之间。498.171 秒触发 SysRq `w`，串口只保留检查标题。其后经 R108 冷启动返回同一设备的 A 槽 Fastboot，末次 PMIC 记录为 Hard Reset、cold boot 和 PS_HOLD。未取得 vendor 整图校验、Android 探针或 ADB。候选保留在 `recovery_a`。[探针原始摘录、镜像哈希与 Fastboot 预检](../evidence/2026-11-29/cloud-resume/device01-configfs-ncm-observe/)

RX 停止时内核仍能喂 watchdog0 并执行诊断。复位源和第 30 块的 TCP 状态待确认。下一轮可提前捕捉每个块的连接、接收和写入阶段，并用连续 NCM 流与分块协议对照，按相同载荷核对停滞是否仍随累计传输字节出现。完整镜像、固件、回退备份和未脱敏采集留在私有存储。

### 无 TF 卡的传输顺序与 USB 重绑对照

TF 卡早期的 054 和 057 仍在开机前全量读取或校验时冷复位。060 起，先在主机完整校验卡上文件，再由板端抽样并以只读 loop 按需读取 system 和 vendor，约 75 秒即可进入 Android 首阶段。研究分支 `a9269287880af4b28d0010b612410c52c4733495` 新增 test-073，系统 DMA-BUF 堆可分配且可被 MSM PRIME 导入，但 Android 框架的 Allocator 仍失败、`sys.boot_completed` 为空。[TF 卡全量校验与按需读取的对照](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/a9269287880af4b28d0010b612410c52c4733495/docs/PORTING/33-2026-11-29-LOS23-PERMISSIVE-WATCHDOG.md) · [test-073](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/a9269287880af4b28d0010b612410c52c4733495/docs/PORTING/39-2026-11-29-LOS23-TEST-073-SYSTEM-DMA-HEAP.md)

- **BLOCKED**。复用 20:55 轮的 `recovery_a` 候选及三份镜像，取消主机固定限速。data 和 system 于 84.095 和 302.575 秒通过完整校验，vendor 的前 27 块共 226,492,416 字节于 329.173 秒通过。337.621 至 342.627 秒 RX 停在 1,785,690,164 字节，最后一次成功的 watchdog0 ping 为 345.234 秒。设备随后冷启动并回到同机 A 槽 Fastboot。停滞相对限速轮提前约 155 秒，累计 RX 仅相差约 18.4 MB，下一步需要区分 USB 链路状态、累计内存占用及复位源。[不限速对照](../evidence/2026-11-29/cloud-resume/device01-configfs-ncm-unpaced/)
- **PARTIAL**。将顺序改为 vendor → data → system，保留同一内核、DTB、命令行、有效配置、镜像和分块。vendor 和 data 在 61.200 和 139.667 秒通过整图校验。现场中断前 system 已确认前 50 块共 419,430,400 字节，主机另发送第 51 块。此次采集无法判断第三份镜像在完整流程中的停滞位置。下一轮开始前另外确认测试机已回 Fastboot。[vendor 优先的中断记录](../evidence/2026-11-29/cloud-resume/device01-configfs-vendor-first/)
- **BLOCKED**。北京时间 2026-11-29 22:09–22:16，候选 `device01-configfs-ncm-rebind` 在 vendor → data → system 顺序下，于 61.169 和 134.554 秒通过 vendor 和 data 整图 SHA-256，于 138.648 秒确认 NCM 重绑成功。system 通过前 144 块，共 1,207,959,552 字节。累计 RX 停在 1,826,125,385 字节，最后的 MemAvailable 为 3,276,748 KiB，300.224 秒仍有成功的 watchdog0 ping。随后设备冷启动回同机 A 槽 Fastboot。Android 未接管。[重绑轮证据](../evidence/2026-11-29/cloud-resume/device01-configfs-ncm-rebind/)

停滞从 vendor 转移到 system，且累计 RX 落在此前观测的同一量级。重绑没有消除问题，固定启动时限和特定镜像损坏的解释均被削弱。传输总量、内存占用与复位源仍需分开验证。

### 用 zram 降低 system 驻留开销

以 `ed70c5b5e237eda076ab14ea0ad697f36b71ff5b` 和上述重绑对照为基线，设置 `TB371FC_OBSERVE_NCM=1`、`TB371FC_REBIND_NCM=1`、`TB371FC_WATCHDOG_OPEN_TIMEOUT=1120`、`TB371FC_SYSTEM_RAW=<与 images.sha256 匹配的原始 system 路径>`，按 `vendor-first` 重打包。有效配置、第二阶段 Image、DTB、cmdline、传输顺序、原始镜像和分块哈希均与重绑轮一致。仅第二阶段 initramfs 更换 system 接收和挂载路径。内核仍为 Linux 6.18.64。设备分配独立的 `zram1`，整图校验通过后将它交给只读 loop0，Android 保留 zram0。

**BLOCKED**。北京时间 2026-11-29 22:21:48–22:28:08。实际候选 SHA-256 为 `467a1e3f50bbb59133393404a7c57a99c3088fde777ac27d1a7b86a7cebbc3cc`。同机 `device01`（`spinel`、A 槽）核对回退镜像后写入 recovery_a，经 R108 kexec。6 个 UFS LUN、97 个实体块节点受只读保护。2.737 秒成功分配逻辑大小为 2,685,145,088 字节的 zram1。60.579、139.124 秒分别通过 vendor、data 整图校验，143.200 秒确认 NCM 重绑。system 前 95 个块共 796,917,760 字节通过。第 96 块收到首个 14,480 字节，随后 RX 持平于 1,400,301,077 字节。第一个持平采样的 MemAvailable 为 4,652,784 KiB，Shmem 为 853,504 KiB。255.224 秒仍有成功的 watchdog0 ping。设备随后冷启动回 Fastboot，PMIC 报 Hard Reset、cold boot、PS_HOLD。候选保留在 recovery_a。未完成 system 整图校验，因此没有最终 zram mm_stat、只读 loop0 挂载、Android 交接或启动完成证据。[脱敏日志、有效配置和镜像清单](../evidence/2026-11-29/cloud-resume/device01-configfs-zram-system-r2/)

对照组在 RX 1,826,125,385 字节、MemAvailable 约 3.1 GiB 时停滞。zram 组在 RX 约 1.40 GB、MemAvailable 约 4.44 GiB 时停滞，固定累计 RX 阈值和可用内存耗尽均难以解释这两轮。压缩写入路径也改变了 I/O 与 CPU 负载，当前数据无法判定复位发起方。下一项验证是让 Android 按需读取只读块设备，跳过首阶段整图搬运，对照 TF 卡路径。

### 无 TF 卡的只读 NBD 按需读取

从 `7a01fc491ed3a293e963985341f2918f8523481b` 构建。以原 configfs 候选的 CSD 基线执行 [云端内核构建](../scripts/los23/native/build-configfs-cloud.sh) 并设置 `TB371FC_BUILTIN_NBD=1`。配置差异仅 `CONFIG_BLK_DEV_NBD=m` → `y`，DTB、命令行仍与 zram 轮相同。用 [重打包器](../scripts/los23/native/repack-configfs-ncm-cloud.sh) 设置 `TB371FC_NBD_IMAGES=<原始镜像目录>`、`TB371FC_WATCHDOG_OPEN_TIMEOUT=1120`，保留原三份 raw 摘要。云端 system 使用 `configfs-apex-transport/system.raw`，vendor 使用 `sdk36-vendor/vendor.raw`，传输清单使用 `configfs-apex-mixed`。两个原始镜像的完整 SHA-256 在云端打包和本地主机启动服务时检查，板端读取并检查各自首个 4 KiB。保留 CDC/NCM，经两个只读 NBD 再映射到原有 loop0/1，仅预载 data 到可写 loop2。采集期间由 [主机脚本](../scripts/los23/host/serve-native-nbd.py) 在专用 USB 连接上前台提供两份指定镜像。

**PARTIAL**。北京时间 2026-11-29 首轮，候选 SHA-256 为 `bebaca4b35907032aee5a6ae5693eab72e87958124040d514113ce5233768361`。同机 `device01`、`spinel`、A 槽仅写入 recovery_a，经 R108 kexec，6 个 UFS LUN 和 97 个实体块节点只读。79.410 秒 data 整图校验完成，80.418、81.425 秒两份只读 NBD 抽样通过，81.432 秒执行 Android 首阶段。85.496 秒 apexd-bootstrap 正常结束，95.258、95.757 秒分别启动 Zygote 和 SurfaceFlinger。约 106 秒 CDC 属性显示 `apexd.status=ready`、`init.svc.zygote=running`、`sys.boot_completed` 为空。服务端记录 system 读取约 100 MB、vendor 约 14 MB。旧探针取证后发出重启命令，采集器等待 Fastboot 超时，现场识别 R108 CDC 后发送 Fastboot 指令并确认恢复。[镜像清单、配置与脱敏证据](../evidence/2026-11-29/cloud-resume/device01-configfs-nbd-r2/)

同镜像沿用 `--reuse --ncm --boot-probe` 再观察。112.673 秒两个 NBD socket 同时断开，紧接着 system/vendor 块读取出错。113.113 秒 `boringssl_self_test_apex32` 收到 SIGBUS 并触发 init 请求重启。约 106 秒第一次采样启动完成属性为空。设备回到同机 Fastboot。从 I/O 错误早于 BoringSSL 进程信号的顺序看，应优先排查传输，单凭该轮无法判断自检本身有问题。[断链与重启顺序](../evidence/2026-11-29/cloud-resume/device01-configfs-nbd-boot/)

**PARTIAL**。北京时间 2026-11-29 22:47–22:52，使用 `TB371FC_NBD_ISOLATE_NET=1` 让 PID 1 在新网络命名空间执行 Android handoff，NBD 和 DHCP 留在原命名空间。候选 SHA-256 为 `6ef47447e5749b2526582e141a7c053f882b653fc92fd9a48313f4c54db9504f`。与上一轮比对，只有 initramfs 的 handoff 命令变化。仍仅写同机 A 槽 recovery_a，实体 UFS 只读。78.484 秒执行 Android 首阶段，93.504 和 93.555 秒通过 32 位和 64 位 BoringSSL APEX 自检。两个 NBD 连接持续至探针完成，主机记录 system 读取超过 335 MB、vendor 超过 67 MB。八次采样均看到 `adbd=running`、Zygote 和 SurfaceFlinger 反复重启、`sys.boot_completed` 为空。原厂 `vendor.qti.hardware.display.composer` 从 101.298 秒开始多次收到 SIGSEGV。探针完成后主动回同机 A 槽 Fastboot，保留候选。命名空间对照支持 Android 接管网络与前轮断链有关，具体操作仍未捕获。SDK 36 开源 Composer 和匹配 Allocator/Mapper 是下一项图形验收，参考上游 072/073 的真机记录。[网络隔离对照证据](../evidence/2026-11-29/cloud-resume/device01-configfs-nbd-netns/)

### 原厂 Composer 的 DRM 名称对照

以 `98a5e0e47100ac019bc3104925e59a032328a102` 的 NBD 网络隔离候选为基线，在同一 Linux 6.18.64 有效配置上重用[上游 test-070 名称补丁](../patches/archive/2026-11-29/test-070-drm-name-diagnostic.patch)，重新生成 Image。重打包后 DTB、initramfs、cmdline 和三份 Android 载荷的哈希均与网络隔离基线一致。

**PARTIAL**。北京时间 2026-11-29 22:58–23:06，同机 `device01`、A 槽，仅写 recovery_a。候选 SHA-256 为 `1be1509292613e292cbab8f54b20eb82d0f3f46b0243173f1bdc26bc32261cb7`。85.601 秒进入 Android 首阶段，32 位及 64 位 BoringSSL APEX 自检通过。八次串口采样的启动完成属性均为空。原厂 Composer 仍崩溃在 `main.cfi+2192`。随后经认证 ADB 确认 `/dev/dri` 缺失、`/sys/class/drm` 只有 `version`、`/proc/modules` 为空。取证器的自动返回等待超时，ADB 经 `setprop sys.powerctl reboot,bootloader` 返回同机 Fastboot。上游 test-070 已有 DRM 节点和面板，因此下一对照先补齐本机面板及背光驱动的加载。[实机证据](../evidence/2026-11-29/cloud-resume/device01-configfs-nbd-msmdrm/)

**PARTIAL**。北京时间 2026-11-29 23:13–23:19，在网络隔离基线上以 `TB371FC_BUILTIN_NBD=1 TB371FC_BUILTIN_TIANMA=1` 对应配置内建 NT36523 面板与 KTZ8866 背光驱动。有效配置仅这两项从 m 改 y，其他第二阶段组件与载荷摘要一致。候选 SHA-256 为 `eb0edfbff7e2ff70aac65520ba07d131ce18bf73d26b60f687acf61b7b62fb39`。仅写同机 A 槽 recovery_a。86.709 秒交接 Android。认证 ADB 读到 `/dev/dri/card0`、`renderD128` 和 `card0-DSI-1` 为 connected，模式 2944×1840。原厂 Composer 仍在 `main.cfi+2192` 崩溃，八次采样启动完成属性均为空。探针后回同机 Fastboot。两个单独变量已各自验证。结合内建显示和上游名称补丁可继续对照 test-070 的后续崩溃位置。[真机显示与崩溃证据](../evidence/2026-11-29/cloud-resume/device01-configfs-nbd-tianma/)

**PARTIAL**。北京时间 2026-11-29 23:26–23:31，合用内建面板、背光及 DRM 名称补丁。构建设置为 `TB371FC_BUILTIN_NBD=1 TB371FC_BUILTIN_TIANMA=1 TB371FC_DRM_NAME_PATCH=1`，沿用 NBD 网络隔离打包。候选 SHA-256 为 `7033db39a6367750881c1693ab2d5b59081bf19920a64bdcdbe52b6d17273bec`。79.263 秒进入 Android，八次采样的 `sys.boot_completed` 均为空。原厂 Composer 已越过此前位置，崩溃转移到 `libsdedrm.so` 的 `DRMPlane::GetTypeInfo()+124`，与 TF 路径的 test-070 在同一位置。探针完成后确认同机 A 槽 Fastboot。下一步复用上游 test-072 的开源 Composer，并继续验证匹配的 Allocator/Mapper。test-072 的已编译 Composer 和整理后的 vendor 未在本机或现有云端缓存中找到。[同一崩溃点的无卡对照](../evidence/2026-11-29/cloud-resume/device01-configfs-nbd-tianma-msmdrm/)
