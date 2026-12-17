# 4.19 厂商模块的离线 ABI 清点 · 2026-11-20

使用 [R5 vendor 镜像](2026-11-20-offline-image-audit.md)的 `/lib/modules/modules.load` 取样。用 `debugfs` 只读提取模块、`readelf` 核对 `.modinfo`，并用 `llvm-objcopy-21 --dump-section __versions` 读取 ARM64 4.19 模块请求的符号及 CRC。八个样本均为 ARM64 小端 ELF，已与 OriginOS iter35 的同名文件逐项哈希比对。

| 模块 | `__versions` 条目 | 声明的其他模块依赖 |
| --- | ---: | --- |
| `lcd.ko` | 24 | 无 |
| `llcc_perfmon.ko` | 24 | 无 |
| `mpq-adapter.ko` | 29 | 无 |
| `mpq-dmx-hw-plugin.ko` | 83 | `mpq-adapter` |
| `msm_11ad_proxy.ko` | 81 | 无 |
| `rdbg.ko` | 35 | 无 |
| `usf_dlkm.ko` | 56 | 无 |
| `wil6210.ko` | 233 | `msm_11ad_proxy` |

去重后为 429 个符号，同一符号在多个模块中的已记录 CRC 一致。关键依赖有 Qualcomm 厂商树的 `msm_audio_ion_*`、`msm_bus_scale_*`、`msm_pcie_*` 和 `qtee_shmbridge_*`。按加载顺序逐一确认 Android 功能调用量，再决定哪些驱动应重编、替换或作为选配。对 [实编 Linux 6.18.64 ARM64 defconfig](../build/2026-11-20-linux-6.18.64-reference.md) 的 `vmlinux.symvers` 比较符号名称。13,825 个导出中有 261 个同名，168 个未匹配。此次配置关闭 `CONFIG_MODVERSIONS`，统计仅覆盖参考内核本体的名字。模块集、CRC、ACK KMI 待另行核对。

## 按模块判定迁移需求

从 `.modinfo` 读出模块说明与总线别名。以下列出需要查证的 Android 与硬件依赖。

| 模块 | 已确认用途或下一项取证 |
| --- | --- |
| `lcd.ko` | LCD 控制抽象层。6.18 有 `drivers/video/backlight/lcd.c`，需核对原 vendor 对 LCD 类节点的调用 |
| `llcc_perfmon.ko` | Qualcomm LLCC PMU 监控。需辨明性能监控需求与正常 LLCC 运行依赖 |
| `mpq-adapter.ko` 与 `mpq-dmx-hw-plugin.ko` | Qualcomm MPQ 与 demux 组合。先查 ROM 是否调用，再评估依赖移植 |
| `msm_11ad_proxy.ko` 与 `wil6210.ko` | 模块自述和 PCI alias 指向 60 GHz WiGig。6.18 有 `drivers/net/wireless/ath/wil6210`。需确认设备是否实际枚举以及 vendor 是否使用 |
| `usf_dlkm.ko` | Ultrasound Framework，旧依赖含 Qualcomm 音频 ION。先确认对应服务和输入设备，再选替代路径 |
| `rdbg.ko` | 只读到 `rdbg module` 说明，保留用途未知并跟踪加载者 |

Linux 6.18.64 参考构建的全模块符号表比较结果为 20,792 个导出记录中 310 个同名、119 个未匹配。名称匹配范围与 [ACK KMI 清单比较](2026-11-20-ack-kmi-vintf.md)分别记录，实际 CRC 和装载仍待后续验证。
