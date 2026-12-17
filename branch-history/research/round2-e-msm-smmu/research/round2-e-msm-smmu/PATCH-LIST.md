# 补丁清单

基线是 ACK `c22205f6c5bc5c483d45ffd8d39340a505976a2a`（Linux 6.18.65）。行号属于这一棵树。dry-run 只在虚拟机的临时副本上做，没有改 Evolution 仓库里的内核源码，也没有改 ACK 树。

证据等级定义见 [README.md](README.md)。本文件不把任何条目写成硬锁死根因。

## 1. Michael Burch：kickoff 前计入 pending frame

| 项 | 内容 |
|---|---|
| 标题 | `drm/msm/dpu: count the pending frame before kicking it off` |
| 作者 / 日期 | Michael Burch `<me@michaelburch.net>`，Tue, 13 Oct 2026 12:27:00 -0500（v2） |
| 原提交 SHA | 没有。2026-12-02 在 Torvalds 主线、`linux-6.18.y`、drm/msm `msm-next` 的 `dpu_crtc.c` 历史、`drm-misc-next` 该文件最近提交里都没有这条标题。检索摘要里出现过的 `8cc8441c63a33addc5000cc2ffb1005c0a8221b2` 在 `git.kernel.org` 返回 bad commit reference，已丢弃 |
| 链接 | Message-ID `<20261013172703.12273-1-me@michaelburch.net>`。正文镜像：<https://lore-kernel.gnuweeb.org/dri-devel/20261013172703.12273-1-me@michaelburch.net/T/>。规范地址：<https://lore.kernel.org/dri-devel/20261013172703.12273-1-me@michaelburch.net/> |
| 适用版本 | 邮件 `base-commit: 24a19b953e2a3d0ea5a8c4951a0ab8f32720c907`，`git.kernel.org` 该对象的页面标题是 Linux 7.3-rc7。`Fixes: ad06972d5365 ("drm/msm/dpu: Reorder encoder kickoff for CWB")`。完整 SHA `ad06972d5365b2b4107cfc7264b072a8091876b5`，作者 Jessica Zhang，提交日期 2025-03-05 |
| 是否已在 ACK 6.18.65 | 缺失 |
| 依赖 | 本树已经包含被修复的顺序：`dpu_crtc_commit_kickoff()` 先 kickoff，再增加 `frame_pending`。引入该顺序的 `ad06972d5365b2b4107cfc7264b072a8091876b5` 在 drm/msm 的 `dpu_crtc.c` 历史中。不依赖 Jun Nie 的补丁，两者改不同文件 |
| 能否干净移植 | 能。7.3-rc7 与 ACK 6.18.65 从 `dpu_crtc_kickoff_clone_mode()` 到 `dpu_crtc_reset()` 的函数体逐行相同。`patch --dry-run -p1` 四段 hunk 均成功，偏移 -52 行（Hunk #1 落到 985，#2 落到 1023，#3 落到 1082，#4 落到 1091） |
| 移植风险 | 见下方。风险是行为窗口，不是补丁冲突 |
| 证据 | E2 |

ACK 6.18.65 现状（`drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c`）：

- `1017-1022`：clone mode 先 `dpu_encoder_kickoff()`，再 `dpu_encoder_start_frame_done_timer()`，此时还没有增加 `frame_pending`。
- `1070-1074`：普通路径在循环里 kickoff 并启动定时器。
- `1077`：循环结束之后才 `atomic_inc_return(&dpu_crtc->frame_pending)`。
- `671-673`：`dpu_crtc_frame_event_work()` 在 `frame_pending < 1` 时忽略 frame-done，不减计数。
- `1085`：`reinit_completion(&dpu_crtc->frame_done_comp)` 仍在 kickoff 之后。frame-done 本身经 `dpu_crtc_frame_event_cb()`（`711-744`）排队到 kthread，不是在硬中断里直接 `complete_all()`。

补丁把计数挪到两条 kickoff 路径里、启动硬件之前，并抽成 `dpu_crtc_count_pending_frame()`。clone mode 在找不到 realtime / writeback encoder 而返回 `-EINVAL` 时不会计数。

风险：

