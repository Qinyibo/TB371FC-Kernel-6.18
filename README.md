# TB371FC Kernel Evolution

Lenovo 小新 Pad Pro 12.7（TB371FC，SM8250）的 Linux 6.18 硬件适配与 Android 内核集成实验仓库。

当前阶段优先做出能上机验证的 Android 原型，先跑通显示、触控、CPU、GPU、USB 和 Wi-Fi。以 ColorOS 16 R5 与 OriginOS iter35 存档作离线对照，独立试验 Linux 6.18 硬件适配与 Android 16 ACK 集成。当前正在移植的 ROM 以镜像和配套证据确认身份后再纳入。

- [协作者本地环境](docs/PORTING/12-COLLABORATOR-SETUP.md)（含 [`env/` 一键环境脚本](env/DEV-ENVIRONMENT.md)）
- [原生 Android 16 × Linux 6.18 全开源 HAL 栈总规划](docs/PORTING/13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md)
- [AI 协同工作流、实操规范与接力提示词](docs/PORTING/14-AI-WORKFLOW-AND-PROMPTS.md)
- [板级硬件参考档案与 DTBO DTS（`board-reference`）](host-work/board-reference/README.md)
- [主机侧脚本与产物哈希](host-work/README.md)
- [第一阶段跟踪](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1)
- [任务书 V1.0](docs/PORTING/PROJECT-BRIEF-V1.md)
- [执行顺序](docs/PORTING/00-EXECUTION-PLAN.md)
- [源码锁定清单](docs/PORTING/02-SOURCE-MANIFEST.md)
- [Android 内核与 ROM 组合决策](docs/PORTING/04-ANDROID-KERNEL-DECISION.md)
- [当前进度](docs/PORTING/10-PROGRESS.md)
- [Linux 6.18.64 参考构建与最小 DTB](evidence/build/2026-11-20-linux-6.18.64-reference.md)
- [六项原型实验状态](evidence/android/2026-11-20-prototype-inputs.md)

离线核对旧版 boot 镜像可使用 `python3 scripts/inspect-boot-v2.py /path/to/boot.img`。脚本只输出 v2 格式信息和分段 SHA256，支持一次输入多份镜像。DTBO 分区可用 `python3 scripts/inspect-dtbo.py /path/to/dtbo.img` 核对 v0 表项及整镜像 SHA256，支持多个表项共享同一 payload。格式见 [AOSP boot image header v2](https://source.android.com/docs/core/architecture/bootloader/boot-image-header#boot-image-header-version-2)和 [DTBO 表结构](https://source.android.com/docs/core/architecture/dto/partitions)。

稳定对照为旧私有仓库的 `baseline-r108@ce77dff2d8c71667e0dad4e5bef5656c88d16842`。真机启动、刷写和分区操作须获明确授权。闭源镜像、固件、校准文件和原始日志保存在本机。
