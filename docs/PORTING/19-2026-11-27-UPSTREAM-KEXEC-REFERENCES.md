# 2026-11-27 · 同机型 kexec 参考与 R108 对照

每日上游检查已完成。协作仓库 `exp/native-display-6.18` 仍为 `9ae8564`，当前协作分支为 `8f8483d`，第一阶段 Issue 无新评论。本机 `AGENTS.md` 按用户对话记录了设备实测不支持 `fastboot boot`，同一测试设备和 A 槽经核对后可直接写入 `recovery_a`。

## 优先复用的参考

| 来源 | 用于本项目的证据 |
| --- | --- |
| [TB371FC-6.12 R226 真机记录](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/r226/README.md) | 作者验证了 4.19 recovery 从 microSD 校验并经 kexec 启动 6.12，具备桌面、触控和 USB3 外设证据。其设备使用 B 槽。 |
| [同机型 R38 交接脚本](https://raw.githubusercontent.com/oproskyrin/TB371FC-6.12/d157b92721fbeeab823f56a677b3593babf3afe6/initramfs/execute-linux-6.12-r38) | 作者观察到普通 kexec 后 WLAN 仍在线，记录了在第一阶段解除 CNSS 绑定的真机结果。R108 已知的看门狗关闭方式继续沿用本机实测的 `watchdog_v2.enable=0`。 |
| [同机型 R87 单内存区实验](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/scripts/build-linux-6.12-r87-minimal-kexec-bank-dtb.sh) | 复用缩小第二阶段物理地址范围的排查方法，装载窗口用本机测量值。R87 脚本只提供打包证据。 |
| [同机型 6.12.114 配置](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/experimental/community-handoff/reference/kernel-6.12.114/config) 与 [R191 启动脚本](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/scripts/r191-recovery/tb371fc-autoboot-612) | 4 KiB、48 位 VA、关闭 KASLR/EFI、内建 GENI 控制台。参考脚本的 UART 是 `0x988000`，与本机 6.18 DTB 的 stdout 节点一致。已添加可选 `configs/tb371fc-linux618-kexec-early.config`，尚未生成相应 6.18 内核。 |
| [Linux 主线 Xiaomi elish SM8250 DTS](https://kernel.googlesource.com/pub/scm/linux/kernel/git/torvalds/linux/+/b3438e5ca785565a65ef231bc03cd5a05c3be5c7/arch/arm64/boot/dts/qcom/sm8250-xiaomi-elish-common.dtsi) | 同 SoC 的 cont-splash 和 ramoops 绑定参考。其 ramoops 地址 `0xb0000000` 在 TB371FC 对应 CNSS 区域，使用本机内存图单独定址。 |

[Xiaomi Pad 6 pipa Linux 镜像工程](https://github.com/TheMojoMan/xiaomi-pipa) 保留为同 SoC 的打包和用户空间参考。它的启动槽位和 DTBO 操作属于另一款设备，TB371FC 的交接以同机型 R226 及本机证据为准。

## 本机对照

R108 三份原 DTB 均有默认启用的 `/soc/qcom,cnss-qca6390@b0000000`，内建配置含 CNSS2/QCA6390。v5 只在 R108 阶段禁用该节点，保留 6.18 Image、第二阶段 DTB、initramfs 和已有的一次触发流程。载荷装载后读取运行时 DTB 确认禁用，并核查 cnss2 未绑定；若检查失败，卸载载荷。

- v5 `tb371fc-r108-kexec-v5-no-cnss.img`，SHA256 `84606517619efcc32bcfaeafbb851d6d567ef2e6c5d3c33824c959a230e4e60d`
- v6 `tb371fc-r108-kexec-v6-single-bank.img`，SHA256 `06308ad4130b44d44e34266b6d05dac3c8b2b89bdb214bbf142c8896ba578c35`。单独限制第二阶段 `/memory/reg` 为本机的 `[0xa4000000, 0xae200000)`，对应 162 MiB。R108 的装载窗口未变。

v5 已在同一台 spinel 的 A 槽写入。R108 报告 `kexec_loaded=1`，运行时 CNSS 禁用检查通过，并接收主机一次触发。至第 150 秒，主机仍未见第二阶段 CDC。禁用 CNSS 单独不足以取得 6.18 日志。v6 离线逐项解包通过，与 v5 仅有第二阶段 DTB 和相应校验和变化。随后在同一设备和 A 槽实测，R108 再次确认 CNSS 禁用、装载成功并收到唯一触发，观察 150 秒后仍无 6.18 CDC；主机只看到第一阶段枚举。两种 RAM 描述均未取得第二阶段日志，尚无法区分内核入口之前和之后的停点。按用户要求保留最新 v6 于 `recovery_a`。

产物、串口及 USB 时间线保存在本机 `artifacts/2026-11-27/`。

## 不依赖 USB 的入口标记

将 [同机型 6.12 的早期 framebuffer 标记](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/mainline-port/patches/0005-arm64-add-tb371fc-early-framebuffer-marker.patch) 移植为独立可选补丁 `patches/diagnostic/0002-arm64-tb371fc-kexec-entry-fb.patch`。6.18 在 `record_mmu_state` 之后、保存引导参数之前绘制标记，检测到 MMU 已开启时跳过物理访问。只使用 x6–x8，保留 x0–x3，不改变原有 granule 检查。目标为本机运行时 FDT 已声明的 `0x9c000000` 起始的 0x2300000 字节 splash 保留区，只写其中前 8 MiB。观察到颜色变化可定位到真实内核入口；若固件已经停止扫描该缓冲区，缺少颜色不足以定位。

已在锁定的 Linux 6.18.64 源文件上通过补丁应用检查，并交叉汇编、反汇编了新增的 ARM64 指令。完整 6.18 Image 尚未重建。构建时将 `configs/tb371fc-linux618-kexec-early.config` 合并到现有诊断配置，再按需启用 `CONFIG_TB371FC_KEXEC_ENTRY_FB=y`。纯 UART 对照可使用同机型参考脚本的 `earlycon=qcom_geni,0x988000`，需接通实际 UART。