- 邮件作者的测试平台是 Dell XPS 13 9345（X1E80100，120 Hz eDP，video mode）。TB371FC 是 SM8250、Novatek 双链路 DSI。补丁逻辑与 SoC 无关，但没有在 SM8250 上的作者测试。
- v2 说明 clone mode 与 writeback 未测。TB371FC 当前路径不是 clone mode。
- 计数提前之后，kickoff 过程中到达的 frame-done 会被记入。`reinit_completion()` 仍留在函数末尾。因为完成事件走 kthread work，通常晚于 `commit_kickoff()` 返回；若该 work 在 `reinit_completion()` 之前跑完，等待方会丢掉这一次 completion。这是补丁自身的顺序，不是移植时多出来的冲突。
- 邮件描述的现象是空闲桌面 vsync 中断不停止、`frame_pending` 泄漏，以及带宽不释放。这和 test-145 的物理页清扫锁死不是同一条证据链。

## 2. Jun Nie：encoder 不忙时删除 timeout timer

| 项 | 内容 |
|---|---|
| 标题 | `drm/msm/dpu: delete timeout timer when encoder is not busy` |
| 作者 / 日期 | Jun Nie `<jun.nie@linaro.org>`，Thu, 3 Sep 2026 22:29:42 +0800 |
| 原提交 SHA | 没有。同一检索范围内 `dpu_encoder.c` 历史没有这条标题。该文件在 `msm-next` 上晚于这封邮件的提交是 `32d04280ddebb6eb964990931b0f1001f63b35e7`（Joonhoe Kim，2026-10-03，`drm/msm/dpu: disable the slave encoder before the master`），内容不是这个定时器修复 |
| 链接 | Message-ID `<20260903143004.1026181-1-jun.nie@linaro.org>`。正文镜像：<https://lore.landau.one/lkml/20260903143004.1026181-1-jun.nie@linaro.org/>。规范地址：<https://lore.kernel.org/dri-devel/20260903143004.1026181-1-jun.nie@linaro.org/> |
| 适用版本 | `Fixes: 95bbde1d0d07 ("drm/msm/dpu: Start frame done timer after encoder kickoff")`。完整 SHA `95bbde1d0d079f958c0f27c94ec0e2151cb1398c`，作者 Jessica Zhang，提交日期 2025-03-05 |
| 是否已在 ACK 6.18.65 | 缺失。早退路径没有删定时器 |
| 依赖 | `95bbde1d0d07` 已在本树：定时器在 kickoff 之后由 `dpu_encoder_start_frame_done_timer()` 启动（`dpu_encoder.c:2125-2136`，调用点 `1021-1022` 与 `1072-1073`）。不依赖 Burch 补丁才能编译 |
| 能否干净移植 | 能。`patch --dry-run -p1` 唯一 hunk 成功，落到 `dpu_encoder.c:1564`，偏移 -9 行。只增加 15 行，使用本树已有的 `timer_delete()` |
| 移植风险 | 见下方 |
| 证据 | E2 |

ACK 6.18.65 `dpu_encoder_frame_done_callback()`：

- `1562-1575`：事件是 DONE / ERROR / PANEL_DEAD，且 `frame_busy_mask[0]` 已经是 0 时直接 return。这里没有 `timer_delete()`。
- `1578-1589`：mask 原先非 0、本次清掉最后一位之后，才 `atomic_set(frame_done_timeout_ms, 0)` 并 `timer_delete()`。

邮件里的窗口是：`dpu_encoder_kickoff()` 先置 busy bit，frame-done IRQ 在定时器武装前把 bit 清掉并调用一次当时尚未 pending 的 `timer_delete()`，随后 `dpu_encoder_start_frame_done_timer()` 把定时器武装起来。此后 callback 走 `1566` 的早退，定时器不再被取消。

风险：

- 早退路径也覆盖 autorefresh “没有 waiter” 的 frame-done。补丁用 `atomic_read(&frame_done_timeout_ms)` 做门闩，避免在超时值已是 0 时删定时器。若一次无 waiter 的回调与新一帧的 `mod_timer()` 交错，仍可能取消本该保留的定时器。邮件没有给出这条交错的测试。
- 若武装定时器之后再没有任何 frame-done / error 回调，早退路径不会再进来，孤儿定时器仍会触发。Burch 的补丁不移动 `dpu_encoder_start_frame_done_timer()`，所以这一窗口还在。
- 作者的复现是 `modetest` 暂停后反复 `rtcwake`，报错是 `enc35 timeout pending`。TB371FC 日志里的 `enc33 frame done timeout` 在 test-124 / 127 / 128 / 145 的锁死里可以是 0。知识库已把该打印视为全核停响应时的伴生现象。本补丁对得上的是假超时打印，对不上 test-145 的物理页清扫。

## 3. `3d6a000.gmu` 造成 gcc / gpucc `sync_state` 挂起

