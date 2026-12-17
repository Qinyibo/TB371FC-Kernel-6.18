# 阻塞和缺口

| 项 | 状态 | 解法 |
| --- | --- | --- |
| 当前移植 ROM 的确切 system/vendor 组合 | `UNKNOWN` | 根据最终离线镜像、清单、system/vendor SDK 和 VINTF 绑定候选 |
| 传统 boot v2 接入 ACK | `UNKNOWN` | 验证 bootloader、ramdisk 和 DTB 约束，先处理独立 vendor_boot/init_boot 与历史布局的差异 |
| 旧 vendor 模块直接移用 | `BLOCKED` | 以两份 vendor 各自 8 个模块的 4.19 vermagic 和 `__versions` 为起点，制定重编、替换及符号检查计划 |
| BOE/Tianma 参数、音频 DSP 与摄像头实际物料 | `UNKNOWN` | 离线解析板级 DTS、底层驱动、DTB 和 DTBO；取得每个值的来源 |
| 真机验证 | 暂缓 | 当前设备用于另一 ROM 工程，优先在本地分析样本 |
