# test-078 · ARM64 硬锁死检测对照

## 离线校验和镜像

本轮沿用 test-076 的 Linux 6.18.64、板级 DTB 和 TF 卡上的 Android system、vendor、诊断 data。启用 `ARM64_PSEUDO_NMI`、PMU 硬锁死检测及其依赖，使用同次构建的内核模块，保留 memfd/ashmem shim。启动参数新增 `irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1 watchdog_thresh=4`。DTB 哈希及系统镜像清单与 076 逐项一致。

| 产物 | 大小 | SHA-256 |
| --- | ---: | --- |
| Android `Image` | | `1f6416f93b1fd733d92cb5ad3c11424abe33a04fafe63f1e795cec4811b04f08` |
| `tb371fc-android16-firststage.img` | 80,625,664 B | `fa1422582c96e7f1d5ae5a08765fc62279c0b9f3f5d672d59f47ed5df859c54e` |

Recovery header version 为 2。执行端镜像位于 `outputs/tb371fc-linux618-android16/local-test-078-ashmem-nmi/`。只刷同机 HA1W0JA3 的 A 槽 `recovery_a`，分区容量 104,857,600 B。已验同机原 TWRP 备份大小与 SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。[构建和打包校验](../../evidence/los23/local-test-078-ashmem-nmi-build/)

## 真机结果

- `nmi_watchdog=1`、`watchdog_thresh=4` 和 `watchdog_cpumask=0-7` 均读回。102.30–108.38 秒内，`arm-pmu` 中断在 CPU 0、1、2、3、7 增长。采集未见 GIC 伪 NMI 初始化标记，这组观测只能确认 watchdog 和 PMU 计数，不能确认故障现场的伪 NMI 投递。
- Android watchdogd 的硬超时为 30 秒，接管后将预超时设置并读回为 15 秒。最后一次捕获的成功喂狗在 249.239 秒。采集未见预超时 IRQ 或硬锁死回溯。
- 230.84 秒触发诊断 Zygote。新的 `system_server` 通过音频启动和 Phase 550，进入 Phase 600。该阶段最后一项留下的是 `StatsCompanion` 的进入记录。256.82 秒 `activity`、`window`、Allocator、Composer 都可查询，`sys.boot_completed` 仍为空。最后一条捕获的内核日志在 258.408 秒。
- 北京时间 14:53:42 ADB 不可达，14:54:00 观察到 R108 一级 USB，14:54:13 回到同一台 Fastboot。复位发起者仍未知，本轮未取得桌面或触控验收。[实机日志、USB 时间线与原始采集哈希](../../evidence/los23/local-test-078-ashmem-nmi/)