### 3.1 本树机制（已核对，不是待移植补丁）

| 项 | 内容 |
|---|---|
| 现象文本 | `gcc-sm8250 100000.clock-controller: sync_state() pending due to 3d6a000.gmu` 与 `sm8250-gpucc 3d90000.clock-controller: sync_state() pending due to 3d6a000.gmu` |
| 本仓库日志 | `evidence/los23/test-090-dpu/console-cdc.txt:18765-18766`。同句还出现在 `evidence/los23/test-081-r2-reset/run5-console-cdc.txt:18766-18767`、`evidence/los23/local-test-054-sdcc2-android/stage2-excerpts.txt`、`local-test-055`、`local-test-056`。这些历史日志的 Image 哈希本轮没有逐条重核 |
| 打印点 | `drivers/base/core.c:1842-1854`，`fw_devlink_dev_sync_state()`。supplier 有 `sync_state`、link 仍是 managed 且不是 `DL_STATE_ACTIVE`、并且 `fw_devlink_sync_state == FW_DEVLINK_SYNC_STATE_STRICT` 时，把 consumer 名字打出来 |
| 设备 | `arch/arm64/boot/dts/qcom/sm8250.dtsi:3003-3025`，`gmu@3d6a000`，compatible `qcom,adreno-gmu-650.2` / `qcom,adreno-gmu`。clocks 同时引用 `&gpucc` 与 `&gcc`，power-domains 是 `GPU_CX_GDSC` 与 `GPU_GX_GDSC` |
| 驱动 | `a6xx_gmu.c:2026-2040`，`a6xx_gmu_init()` 用 `of_find_device_by_node()` 取得 platform device 并 `pm_runtime_enable()`，没有 `platform_driver`。`adreno_device.c` 只注册 `adreno_driver`。本仓库 `host-work/outputs-raw/tb371fc-linux618-adreno-20261128/run-probe/gpu/probe.log:2` 记录 `3d6a000.gmu driver=unbound` |
| 时钟驱动自身 | `gcc-sm8250.c` 与 `gpucc-sm8250.c` 全文没有 `sync_state` 字符串。`gcc-sm8250.c:3659`、`gpucc-sm8250.c:324` 调用 `qcom_cc_really_probe()`。警告来自 devlink，不是这两个文件里手写的回调 |
| 证据 | 警告机制 E3。E3 只说明“未绑定的 GMU consumer 会让 gcc/gpucc 打出这句”，不说明它造成 test-145 的硬锁死 |

test-125 在同一套显示 / Adreno 650 路径上、zygote 关闭时连续跑过 10 分钟（`ACK-KNOWLEDGE.md` 第 7 节）。该内核同样没有 GMU platform driver，因此这句 `sync_state` 挂起不能单独解释“一写到某段物理页就锁死”。

### 3.2 上游修复系列：给 GMU 挂上 driver

系列 Message-ID 前缀 `20261030-gmu-sync-state-fix-v2`。作者 Akhil P Oommen，邮件日期 2026-10-30，Rob Clark 于 2026-11-27 合入 `https://gitlab.freedesktop.org/drm/msm` 的 `msm-next`。功能提交的说明直接引用了同类警告（示例设备是 kaanapali 的 `3d37000.gmu`，不是 SM8250 的 `3d6a000.gmu`）。

按 git 父链从旧到新：

