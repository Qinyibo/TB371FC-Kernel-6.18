# TB371FC 第三方 Android 统一移植协作规范

新会话先读 `README.md`、`docs/architecture.md`、`docs/features/README.md`、`docs/resources/README.md` 和 `docs/known-issues.md`。本分支服务 LineageOS、ColorOS 17、AOSP、OriginOS 等第三方 Android 系统，不能把某个 ROM 的用户空间改动无条件回写通用硬件层。

固定底层基线是 ACK 6.18.65、普通 `boot_a`、`dtbo_a`、机内物理 UFS `super`、`userdata` 和 `metadata`。`recovery_a` 永久保留原厂 TWRP 救援入口，禁止刷写。实验性、诊断和失败方案独立登记，默认关闭。

开始当天第一次移植任务时执行一次 `git fetch --all --prune`，核对主要历史分支、当前分支和交接记录，并把远端提交与树差异写入当天审计记录。保留所有历史分支、标签、实机记录和未提交用户改动。

优先复用有 TB371FC 实机记录的同机型、同 SoC 工程以及 Linux、Android 和工具的官方源码。每个补丁登记固定上游 SHA、来源提交、依赖、冲突、应用顺序、构建状态、设备状态和回退方式。补丁应用器发现缺失依赖、重复路径或冲突时立即停止，禁止静默跳过。

TB371FC 的 bootloader 实测对 `fastboot boot` 返回 `FAILED (remote: 'unknown command')`。测试候选内核使用已授权的 `fastboot flash boot_a`，必要时更新 `dtbo_a` 或 `super`，随后 `fastboot reboot`。记录设备身份、镜像 SHA-256、实际输出和启动证据，绝不覆盖 `recovery_a`。

真机是主要验证目标，跳过 QEMU。`BUILD_ONLY`、`DEVICE_VERIFIED`、`PARTIAL`、`BLOCKED` 和 `UNKNOWN` 必须按证据区分。编译通过、模块加载或 HAL 枚举不能写成实机验收。

每完成源码、脚本、配置、资源清单或证据整理，执行 `git status --short`、`git diff`、`git diff --cached` 和 `git ls-files --others --exclude-standard`，把有开发价值的内容纳入 Git。完整内核源码、编译缓存、完整 ROM 和敏感分区备份不进入普通 Git 历史。

构建或资源恢复使用矩池云时先检查 `matcli`、认证状态、节点身份和云端工具链。矩池云凭证只从本机私有凭证文件读取，不写入仓库、日志或回复。无法取得矩池云节点时不得虚构云端构建结果，明确标记 `BLOCKED`。
