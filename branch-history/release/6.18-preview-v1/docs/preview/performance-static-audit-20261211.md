# Linux 6.18 运行效率静态审计

审计对象是提交 `d4a7b23d846c85dab84b0e40794579b85d63e34f` 生成的
`tb371fc_defconfig` 与隔离构建 `.config`。本报告只记录可以从配置和源码
静态确认的事实，不把编译成功推断为性能、功耗或稳定性结论。

## 已确认的配置

| 范围 | 结果 | 处理结论 |
|---|---|---|
| 调度 | `CONFIG_PREEMPT=y`，默认 CPUFreq governor 为 `schedutil` | 保留，真机响应需测量 |
| CPUFreq | performance、ondemand、conservative 作为可选 governor 未设为默认 | 保留兼容能力 |
| Devfreq | `CONFIG_DEVFREQ_GOV_SIMPLE_ONDEMAND=y` | 保留，GPU/DDR 频点和功耗需真机验证 |
| UFS | `SCSI_UFSHCD=y`、`SCSI_UFS_QCOM=y`，`CONFIG_UFS_FS` 未启用 | 这是块设备 UFS 驱动配置，不是文件系统缺失 |
| 调试信息 | `DEBUG_KERNEL`、`DEBUG_MISC`、`DEBUG_INFO`、`DEBUG_FS`、`SLUB_DEBUG`、`FTRACE`、`TRACING`、`RCU_TRACE` 启用 | 作为发布配置审查项记录，暂不删除，避免丢失现有诊断能力 |
| 热控 | `THERMAL_EMULATION=y` | 静态低风险候选，保留到有真机回归基线后再决定 |
| NUMA | `NUMA=y`、`NUMA_BALANCING=y`、默认启用 NUMA balancing | 未直接修改，需确认平台启动参数和调度开销 |
| BPF | `BPF=y`、`BPF_SYSCALL=y`、`BPF_JIT_DEFAULT_ON=y` | 保留，Android 网络和安全组件可能依赖 |
| 高风险调试 | KASAN、KCSAN、UBSAN、KGDB、LOCKDEP、PROVE_LOCKING、DEBUG_VM、DEBUG_OBJECTS、DEBUG_PAGEALLOC、PM_DEBUG、SCHEDSTATS 均未启用 | 无需处理 |

没有静态证据证明调试、NUMA 或热控选项已经造成设备级性能损耗，因此本轮
不修改正式 defconfig。修改这些选项需要相同镜像下的启动时间、频点响应、
功耗、温度和稳定性对照数据。

## 后续真机对照方案

使用同一设备、同一 ROM、同一电量区间和同一内核提交，分别记录基线与候选的
启动时间、亮屏和待机功耗、CPUFreq/Devfreq 频点响应、GPU 帧率、UFS 顺序及
随机读写、内存压力、120/144 Hz 稳定性、休眠唤醒、温控降频、Wi-Fi/蓝牙吞吐
和音频延迟。每项保留源码提交、镜像 SHA-256、完整配置、测试时间和原始日志。

当前验证等级为 `BUILD_ONLY`、`PACKAGE_ONLY`。性能与功耗结论为 `待真机验证`。