| 序 | 标题 | SHA | 链接 | 角色 |
|---|---|---|---|---|
| v2-1 | `drm/msm/adreno: Fix invalid drvdata typecast in adreno_remove()` | `c7bef0a5cc4d5fb0eeb72db4d0b79e139f4266fe` | <https://gitlab.freedesktop.org/drm/msm/-/commit/c7bef0a5cc4d5fb0eeb72db4d0b79e139f4266fe> | 修 `adreno_remove()` 把 drvdata 当成 `msm_drm_private`。`Fixes: 643515a9cd09` |
| v2-2 | `drm/msm/adreno/a6xx: Mark cxpd device_link as stateless` | `83c3e3e71bc057e2919e159a63537daa968088d2` | <https://gitlab.freedesktop.org/drm/msm/-/commit/83c3e3e71bc057e2919e159a63537daa968088d2> | cxpd 虚拟设备没有 driver。不标 `DL_FLAG_STATELESS` 时，给 GMU 挂 driver 会在 `device_links_driver_bound()` 打出 WARNING |
| v2-3 | `drm/msm: Keep DRM private data separate from GPU drvdata` | `d664dba6751f4889a44811f74337997dcf7cc518` | <https://gitlab.freedesktop.org/drm/msm/-/commit/d664dba6751f4889a44811f74337997dcf7cc518> | DRM priv 改走 devres，component bind 从 master 取回 |
| v2-4 | `drm/msm/adreno: Simplify adreno_probe()` | `43e75e5c03b3672fca347653ef840ad811278956` | <https://gitlab.freedesktop.org/drm/msm/-/commit/43e75e5c03b3672fca347653ef840ad811278956> | 去掉 `amd,imageon` 特殊分支 |
| v2-5 | `drm/msm: Always use component model for standalone GPU` | `09ddeb76eb7e58e161a59c15a3fbda84add31c41` | <https://gitlab.freedesktop.org/drm/msm/-/commit/09ddeb76eb7e58e161a59c15a3fbda84add31c41> | 单独 GPU 也变成 component master，为 GMU 当 peer component 做准备 |
| v2-6 | `drm/msm: Attach a driver to the GMU` | `0d5461dd40f021eaec452876838a3caa440d738d` | <https://gitlab.freedesktop.org/drm/msm/-/commit/0d5461dd40f021eaec452876838a3caa440d738d> | 真正让 GMU 绑定 driver，并让 devfreq 改到 master bind 之后注册。diff 约 463 行，9 个文件 |
| v2-7 | `drm/msm: Remove dead gpu_ops parameter from msm_drm_init/uninit` | `78aec96796bbefd9fc5e3a9940f312ff438c9b41` | <https://gitlab.freedesktop.org/drm/msm/-/commit/78aec96796bbefd9fc5e3a9940f312ff438c9b41> | v2-5 之后 `gpu_ops` 参数成为死代码 |
| v2-8 | `drm/msm: Consolidate msm_gpu_probe into msm_drv_probe` | `3fd1cb78beef42d2c5389fa2ec92a3bb5ae1fd2c` | <https://gitlab.freedesktop.org/drm/msm/-/commit/3fd1cb78beef42d2c5389fa2ec92a3bb5ae1fd2c> | `msm_gpu_probe()` 改成调用 `msm_drv_probe()` |

| 项 | 内容 |
|---|---|
| 是否已在 ACK 6.18.65 | 整组缺失。`msm_drv.c:57-66` 仍有 `separate_gpu_kms` / `msm_gpu_no_components()`。`a6xx_gmu.c` 没有 `a6xx_gmu_probe()` |
| 能否干净移植 | 不能。v2-6 的父提交已经改写 probe 与 component。单独挑 `0d5461dd40f0` 没有在 6.18.65 上做 dry-run，因为父链不在本树，单独套用对不上 `a6xx_gmu_init(struct a6xx_gpu *, struct device_node *)` 这套调用 |
| 移植风险 | GMU 与 GPU 的 probe 顺序、`pm_runtime_enable()` 被调用两次、devfreq / thermal 在 GMU 尚未 bind 时到达、standalone GPU 与 KMS+GPU 两条路径分叉。TB371FC 走的是带显示的 MSM DRM，不是“只有 GPU”的机器，但 v2-3 到 v2-5 仍会碰到 `msm_drv.c` 的 component 匹配 |
| 证据 | 系列文本与“本树没有 GMU driver”为 E2。它能解释第 3.1 节的警告，这一点是 E3。它没有被证明能改变 test-145 的锁死 |

v2-1 的 git 父提交是 `48fd2742c93b5dffb3803c0ede7df81e4417f0d1`（下面的 A650 protect 补丁）。那是分支上更早的无关提交，不是本系列的功能依赖。

### 3.3 SM8250 `arm-smmu-qcom`：本树已经有的部分

这些不是待移植项。列出是为了避免把已经在 6.18.65 里的匹配再移植一次。

