# Round 3 状态与交付（简洁版）

2026-11-30 · 全部离线 · 无真机操作
基线 `965d0c2`；每条线独立分支，未合并主线。

---

## D 线 · Evidence 采集器（优先线）

- **分支**：`exp/offline-d-evidence`
- **HEAD**：`aa5f850`（含 `--handshake`，已 push）
- **本轮完成**
  - 多 ADB 端口全量检查；`adb_serial` 精确匹配；server 在线 ≠ shell 正常
  - `note_adb` 计数清零修正；transport 可见性与 snapshot 成功率分离
  - 连续三次快照失败触发 `adb_snapshot_stalled`
  - `serial_ports` 三态（有效列表 / 有效空列表 / 枚举失败）；枚举失败不再制造 `console_detached`
  - 保留 CDC 自动发现、COM 号跟随、三路独立采集
- **验证（Chief 复跑）**：`python -m unittest discover -s tests -p "test_*.py"` → **Ran 28 tests, OK**（含 handshake 2 项）
- **保留的原始数字**：253.712 s（日志停止）、288.207 s（USB 断开）、34.495 s（未记录窗口）、原始 076 回放文件
- **风险**：P1 — 极端边界（COM 频繁抖动）未压测；不影响主判据
- **`--handshake`（新增）**：一个进程独占控制台——读到 `online CPUs: 0` 且 `6.18 handoff ready` 后只写一次 `TB371FC-LINUX618`；60 s 未等到记 `handshake_timeout` 且不写；不关端口避免日志断档\n- **上机条件**：**已达到**
- **下一步命令**：见 `TEST-079-PLAN.md` §3

---

## A 线 · NMI 正对照

- **分支**：`exp/offline-a-nmi`
- **HEAD**：`3f5d9a0`
- **本轮完成**：T3 参与最终 verdict 且必须 `executed=yes`、无 hardlockup 报告；`nmi_watchdog` 写后读回；`watchdog0` state/timeout/timeleft 校验，不满足即拒绝；ping 无法验证即中止；测试 CPU 必须在 `watchdog_cpumask`；`hardlockup_panic` 不可读时 fail closed；修正 `hard_re` 正则；保留 12 s 窗口
- **验证（Chief 复跑）**：`bash los23-nmi-positive-control-test.sh` → **passed=62 failed=0**
- **风险**：P1 — initramfs 阶段执行会使开机延长约 55–65 s（已量化）
- **上机条件**：脚本就绪，**但本轮不执行**（等批准）

---

## B 线 · Framework 二分

- **分支**：`exp/offline-b-framework`
- **HEAD**：`5c1f7dc`
- **本轮完成**：Phase 600 等待加超时；`system_server` PID 唯一性校验；SIGSTOP 前建立独立自动 SIGCONT；ADB 断不导致永久冻结；恢复失败有明确停止条件；结论收窄为「system_server Phase 600 后的执行依赖」
- **验证**：文档级（无脚本），已核对 6 条逐条落实
- **风险**：P1 — 冻结/恢复机制在真机上未验证
- **上机条件**：方案就绪，**本轮不执行**

---

## C 线 · HAL / min-a

- **分支**：`exp/offline-c-hal`
- **HEAD**：`e2e4619`
- **本轮完成**：统计改 **203 unique / 206 declarations / 3 duplicated**；RC 改为**块级删除**而非整文件替换；`qvrd_vndr.rc` 保留 `mkdir /data/vendor/qvr` 与 `vblankoffdelay` 权限；`sxrd.rc` 保留 `mkdir /data/vendor/sxr`；只隔离名单内 6 个 service
- **验证（Chief 复跑）**：`bash scripts/run-min-boot-selftest.sh` → **PASS（29 checks, 0 failed）**，含 revert 后逐文件 sha256 一致
- **风险**：P2 — 仅离线候选，未打包、未刷写
- **上机条件**：候选就绪，**本轮不刷**

---

## 主线状态

- `exp/linux618-source-rebuild` @ `965d0c2` **未改动**
- 五条候选分支均已 push，远程 HEAD 与本地一致
- `review/offline-round1` @ `55c74c1`：审查报告 + **test-079 执行方案**

## 待 ChatGPT 批准

**test-079 完整实验**（方案见 `docs/PORTING/TEST-079-PLAN.md`）：
- 076 基线、只刷 `recovery_a`、不改内核/vendor/cmdline
- 单控制者 + `--handshake`、三路连续采集、ADB 失联继续
- 采集链路在正式实验启动时自检，失败即停
