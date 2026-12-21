# TB371FC · DECISIONS
修订 249 · 2026-12-17T02:06:37+08:00 · 由 hub.py 生成，禁止手改

- 默认无人静默，明确到场仅当次有效。USB ADB 一上线就恢复已配对无线，同机双路实测。
- 原生修根因，可复现，不绕过保护。所有写入按 V3.8 第五节。带坞或状态不明只留证，不主动触发睡眠或热插拔。
- 机主确认破音、指纹已修复。保留音乐、旋转、HDMI 两面实显与键盘成果，不凭旧报告重开。
- 38、42、46 单列发布目标。45 OTA 另案。现阶段不写 system_a，不清用户数据，不推远端。
- #48 机主裁定：后续工作按双仓 GitHub 流程持续提交（源码仓 Kernel-Evolution 按分支提交推送；归档仓 TB371FC-A17-ACK-Archive-20261216 同步脱敏证据快照与清单，大文件走 Release 资产）；入仓文本必须先脱敏扫描清零，本地完整台账与密钥不直接入仓；仅推两私有仓约定分支，禁 force push 及向其他远端推送；不放宽 A 槽/分区/启泵等设备边界 (D:/capture/TB371FC-20261216-OpenCode/device-bootloop-1216/github-submission-policy-owner-instruction-20261216.md)
- #48 机主补充裁定：GitHub 提交以自动同步为主（计划任务每15分钟增量脱敏同步 Project 台账快照、capture 全量文本、候选与关键镜像清单、工作树未提交差异快照，并自动推送源码仓全分支与归档仓开发线，同步日志留痕 manifests/sync-log.md），人工收尾核验与补跑为辅；大文件先登记 Release 队列，补传由带 --upload-releases 的一轮执行；任何情况下不跳过脱敏扫描、哈希登记与 100MiB 上限分流 (D:/capture/TB371FC-20261216-OpenCode/device-bootloop-1216/autosync-owner-instruction-20261216.md)