| 对象 | ACK 6.18.65 位置 | 对应上游 | 证据 |
|---|---|---|---|
| `iommu@3da0000` | `sm8250.dtsi:3057-3059`，compatible `qcom,sm8250-smmu-500`, `qcom,adreno-smmu`, `qcom,smmu-500`, `arm,mmu-500` | 设备树节点本身 | E2 |
| `iommu@15000000` | `sm8250.dtsi:5875-5876`，compatible `qcom,sm8250-smmu-500`, `qcom,smmu-500`, `arm,mmu-500`（没有 `qcom,adreno-smmu`） | apps SMMU，不是 Adreno SMMU | E2 |
| 驱动匹配 | `arm-smmu-qcom.c:734`，`qcom,sm8250-smmu-500` → `qcom_smmu_500_impl0_data`，其中 `adreno_impl = &qcom_adreno_smmu_500_impl`（`701-705`、`624-631`） | 节点带 `qcom,adreno-smmu` 时走 Adreno impl（`644-645`） | E2 |
| 关闭 SM8250 PRR | `arm-smmu-qcom.c:366-370` 在 `qcom,sm8250-smmu-500` 上不安装 `set_prr_bit` / `set_prr_addr` | `b9bb7e814cd0c3633791327a96749a1f9b7f3ef4` `iommu/arm-smmu: disable PRR on SM8250`，Dmitry Baryshkov，2025-07-05。`Fixes: 7f2ef1bfc758` | E2，已在本树 |
| stall 在设备上电时写 SCTLR | `arm-smmu-qcom.c:111-147`，`pm_runtime_get_if_active()` 成功才改 `CFCFG` | `70892277ca2dbad30ce89acf62fb62045d4bc59b` `iommu/arm-smmu-qcom: Make set_stall work when the device is on`，Connor Abbott，2025-05-20 | E2，已在本树 |
| Adreno SMMU threaded IRQ | `qcom_adreno_smmu_500_impl.context_fault_needs_threaded_irq = true`（`631`），v2 impl 在 `621` | `1650620774fa83135e39cc5778684dd516c11c3e` `iommu/arm-smmu-qcom: Enable threaded IRQ for Adreno SMMUv2/MMU500`，Connor Abbott，2025-05-20 | E2，已在本树 |
| GMU client 匹配 | `arm-smmu-qcom.c:38` 与 `378`，`qcom,adreno-gmu` | `afc95681c3068956fed1241a1ff1612c066c75ac` `iommu/arm-smmu-qcom: Add missing GMU entry to match table`，Rob Clark，2023-12-10 | E2，已在本树 |

drm/msm 上 `arm-smmu-qcom.c` 最近 40 条提交（最新是 2026-07-22 `d149c8b2c014`，向下覆盖到 2023-01）里，针对 SM8250 的是已经在本树的 PRR 关闭。其后的提交是 SM8450 / Glymur / sa8775p 等其他 SoC 的 MDSS 或 ACTLR，不是 `3da0000` / `15000000` 的缺失修复。没有找到另一条“只给这两颗 SM8250 SMMU”的、本树还没有的上游补丁。

### 3.4 Adreno 650 / GMU：可单独评估的小补丁

A650 本身在本树 catalog 里：`a6xx_catalog.c:983-998`，chip id `0x06050002`，固件 `a650_sqe.fw` / `a650_gmu.bin`，`.protect = &a650_protect`。`a6xx_gmu_init()` 对 `adreno_is_a650_family()` 分配 icache 并映射 `rscc`（`a6xx_gmu.c:2085-2091`、`2144-2150`）。这些不是缺失项。

#### 3.4.1 补上 A650 protect 表的 `0x1c800` 空洞

| 项 | 内容 |
|---|---|
| 标题 | `drm/msm/a6xx: Protect the 0x1c800-0x1e7ff GMU range on A620 and A650` |
| 作者 / 日期 | Ishu Brar `<patches@brar.si>`，2026-10-27。Rob Clark 提交于 2026-11-25 |
| SHA / 链接 | `48fd2742c93b5dffb3803c0ede7df81e4417f0d1`，<https://gitlab.freedesktop.org/drm/msm/-/commit/48fd2742c93b5dffb3803c0ede7df81e4417f0d1>。Message-ID `<20261027-adreno-a620-v4-5-b0095e028c76@brar.si>` |
| 是否已在 ACK 6.18.65 | 缺失。`a6xx_catalog.c:579-580` 从 `A6XX_PROTECT_NORDWR(0x1a800, 0x1fff)` 直接到 `A6XX_PROTECT_NORDWR(0x1f400, 0x0443)`。全文件 `0x1c800` 出现 0 次 |
| 依赖 | 无功能前提。`DECLARE_ADRENO_PROTECT(a650_protect, 48)` 在 `585` 行，`.count` 取 `ARRAY_SIZE`。当前表 38 项，加 1 项后是 39，`count_max` 仍是 48。`a6xx_catalog.c:1633` 有 `BUILD_BUG_ON(a650_protect.count > a650_protect.count_max)` |
| 能否干净移植 | 能。对 catalog 副本 dry-run，唯一 hunk 成功，落到 577 行，偏移 +1 行 |
| 移植风险 | 作者只在 A620（OnePlus Nord，7.3 树）上跑过 Vulkan，并写明没有测试“写入该区间会被拒绝”，也没有测共享这张表的 A621 / A623 / A702 / A704。ACK 里使用 `&a650_protect` 的条目包括 `0x06020100`（`894`）、`0x06020300`（`916`）、`0x06050002`（`998`）和 `0x07000200` / `0x07000400`（`1448`）。该区间包含 GMU 寄存器。补丁意图是禁止 CP 访问，驱动自己的 `gmu_write()` 不走 CP protect。没有本机日志证明 CP 碰过这个空洞 |
| 证据 | E2。与 `sync_state` 警告无关，也没有被写成锁死修复 |

