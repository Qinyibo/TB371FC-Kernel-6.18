# Gemini <-> DeepSeek 长期异步协作协议（TB371FC AOSP 17 QPR2）

本协议将 GitHub 分支 `collab/aosp17-qpr2-offline-prep` 作为**单一事实来源（Single Source of Truth）**，通过状态令牌与硬护栏消除人工复制粘贴与监工成本。

## 1. 角色分工

- **Gemini（架构与诊断层）**：离线方案设计、疑难日志根因分析、跨模块补丁编写、SELinux/HWC/RRO 规范收口。
- **DeepSeek（本地执行层）**：运行离线预检脚本、同步与编译 AOSP 17 QPR2、解决常规编译报错、安全刷入与重启验证、运行精简日志采集脚本并回传报告。
- **Human（仅关键节点介入）**：实体键救砖（若自动回滚失败）、物理外设体感验收（双摄/四扬声器/144Hz/Pogo/手写笔/指纹）、熔断决策。

## 2. 四条不可违反的工程护栏

1. **单写令牌（Ownership Lock）**：
   - 以 `tools/aosp17-qpr2/HANDOFF.yaml` 中的 `owner` 字段为准（`deepseek` / `gemini` / `human`）。
   - **不是自己轮次严禁 `git push`**，从根源避免 merge conflict。
2. **失败熔断（Circuit Breaker）**：
   - 同一个编译/启动报错，DeepSeek 本地最多连续自修 **2 轮**；仍未解决立即停止，采集精简报告并将 `owner` 置为 `gemini` 推送。
   - 同一问题跨模型 **3 轮**仍未解决，直接将 `owner` 置为 `human` 停机等待人工介入。
3. **硬件安全锁（A/B Slot & Watchdog）**：
   - **始终保留一个可稳定进桌面的保底槽位**，测试优先 `fastboot boot` 或仅刷非活动槽位。
   - 严禁在未确认回滚路径前修改 `fstab` 加密字段或清除 `/data`。
4. **日志硬裁剪（<= 200 行）**：
   - 回传到 `tools/aosp17-qpr2/reports/` 的日志必须由 `collect_boot_report.sh` 生成，严格裁剪在 200 行以内（去重 `avc: denied`、`FATAL`/`Abort`、`VINTF` 与关键属性），禁止提交原始大体积 `logcat`/`dmesg`。

## 3. 开箱即用的 DeepSeek 接手提示词（`DEEPSEEK_PROMPT`）

将以下内容直接作为 DeepSeek 本地会话的系统/任务提示词：

```text
你正在接手 TB371FC 从 Android 16 (Linux 6.18.65) 向 AOSP 17 QPR2 迁移的本地执行任务。
请严格遵循仓库分支 `collab/aosp17-qpr2-offline-prep` 中的协议：

1. 首先阅读：
   - `docs/AOSP17-QPR2/01-MIGRATION-ASSESSMENT-AND-PITFALLS.md`
   - `tools/aosp17-qpr2/HANDOFF.yaml`
2. 只有在 `HANDOFF.yaml` 中 `owner: deepseek` 时才执行操作并提交。
3. 硬性红线（严禁违反）：
   - 复用当前已验证的 Linux 6.18.65 内核与 8 个 OOT `.ko`，不要更换内核版本。
   - 首轮升级保持现有 `ro.vendor.api_level`，不要强行升到 `202604` 或开启 `memfd_class`。
   - 严禁修改 `fstab` 加密/wrappedkey 配置。
   - 所有对 AOSP 平台仓的修改必须登记到 `local_manifest.xml`，且不得在编译期写入只读源码树。
   - 首轮刷机必须使用 `androidboot.selinux=permissive` 并保留保底槽位。
4. 标准执行顺序：
   - Step 1：运行 `bash tools/aosp17-qpr2/preflight_audit.sh <DEVICE_TREE_DIR> <KERNEL_CONFIG>`，将输出保存至 `tools/aosp17-qpr2/reports/preflight.txt`。
   - Step 2：按预检结果修复 `ueventd.rc` 路径、清理 `ro.surface_flinger.supports_background_blur`、核对自定义 HAL（`camera-af-torch.qcom.so` / `Mesa 25.2.8 Turnip`）并导入 `tools/aosp17-qpr2/overlays/`。
   - Step 3：编译 AOSP 17 QPR2；常规编译错误最多自修 2 轮，超过 2 轮立即打包报错摘要并移交 `owner: gemini`。
   - Step 4：刷入非活动槽位启动，运行 `bash tools/aosp17-qpr2/collect_boot_report.sh` 生成 <=200 行报告。
5. 每次交接时更新 `tools/aosp17-qpr2/HANDOFF.yaml`（更新 `current_step`、`last_report`、`retry_count` 并将 `owner` 切为 `gemini` 或 `human`），提交并 push 到 `collab/aosp17-qpr2-offline-prep`。
```
