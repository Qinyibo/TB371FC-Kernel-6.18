# 构建基线

[Linux 6.18.64 参考构建与 TB371FC DTB](../../evidence/build/2026-11-20-linux-6.18.64-reference.md)已记录提交、工具链、构建命令、校验与产物 SHA256。

- ARM64 `Image.gz`、两个上游 SM8250 参考 DTB 与 1,418 个参考配置模块已编译并保存哈希。
- TB371FC 最小设备树已用两个干净输出目录复编，DTB 与配置逐字节一致。验证等级为 `BUILD_ONLY`。
- UFS 供电与复位描述已加入编译验证，独立 Linux 镜像确认 Qualcomm host 与 PHY 都可内建。[SDCC2 板级接线与 redriver 时序](../../evidence/dtb/2026-11-20-sdcc2-wiring.md)已加入编译验证。下一步核实 ref-clock 投票、UFS 枚举和 microSD 冷启动电压，再逐步接入已取证的显示与触控。Android 16 ACK 的 50 项[构建依赖已锁定](../../evidence/android/2026-11-20-ack-build-inputs-boot-storage.md)，后续采用目标分支的配置、工具链及 Kleaf 构建入口。