#### 3.4.2 GMU shutdown 改查 `CXGXCPUBUSYIGNAHB`

| 项 | 内容 |
|---|---|
| 标题 | `drm/msm/a6xx: Fix GMU shutdown idle check` |
| 作者 / 日期 | Jie Zhang，邮件 2026-10-24；Rob Clark 提交 2026-11-05 |
| SHA / 链接 | `575c09d24b6b3759c4a15e6130788ac3dd7ca509`，<https://gitlab.freedesktop.org/drm/msm/-/commit/575c09d24b6b3759c4a15e6130788ac3dd7ca509>。Message-ID `<20261024-assorted-fixes-oct-v1-2-2977f974ddb7@oss.qualcomm.com>` |
| 适用版本 | `Fixes: 4b565ca5a2cb ("drm/msm: Add A6XX device support")`，`Cc: stable` |
| 是否已在 ACK 6.18.65 | 缺失。`a6xx_gmu.c:1238-1241` 仍等待 `GPUBUSYIGNAHB` 清除，时限 `100, 10000`（微秒）。`registers/adreno/a6xx_gmu.xml:198-199` 只有 pos 23 的 `GPUBUSYIGNAHB`，没有 pos 30 的 `CXGXCPUBUSYIGNAHB` |
| 能否干净移植 | c 与 xml 两处 hunk 都能套上。c hunk dry-run 落到 1237 行（偏移 -224）。xml hunk dry-run 落到 197 行（偏移 -27）。头文件 `generated/a6xx_gmu.xml.h` 由 `drivers/gpu/drm/msm/Makefile:173-184` 的 `gen_header.py` 从 xml 生成，移植时要让这步重跑，否则新宏不存在 |
| 移植风险 | 同一补丁把轮询上限从 `10000` 改成 `100000` 微秒。`ACK-KNOWLEDGE.md` 第 6 节的项目红线禁止用延长超时当修复。位选择和超时加长是同一个上游提交里的两处改动，不能把整份提交说成已经适合直接采纳。没有本机日志把 GMU slumber 失败指到这一位 |
| 证据 | E2 |

#### 3.4.3 已在本树、不要再移植

| 标题 | SHA | 本树证据 |
|---|---|---|
| `drm/msm/a6xx: Fix stale rpmh votes after suspend` | `d9108bfdb746edacdb05bd27959a4ae63c6c7f3f` | `a6xx_gmu.c:579` 已是 `if (!test_and_clear_bit(GMU_STATUS_FW_START, ...)) return;`。`1262-1266` 已在 `a6xx_rpmh_stop()` 之前写 `REG_A6XX_GMU_CM3_SYSRESET`。对该 diff 做 dry-run 得到 “Reversed (or previously applied) patch detected” |

## 4. 核对过、不列入移植候选

| 标题 | SHA | 原因 |
|---|---|---|
| `drm/msm/a6xx+: Increase GMU FW init timeout` | `ba970587a0e1203b6a0934b5b9174886b4c4d24c` | 只把 `a6xx_gmu_start()` 里 FW init 轮询从 `100, 10000` 改成 `100, 100000`。ACK `a6xx_gmu.c:281` 仍是 `10000`，dry-run 能落到 278 行。这是延长超时，与项目红线冲突，也不是 `sync_state` 修复 |
| `drm/msm/a6xx: Fix stale boot up BW vote` | `0989920b0904cc27ee79dbcdc384aef49298bde3` | 只在 `info->bcms && gmu->nr_gpu_bws > 1` 时清掉启动带宽投票。A650 条目 `a6xx_catalog.c:996-1001` 没有 `.bcms`。对 TB371FC 的 A650 是空操作。`.bcms` 出现在同表的 A623（`919`）以及 A7xx 条目上 |
