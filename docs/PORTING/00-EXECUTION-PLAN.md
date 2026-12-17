# 执行计划

首阶段以 Android 能启动并重复验证显示、触控、CPU、GPU、USB 和 Wi-Fi 为准。任务书的 15 天计划作为参考，按实验结果调整顺序。当前设备仍在做另一 ROM 的移植，优先推进离线实验。 [任务书 V1.0](PROJECT-BRIEF-V1.md)

1. 按 system、vendor/odm、boot、DTBO、vbmeta、模块和 VINTF 分开溯源，记录镜像哈希和分区布局。历史 ColorOS 16 R5 用作正对照。
2. 用 Linux 6.18 硬件线缩短试错周期。单刷新率先点亮整屏，触控先验点按、滑动和四角，CPU 保留温控并跑短负载，GPU 记录硬件渲染器，USB 优先取得 ADB 日志，Wi-Fi 先验扫描、连接和传输。
3. 按系统 SDK、模块与 HAL 依赖、启动格式和 VINTF 选择 ACK 与 ROM/vendor 组合。首轮只处理直接影响启动和六项功能的问题。
4. 用独立工作树和分支尝试驱动、设备树、配置与 ROM 组合。每轮尽量改一个关键变量，记录补丁、构建命令、SHA256、预期现象和实际结果。
5. 六项均有候选、镜像可复编、状态可观测、回退路径明确时，提出首轮整机测试。只能上机定位的问题可提前申请专项测试。提交候选镜像、操作范围、观察点和回退步骤，获得明确授权后再进行真机启动或设备写入。 [验证方案](08-TEST-PLAN.md)

任务见 [Issue #1](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1)。进度见 [10-PROGRESS.md](10-PROGRESS.md)。
