# 移植说明

本文只说明如果以后要把 [PATCH-LIST.md](PATCH-LIST.md) 里的条目送进 ACK 6.18.65 工作树，冲突和顺序是什么。本分支没有打这些补丁。

ACK 工作树不在 Evolution 仓库里。下面的“本树”都指 `android.googlesource.com/kernel/common` 的 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`。

## 与本树的差异

Burch v2 的 `base-commit` 是 Linux 7.3-rc7（`24a19b953e2a3d0ea5a8c4951a0ab8f32720c907`）。对该文件的 dry-run 四段 hunk 偏移都是 -52 行，邮件行号 1037 / 1119 一带在本树落到 985 / 1070 一带。7.3-rc7 的 `dpu_crtc.c` 共 1941 行，6.18.65 共 1856 行。kickoff 两个函数单独抽出后逐行相同，所以这段冲突是行号偏移。补丁最后一段之后的文件尾部没有逐行比对。

Jun Nie 的补丁没有写 `base-commit`。它的上下文是 `dpu_encoder_frame_done_callback()` 里 `if (!dpu_enc->frame_busy_mask[0])` 之后、autorefresh 注释之前。本树这段在 `1566-1570`，比邮件行号 1573 早 9 行，上下文一致。

GMU driver 系列写在 2026-11 的 `msm-next` 上。6.18.65 的差异是结构性的：

- GMU 仍由 GPU 驱动用 `of_find_device_by_node()` 找到（`a6xx_gmu.c:1942`、`2028`），设备的 `driver` 保持空。
- `msm_drv.c:57-66` 仍用模块参数 `separate_gpu_kms` 决定要不要 component。
- `a6xx_gmu_init()` 在 GPU init 路径里自己 `pm_runtime_enable(gmu->dev)`（`2050`）。上游 v2-6 把这段挪进 GMU driver 的 bind。两边同时留下，会重复 enable。

## 建议顺序

只考虑“补丁文本能干净套上、并且改动面限于显示帧完成窗口”的两项。顺序按行为依赖，不按文件冲突。两个补丁改不同文件，文本上谁先谁后都能套。

1. 先 Burch，后 Jun Nie。
   Burch 修的是 `frame_pending` 在 kickoff 返回之前仍为 0，frame-done 被 `dpu_crtc.c:671` 丢掉。Jun Nie 修的是 busy bit 已清、定时器却在其后才被 `mod_timer()` 武装。Burch 不移动 `dpu_encoder_start_frame_done_timer()`，所以 Jun Nie 的窗口在 Burch 落地后还在。反过来先做 Jun Nie 也可以编译，但 Burch 的邮件已经点名 Jun Nie 打的是同一时间窗的另一半，先改计数再补定时器取消，读代码时更容易对上。
2. 不要把这两项和 test-119 的 `clk_dev_has_clk_sync_state()` 混成一组。test-119 修的是 `dispcc` 的 genpd `sync_state` 被 `drivers/clk/clk.c` 误当成 clk sync_state，导致 DSI PLL 不启振。那是项目本地补丁，不在 ACK `c22205f6` 基线里，也不是 `3d6a000.gmu` 这条 devlink。
3. A650 protect 单行、GMU idle 位、GMU driver 系列与上面两项没有编译依赖，不要插进同一次显示补丁。它们分别有自己的门槛，见下节。

## 各条目的前提和冲突

### Burch

前提：本树已经是 `ad06972d5365` 之后的 kickoff 顺序。6.18.65 满足。

套用时保留邮件里的两点：

- 计数函数放在 encoder 查找成功之后。clone mode 在 `1003-1006` 返回 `-EINVAL` 时不要先加计数。
- 删除 `1077-1081` 的事后递增，避免加两次。

不要顺手把 `1085` 的 `reinit_completion()` 移到 kickoff 之前。邮件没有这么做。若要改这一点，那是新的本地补丁，需要单独说明。

`patch --dry-run` 在 6.18.65 的 `dpu_crtc.c` 副本上四段都成功。正式移植时用同一份 v2 mbox，并复查生成的函数里每条 kickoff 路径恰好调用一次 `dpu_crtc_count_pending_frame()`。

### Jun Nie

前提：`dpu_encoder_start_frame_done_timer()` 存在，并且 `frame_done_timeout_ms`、`frame_done_timer`、`timer_delete()` 都在。6.18.65 满足。`8fa7292fee5c`（2025-04-05，`timer_delete` 改名）已经进了这棵树，所以邮件里的 `timer_delete()` 不用改回 `del_timer()`。

插入点只有 `1566` 的早退分支。不要改 `1587-1589` 的原有删除，那边已经会在 busy mask 从非 0 变成 0 时删定时器。

dry-run 成功。套上之后早退分支在 `trace_dpu_enc_frame_done_cb_not_busy()` 之前取消仍 pending 的定时器。

### A650 protect 空洞

前提：无。表在 `a6xx_catalog.c`，`DECLARE_ADRENO_PROTECT` 用 `ARRAY_SIZE` 计算 `count`。

冲突：无。加一行 `A6XX_PROTECT_NORDWR(0x1c800, 0x1fff)` 后 `count` 从 38 变为 39，`count_max` 保持 48，`BUILD_BUG_ON` 仍可通过。

门槛：这张表同时给 A620、A623、A650、A702 用。作者只在 A620 上测过。TB371FC 是 `qcom,adreno-650.2`，对应 catalog `0x06050002`。没有日志证明 CP 访问过 `0x1c800-0x1e7ff`。它不消除 `sync_state() pending due to 3d6a000.gmu`。

### GMU shutdown idle 位

前提：同时改 `a6xx_gmu.c` 和 `registers/adreno/a6xx_gmu.xml`，然后让 `gen_header.py` 重出 `generated/a6xx_gmu.xml.h`。只改 c 文件会缺 `A6XX_GPU_GMU_AO_GPU_CX_BUSY_STATUS_CXGXCPUBUSYIGNAHB`。

冲突：两处 hunk 在 6.18.65 副本上都能对上。

门槛：上游提交把时限从 10 ms 改成 100 ms。项目红线禁止用延长超时当修复。若以后只采纳位选择、保留 `100, 10000`，那已经不是 `575c09d24b6b` 的原提交，需要另写说明。本轮不建议把它放进移植队列。

### GMU `sync_state` 八连补丁

前提不是“把 v2-6 cherry-pick 到 6.18.65”。父链 v2-1 到 v2-5 改的是 remove 路径、device link 标志、DRM priv 存放、`adreno_probe()` 和 standalone GPU 的 component 模型。6.18.65 没有这些中间状态。

若以后真要做，顺序只能是上游父链的顺序：v2-1、v2-2、v2-3、v2-4、v2-5、v2-6，然后才是清理用的 v2-7、v2-8。v2-2 必须在 GMU 真正 probe 之前，否则 `device_links_driver_bound()` 会对没有 driver 的 cxpd 虚拟设备告警。v2-6 还必须把 devfreq 注册挪到 GPU 与 GMU 都 bind 之后，提交说明写了这一点。

不建议用一个只调用 `platform_driver_register()` 的空 driver 代替这组补丁。`a6xx_gmu_init()` 已经对同一个 device 做了 `pm_runtime_enable()`、时钟和 power-domain attach。再挂一个空的 probe 会和这条路径抢绑定，而 `sync_state` 要结束，consumer link 需要进入 `DL_STATE_ACTIVE`（`core.c:1848`）。空 driver 是否满足这一点取决于它有没有完整 probe，这已经是另一份未审查的本地补丁。

这组补丁即使完整移植，对得上的也只是开机约 12 秒处的两行 `sync_state() pending`。test-125 在 GMU 仍然 unbound 的内核上长时间刷新没有锁死；test-145 在不启动 zygote、只做 tmpfs 物理页清扫时复现了锁死。因此这组补丁留在并行清单里，不进入硬锁死修复序列。

## 明确不要移植的项

- `d9108bfdb746`：6.18.65 已经包含反向条件的 `a6xx_rpmh_stop()` 和 shutdown 里的 CM3 reset。再套会反向应用。
- `ba970587a0e1`：只加长 GMU 固件 init 超时。
- `0989920b0904`：A650 catalog 没有 `.bcms`，清启动带宽投票的分支进不去。
- 任何把上述补丁描述成 test-145 根因修复的后续改写。

## 移植时的核对清单

正式打进 ACK 工作树时，逐项保留这些检查。本轮没有执行编译。

1. `dpu_crtc_commit_kickoff()` 的普通路径和 clone 路径各增加一次计数，函数末尾不再有 `atomic_inc_return(&frame_pending)`。
2. `dpu_encoder_frame_done_callback()` 的早退分支在 trace 之前删除定时器；`1587` 一带的原删除还在。
3. 若做了 protect 表，`a650_protect.count` 仍小于等于 48，并且 A620 / A623 / A702 的条目被明确接受为连带变化。
4. 若做了 idle 位，生成的头文件里出现 `CXGXCPUBUSYIGNAHB`，并且超时改动被单独决定。
5. GMU driver 系列在 v2-6 之前，`a6xx_gmu_init()` 不再对未绑定设备做一套与新 probe 重复的 runtime PM。
