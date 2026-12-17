# TB371FC Kernel Evolution

> **分支导航（2026-12-17）**：本仓现有 49 个分支，完整分类/哈希/日期见 [BRANCHES.md](BRANCHES.md)。三条主线：Android 17 exp/a17-qpr2-batch3；Android 16 collab/ack618-usb-bugfix；Linux 6.18 纯内核 exp/native-display-6.18。main 为早期历史入口。本轮只增索引，不删除/不改名已有分支。

Lenovo 小新 Pad Pro 12.7（TB371FC，SM8250）的 Linux 6.18 硬件适配与 Android 内核集成实验仓库。

当前阶段先离线筛选 system、vendor/odm、boot/DTBO 和内核的组合。以已存档的 ColorOS 16 R5 为历史对照，独立评估 Linux 6.18 和 ACK 路线。当前正在移植的 ROM 以其镜像和配套证据确认身份后再纳入。

- [第一阶段跟踪](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1)
- [任务书 V1.0](docs/PORTING/PROJECT-BRIEF-V1.md)
- [执行顺序](docs/PORTING/00-EXECUTION-PLAN.md)
- [源码锁定清单](docs/PORTING/02-SOURCE-MANIFEST.md)
- [Android 内核与 ROM 组合决策](docs/PORTING/04-ANDROID-KERNEL-DECISION.md)
- [当前进度](docs/PORTING/10-PROGRESS.md)
- [Linux 6.18.64 参考构建与最小 DTB](evidence/build/2026-11-20-linux-6.18.64-reference.md)

离线核对旧版 boot 镜像可使用 `python3 scripts/inspect-boot-v2.py /path/to/boot.img`。脚本只输出 v2 格式信息和分段 SHA256，支持一次输入多份镜像。DTBO 分区可用 `python3 scripts/inspect-dtbo.py /path/to/dtbo.img` 核对 v0 表项及整镜像 SHA256，支持多个表项共享同一 payload。格式见 [AOSP boot image header v2](https://source.android.com/docs/core/architecture/bootloader/boot-image-header#boot-image-header-version-2)和 [DTBO 表结构](https://source.android.com/docs/core/architecture/dto/partitions)。

稳定对照为旧私有仓库的 `baseline-r108@ce77dff2d8c71667e0dad4e5bef5656c88d16842`。真机启动、刷写和分区操作须获明确授权。闭源镜像、固件、校准文件和原始日志保存在本机。
