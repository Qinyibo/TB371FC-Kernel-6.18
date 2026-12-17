# 阻塞和缺口

| 项 | 状态 | 解法 |
| --- | --- | --- |
| 当前移植 ROM 的确切 system/vendor 组合 | `UNKNOWN` | 根据最终离线镜像、清单、system/vendor SDK 和 VINTF 绑定候选 |
| 传统 boot v2 接入 ACK | `UNKNOWN` | 验证 bootloader、ramdisk 和 DTB 约束，先处理独立 vendor_boot/init_boot 与历史布局的差异 |
| 旧 vendor 模块直接移用 | `BLOCKED` | 以两份 vendor 各自 8 个模块的 4.19 vermagic 和 `__versions` 为起点，制定重编、替换及符号检查计划 |
| BOE/Tianma 参数、音频 DSP 与摄像头实际物料 | `UNKNOWN` | 离线解析板级 DTS、底层驱动、DTB 和 DTBO；取得每个值的来源 |
| R108 → Linux 6.18 诊断载荷 | `VERIFIED_ON_DEVICE`（v37） | 八核、完整 CDC、UFS host/PHY 与六个 LUN 枚举。新源码候选独立验收。[v37 实机证据](23-2026-11-27-UFS-PHY-ISOLATION.md) |
| 本会话启动 Ubuntu-24.04 | `RESOLVED` | 已能在 `Ubuntu-24.04` ext4 正常编译打包，并安装 `device-tree-compiler` 1.7.0 与主机端 `pyserial` 3.5。 |
| 无人值守真机接入 | `VERIFIED_ON_DEVICE`（`a2`） | `<DEVICE-SERIAL>`（`spinel` / A 槽 / unlocked / `OPD2413_16.0.0.210(CN01)`）已完成 `recovery_a` 捕获、`run-tb371fc-unattended.py` 队列与 `a2` 免按键自动回退 Fastboot；`b2` 因 `<40 4>` + `wakeup-parent` 复位当前循环于 Stage-1，唤醒后按住音量减进 Fastboot 即可刷回原厂 TWRP。 |
| 源码 A/B/full 与自动回程 | `VERIFIED_ON_DEVICE`（A2） / `BUILD_ONLY`（full） | `a2` 验证看门狗 sysfs 与 `pmic@0/pon@800` 免按键回 Fastboot；`b2` 测得 `<40 4>` + `wakeup-parent` 于 Stage-2 复位；基于实机 `r108-runtime.dtb`/`r108-iomem.txt` 已产出 `full`（`7,702,966,272` B RAM），待拆去 `wakeup-parent` 复测 `b`。 |
| SPMI IRQ 127 | `UNKNOWN` | A/B 沿用已测上升沿。保留 IRQ 计数与日志，定位 PDC 1 下游 PMIC 子中断，暂不提交根因结论。 |
| M2 显示、触控、GPU、Wi-Fi | `BUILD_ONLY` | `m2-linux`（1,375 模块 + 10 DTB）与 `m2-unified`（1,370 模块）已完成 WSL2 源码编包与 `build.sha256` 校验，等待真机 CDC 模块装载验收。 |
| BT、磁吸键盘、SDCC2 | `BUILD_ONLY` | 相关 DTB 与模块已在 `m2-linux`/`m2-android16`/`m2-unified` 编译通过，等待板级实测。 |
| MM8013 电量计 | `BUILD_ONLY` | `fuel-gauge` DTB 与模块已编包通过，等待 Linux 读数同 ColorOS 对照。 |
| PS5169 | `BUILD_ONLY` | 模块已编入 M2 产物（`TYPEC_MUX_PS5169=m`），电源、reset 和 Type-C 端点图待板级节点验证。 |
| PM8150B/SMB1390 充电 | `BLOCKED` | v6.18.64 的 `qcom_smbx` 有 PMI8998 绑定。PM8150B/SMB1390 的原厂 master/slave、votable 与充电策略尚需拆分验证。 |
| QDSP6/TFA9894 音频 | `BUILD_ONLY` | 基于 `tfa98xx_QS.cnt`（`a3f64160...`）与 `TB371FC-6.12@d157b927` 编译出 `snd-soc-tfa98xx.ko` 与 `snd-soc-sm8250.ko` 并通过 `build.sha256`；真机播放路由待验。 |
| Android 16 主线内核配置 | `BUILD_ONLY` | 已补齐 `CONFIG_SECURITY_NETWORK=y` 使 SELinux 与 BinderFS/PSI/BPF/EROFS/F2FS/ZRAM/DM-Verity/Userfaultfd 全部通过 `olddefconfig` 并完成 `m2-android16` 编译（1,372 模块）；真机 Android 启动待测。 |
| CDC 动态模块调试 | `BUILD_ONLY` | `m2-unified`（`7ee28ede...`）共享 Image、`Module.symvers` 与 1,370 `.ko` 已生成并校验，`push-tb371fc-module.py` 已适配 Windows 空串口序列号；待真机加载。 |
| Windows 执行权限申请 | `RESOLVED` | 本会话已具备 WSL2 与 Windows USB ADB/Fastboot/pyserial 执行能力。 |
