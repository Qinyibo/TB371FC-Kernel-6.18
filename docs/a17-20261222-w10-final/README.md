# TB371FC · W10-FINAL 增量更新（2026-12-22）

> **后续更新**：2026-12-22 11:50 已推进到 W12-POGOFIX / V23-HALL 等 P2/P3 增量，见 [../a17-20261222-p2p3/README.md](../a17-20261222-p2p3/README.md)；本目录保留 W10-FINAL 当时快照原样。

本目录是 `docs/a17-20261222/`（覆盖 2026-12-18 至 2026-12-22 03:30 快照）之后的最新增量：Antigravity（Gemini 会话 `37487d7c-c346-4d02-af34-43bcbcd80cd7`）在 2026-12-22 完成 **W10-FINAL**，修复 TB371FC 在 Android 17 QPR2 + ACK 6.18.65 上偶发的启动黑屏挂死 / DRAM 吞吐坍塌问题，并完成 60/60 轮连续重启实机验证。本目录只新增，不修改既有归档内容。

## 1. 最新实装基线（2026-12-22 09:24 +08:00）

| 分区 | 版本 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W10-FINAL** | 31,674,368 | `4995f8c017aca93de8a30a7e6b76621f6ea130617ff8ddb6a7f69f79eeb60aae` |
| `vendor_a` | V18 | 111,747,072 | `8c7bf6592add61262bafcd8e474d4eff9d79f57bc932668ccb241331c3c8b3c3` |
| `system_a` | S04-SHADE47 | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- 回退链：`boot_a` W10-FINAL → W02（`e3380fad…`）→ W01（`e10d2031…`）→ K2（`df6d1f83…`）
- W10-FINAL Build ID `9b1677860049b6d4560802d38b4691e317d6c540`，`hdr_v=2 cmd1_len=430 cmd2_len=0`，`.config` `9b1d2bcd…` 与 `Module.symvers` `a0bea1e2…` 一致，零诊断符号泄漏。

## 2. 根因与修复

- **根因**：bootloader 遗留双 DSI continuous splash（`INTF_1/INTF_2 active=0x6`、`CTL_0 ctl_act=0x1`）在 kernel handoff 后仍持续扫描；`msm_mdss_enable()/disable()` 在子设备 probe 期间反复门控 `DISP_CC_MDSS_MDP_CBCR (0xaf0200c: 0x80000220 -> 0x221)` 并重写 UBWC，而 `dpu_kms_halt_legacy_scanout()` 约 3–9 s 后才执行。`W09-CORE-DIAG` 将根因精确到单寄存器位：置位 `0xaf0200c BIT(0)` 的瞬间吞吐从 269/363 us 跌至 8800/9020 us，`t=1.948 s` 再次置位又恢复。
- **补丁 1**：`patches/0011-dpu-kms-w07-clean.patch`（保留自 W07）——`dpu_kms.c` DPU teardown 清理与 `dpu_kms_global_obj_fini()` NULL 保护。
- **补丁 2**：`patches/0012-msm-mdss-w10-halt-fw-scanout.patch`（W10）——首次 `msm_mdss_enable()` 成功开时钟后、写 UBWC/disable 之前，通过 DT 子节点 `qcom,sm8250-dpu` 的 reg 资源一次性停掉残留固件扫描输出（等待 active 清零、置 CTL halt 位等待清零）。无硬编码物理地址、无 `reboot.c` 改动、无诊断符号、保留原生 `schedutil`。

## 3. 实机验证

