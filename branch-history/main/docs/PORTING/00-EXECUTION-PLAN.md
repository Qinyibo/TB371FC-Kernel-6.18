# 执行计划

项目范围及阶段验收沿用[任务书 V1.0](PROJECT-BRIEF-V1.md)。当前设备正在做另一 ROM 的移植，第一阶段先推进可离线验证的组合分析。

1. 按 system、vendor/odm、boot、DTBO、vbmeta、模块和 VINTF 分开溯源，记录镜像哈希和分区布局。历史 ColorOS 16 R5 用作正对照。
2. 在 ROM 身份未确认时继续推进独立的 Linux 6.18 硬件线。从同型号 6.12 提取可按需迁移的 DTS、显示、触控、电源和音频资料，再用 SM8250 平台参考补齐差异。
3. 依据系统 SDK、厂商模块依赖、启动格式与 VINTF 筛选 ACK 组合。模块和闭源 HAL 独立核验。
4. 确认分支和工具链后分别建立独立工作树，留下每批补丁的来源、依赖、构建命令、配置和产物哈希。
5. 按[验证方案](08-TEST-PLAN.md)记录构建和真机结果。真机启动和设备写操作须经明确授权。

任务见 [Issue #1](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1)。进度见 [10-PROGRESS.md](10-PROGRESS.md)。