- `W09-HALT-EARLY` 30/30 + `W10-FINAL` 30/30 = **连续 60/60 轮无值守 ACK→ACK 重启全过**（相对原约 22% 失败率 `p = 0.78^60 ≈ 3.4e-7`）。
- W10-FINAL 30 轮：`dt` 34.58–41.31 s，`up` 17.40–24.50 s，0 失败、0 `fb`、0 `ctl_fail`、0 `ctl_retries`；dmesg 均见 `halted firmware scanout (active=0x6 still=0x0 ctl_act=0x1 ... ctl_fail=0x0)` 与 `Disabled firmware scanout (4 interfaces, 6 CTLs, active=0x0, ...)`。
- 三分区回读一致；收尾健康复核：`sde54` 前 512 KiB 全零（`07854d2f…`）；`misc` 旧 `bootonce-bootloader` 已备份并清零（`e5a00aa9…`）；`b01.attempt` 保留；`schedutil`、音量 1/15、PPS `enable=N`、Wi-Fi 启用、WoWLAN（`disconnect` + `gtk_rekey_failure`）、144 Hz HDR `[2,3,4]`（420.0/0.323 nits）、JamesDSP Effect ID 19、303 项服务全部正常。

## 4. 本目录文件

| 文件 | 内容 |
| --- | --- |
| `W10-FINAL-20261222.md` | 里程碑交接（根因、补丁、构建、验收、证据、下一步/边界） |
| `BASELINE.md` | 2026-12-22 09:24 的完整基线快照（脱敏） |
| `w10-final-receipt.json` | W10-FINAL 收据（脱敏；含镜像哈希、回读、清理、验收摘要） |
| `w10final-30boot.json` | W10-FINAL 30 轮重启逐轮数据与 dmesg 摘要（脱敏） |
| `patches/0011-dpu-kms-w07-clean.patch` | W07 DPU teardown 清理补丁（W10 前置保留） |
| `patches/0012-msm-mdss-w10-halt-fw-scanout.patch` | W10 原生最小修复补丁 |
| `repro/README.md` | 协作者复现/构建/验收参考与快速接手清单（脱敏脚本、构建日志、W09-CORE-DIAG 根因摘录、`repro/INDEX.csv`） |
| `../a17-20261222/` | 2026-12-18 至 2026-12-22 03:30 的前一批增量归档（未改动，已加指针指向本目录） |

## 5. 对应仓库与提交

- 私有开发仓 `Qinyibo/TB371FC-Kernel-Evolution`，分支 `exp/a17-qpr2-batch3`：
  - `0febb83ecc57fe0eb148d02c8336e27b58ef8b9d` — `a17: add W10-FINAL display boot fix (W07 DPU teardown + early halt firmware scanout)`（两份补丁）
  - `f263e0b2e3cd11847721d3ddbd5177caf7f01928` — `docs(a17): record W10-FINAL boot hang fix, verification and rollback chain`（里程碑文档）
  - `ab0d2f9bf1325a1fbafe8e66d955f415760dc146` — `a17: archive W10-FINAL build scripts, logs and W09-CORE-DIAG excerpt for collaborators`（`aosp17/kernel/unified/w10-final/` 脚本/日志/摘录/复现说明 + README 增量说明）
  - `71bd7f67c2ae3656fe51e8b2607034efcd8c15d0` — `a17: add W10-FINAL receipt and 30-reboot verification evidence`（`evidence/a17/` 收据与 30 轮证据）
- 本公开仓 `Qinyibo/TB371FC-Kernel-6.18`，分支 `android-17`：本目录为对应脱敏归档提交（含 `repro/`）。

## 6. 边界与未完成项

- 本轮修复的是“偶发启动黑屏挂死/DRAM 坍塌/陈旧 DMA 页/`ctl_0 -22`/apexd·vold 失败”；不影响 V18 音频/HDR 与 S04-SHADE47。
- 私有仓 `aosp17/kernel/unified/` 的标准 `build.sh`/`src.id`/`code.sha256` 清单尚未纳入本轮隔离树输出，并入统一基线前需重跑两次独立 clean build 并更新锁定清单。
- 剩余人工/观察项：`#47` 真实镜像投屏三阶段人工复核；`#24` 机主主观音画验收与 DRM/Widevine；`#08D` 拔线长睡 3 轮；偶发 TWRP `adb reboot` 无背光挂起继续观察；`#10C` 保持 `blocked` / `enable=N`。
