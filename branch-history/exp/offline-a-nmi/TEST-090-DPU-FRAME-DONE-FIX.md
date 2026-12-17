# test-090 · DPU frame-done 超时的实质修复

时间：2026-12-01。设备未接触（仍在 fastboot）。源码树：`/var/tmp/tb371fc-overnight-20261128/full/source`。
基线：`dpu_encoder.c` sha256 `0d23b41d…`（与任务给出的一致），`dpu_crtc.c` 与 ACK 6.18.65 **逐字节一致**。

---

## 0. 结论

**根因候选（有代码级依据）：frame-done 看门狗"先 kickoff、后武装"的时序竞争。**

video mode 下"帧完成"由 **vblank（INTF VSYNC）周期中断**投递；`dpu_crtc_commit_kickoff()` 在 `dpu_encoder_kickoff()`（触发 CTL flush）**之后**才 `dpu_encoder_start_frame_done_timer()`。commit 线程在这两步之间一旦被抢占（开机动画 + 8 核满载时很容易），就会发生"帧已完成 → 回调把标志清零并 `timer_delete` → 线程返回后又把标志置 1 并 `mod_timer`"，留下一个**没有任何在途帧的定时器**。41.7 ms 后（5 帧 @120 Hz）它在一个**新帧在途**时触发，打印 `frame done timeout` 并投递 `DPU_ENCODER_FRAME_EVENT_ERROR`。

**修复**：把武装移到 kickoff 之前（2 处）。不改超时值、不屏蔽日志、不降级图形组件。

---

## 1. 定性：帧完成为什么会"没到"

逐项核对（全部给代码行号）：

| 检查项 | 事实 | 结论 |
| --- | --- | --- |
| 帧完成事件从哪来 | `dpu_encoder_phys_vid.c:363-364`：`dpu_encoder_phys_vid_vblank_irq()` 里调用 `dpu_encoder_frame_done_callback(..., DPU_ENCODER_FRAME_EVENT_DONE)` | video mode 的"帧完成"**就是每个 vblank**，不是一次性事件 |
| vblank IRQ 何时使能 | `dpu_encoder_phys_vid_irq_enable()` → `control_vblank_irq(true)`（按 `vblank_refcount`） | 编码器 enable 后常开 |
| 谁清 `frame_busy_mask` | `dpu_encoder.c:1581-1592`：匹配 `phys_encs[i] == ready_phys` 清位；`frame_busy_mask[0]==0` 时才 `atomic_set(timeout,0)` + `timer_delete` | 只有"全部物理编码器空闲"才清 |
| 谁武装定时器 | `dpu_encoder.c:2127-2137`：`timeout_ms = 5*1000/vrefresh`；`mod_timer` | 120 Hz → **41.7 ms**；60 Hz → 83 ms |
| 在哪调用 | `dpu_crtc.c:1073-1076`（常规路径）、`:1021-1022`（clone 路径），**均在 kickoff 之后** | 竞争窗口 = commit 线程被抢占的时长 |
| 置位在哪 | `dpu_encoder.c:~1800` 的 `dpu_encoder_kickoff()` 内（持 `enc_spinlock`），且 `split_role != SLAVE` 才置位 | 置位与 flush 同临界区 |
| 超时回调 | `dpu_encoder.c:2705-2732`：`!frame_busy_mask[0]` 或 `atomic_xchg` 为 0 时静默返回；否则 `DPU_ERROR_ENC_RATELIMITED("frame done timeout")` + 首次 `msm_disp_snapshot_state` | 现场那条 `:2726` 正是这个分支 |
| ERROR 的后果 | `dpu_crtc.c:653-690`：ERROR 与 DONE 同样对待 → `complete_all(&frame_done_comp)` + `dpu_core_perf_crtc_release_bw()` | **提前**标记帧完成、**提前**释放带宽 |
| 是不是 IRQ/掩码坏了 | 若 INTF VSYNC 未使能或未注册，会**每次** commit 都超时（连续刷屏）；现场是单次 | 指向"一次性错位"，不是"永久断链" |
| cmd mode 对照 | 本机 panel DT compatible 是 `qcom,mdss_dsi_panel_spinel_tianma_nt36532_dsc_3k_video` | 纯 video mode，**不存在 TE 依赖**；cmd mode 的 TE 缺失签名不同（走 CTL_START/done） |
| 时钟/电源 | 超时前后没有 DSI/MDP/CTL 掉电或 underrun 记录 | 无证据支持"时钟/电源导致丢完成" |

**为什么这能解释"只有一条 timeout"**：竞争触发一次就留下一个错位定时器；触发后 `frame_done_timeout_ms` 被 `atomic_xchg` 清零，除非再次发生同样的抢占，否则不会连续报。第一次触发还会 `msm_disp_snapshot_state()`（现场那次 dump 也吻合）。

---

## 2. 与 ACK 6.18.65 / 6.12.96 的对照

| 文件 | vs ACK 6.18.65 (`/var/tmp/tb371fc-ack17-lts-c22205f/source-clean`) | 说明 |
| --- | --- | --- |
| `dpu_encoder.c` | **12 行差异**（仅 `atomic_disable` 改成遍历 `phys_encs[]` 并加 `int i`） | 与 frame-done 逻辑无关 |
| `dpu_crtc.c` | **0 行差异** | 这个时序是 ACK 原样，**不是本地引入** → 修复应做成上游可接受的改动 |
| `dpu_encoder_phys_vid.c` | 6 行差异：DSC 宽度 `DIV_ROUND_UP(...)` 被改成截断除法 | 与超时无关，但**单独立项核对**（可能造成 1 像素宽度偏差） |
| ACK 6.12.96 (`/var/tmp/tb371fc-ack16-6.12.96`) | 目录布局不同（`drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c` 不存在该路径） | 本轮未做 6.12 对照，缺这一份 |

**没有找到"上游已修复"的差异可移植**：ACK 6.18.65 与本地在这段逻辑上完全一致，说明这个竞争在当前 LTS 里仍然存在。因此修复是**新写的、针对该竞争的**，而不是 cherry-pick。

---

## 3. 补丁

见 `patches/test-090-dpu-frame-done-arm-before-kickoff.patch`（2 处，`drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c`）：

```diff
@@ dpu_crtc_kickoff_clone_mode()
-	dpu_encoder_kickoff(wb_encoder);
-	dpu_encoder_kickoff(rt_encoder);
-
-	/* Don't start frame done timers until the kickoffs have finished */
+	/* 先武装：帧完成可能就在 CTL 启动后立刻发生 */
 	dpu_encoder_start_frame_done_timer(wb_encoder);
 	dpu_encoder_start_frame_done_timer(rt_encoder);
+
+	dpu_encoder_kickoff(wb_encoder);
+	dpu_encoder_kickoff(rt_encoder);

@@ dpu_crtc_commit_kickoff()
 		drm_for_each_encoder_mask(...) {
-			dpu_encoder_kickoff(encoder);
+			/* arm first: see dpu_crtc_kickoff_clone_mode() */
 			dpu_encoder_start_frame_done_timer(encoder);
+			dpu_encoder_kickoff(encoder);
 		}
```

**为什么这能修**：
- 完成回调清的是 `frame_done_timeout_ms` + 定时器；只要"期望在途帧"的标志**先于任何可能的完成**置位，完成回调就一定能把它清掉，不会再出现"先清后置"。
- 真正缺帧时（INTF VSYNC 没来）仍然会在 5 帧后报 `frame done timeout` —— **判据强度不变**，不是延长超时、不是屏蔽日志。
- 若在武装与 kickoff 之间帧就完成了，回调清标志并 `timer_delete`，随后 `kickoff` 正常触发；定时器若已 `mod_timer`，其回调会走 `!atomic_xchg` 的静默分支，不产生误报。

**保留的既有观测点**（不需要新增、也不会刷屏）：`trace_dpu_enc_frame_done_cb`、`trace_dpu_enc_frame_done_cb_not_busy`、`trace_dpu_enc_frame_done_timeout`（`dpu_trace.h:411-424` 等）。

---

## 4. 编译

**构建树更正（重要）**：任务给出的 `full/source` 虽然 `dpu_encoder.c` 哈希吻合，但它的 `full/out/.config` **不含 DRM_MSM**（0 个 DPU 目标文件），不是图形内核的配置。用镜像哈希反查确认：081 用的 Image（`33d8e027…`）就是 `kernel-memfd-ashmem-r1/out/arch/arm64/boot/Image`。因此补丁打在 **`kernel-memfd-ashmem-r1/source`**，在该树的副本 out 目录里构建；`full/source` 已还原，未被留下改动。

| 项 | 值 |
| --- | --- |
| 源码 | `kernel-memfd-ashmem-r1/source/drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c`（补丁前 sha256 `a4223295…`） |
| 独立 out 目录 | `/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out-090`（从 081 的 `out` 复制，保证增量可比） |
| 基线 Image（081，对照） | 48,101,384 B，`33d8e027534187117990263e02d8c390c6f5895549ebdb0abe6b0a1985a983c5` |
| **test-090 Image** | **48,101,384 B**，**`4cd21935a6c8385b0cb8d9f95a8c41917f752ed6e2c1d7934cac31acb9d9c780`** |
| 内核版本串 | `6.18.64-tb371fc-android16-firststage` |
| 构建命令 | `make -C <source> O=<out-090> -j4 Image`（`ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''`，`KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC'`） |
| 构建返回 | rc=0，`dpu_crtc.o` 与 `Image` 均在 09:21 重新生成 |

同批模块（同一 out、同一次 `-j4`）：

| 模块 | sha256 |
| --- | --- |
| `drivers/mmc/host/sdhci-msm.ko` | `ad7ff8c8d50f0e16e7d2f8abcb3d9af721bba216c7a1b14379301529f3794e2c` |
| `drivers/video/backlight/tb371fc-ktz8866.ko` | `790964f02a406767b7eb9ca1b73bbd060003cab04f9c660529423206af5bd2eb` |
| `drivers/gpu/drm/panel/panel-novatek-nt36523.ko` | `f59be75711a4dc44cdc35fecbcf364b39b966a2a0948120b763695b194facdac` |

**注意**：这三个模块的源码没有改动、内核 release 串也未变（vermagic 相同），所以它们与 081 的模块功能等价；重编只是保证"同批"。

---

## 5. recovery 候选

**084 合并（W38 返工）**：087 的 init 与 084 的 init 只差三处——084 是 `bDeviceClass 0xef` + `bDeviceProtocol 0x01`（复合设备），087 降回 `0x02` 并多了 083 的 120 s `TB371FC_HANDOFF_HOLD` 延时。090 以 087 为基线，改回 `0xef`、补回 `bDeviceProtocol 0x01`、删掉 120 s 延时；合并后的 `init` 为 14,817 B，sha256 `7136498290017016279be049b6241d2ec2e8d1a6a94016bea768b33df54f6a3c`，**与 084 的 init 逐字节相同**。

**基线更正（返工）**：初版误用 081 R2 的 payload（image-list 是旧 vendor 3c51c02d…，且缺 084/085 的运行时修复，Stage-1 会以 SD identity samples did not match vendor 拒绝）。现改用 local-test-087-sd-audit-off 的 payload（image-list = 卡上 ea088ba9…，含 083/084/085），并把 audit=0 从第二级 cmdline 去掉；087 的 initramfs 不含任何动画开关（grep 命中 0），所以恢复动画 = 不设禁用标志。其余（initramfs/board.dtb/vendor/TF 载荷）一律不动，只替换 Image。

```sh
# 1) payload 只换内核
cp -a /var/tmp/tb371fc-los23-local-20261128/local-test-081-autoconfig-r2/payload \
      /var/tmp/tb371fc-los23-local-20261128/local-test-090-dpu-fix/payload
cp out-090/arch/arm64/boot/Image  .../local-test-090-dpu-fix/payload/Image
(cd payload && sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)

# 2) 用现成封装脚本（与 081 相同的参数）
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
bash work/TB371FC-continue/scripts/build-tb371fc-r108-recovery-load-check.sh --source-handoff \
  --reboot-helper /var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/tb371fc-reboot \
  /var/tmp/tb371fc-overnight-20261128/r108-v37/out/arch/arm64/boot/Image \
  /var/tmp/tb371fc-overnight-20261128/recovery-backup.img \
  /var/tmp/tb371fc-overnight-20261128/probe-base/s1/bin/busybox \
  /var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio \
  /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg \
  /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot \
  <payload-dir> <output.img>
```

| 项 | 值 |
| --- | --- |
| 回退镜像（封装输入） | `/var/tmp/tb371fc-overnight-20261128/recovery-backup.img`，sha256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`（与文档记录的原厂 TWRP 备份一致） |
| **recovery 候选** | **80,601,088 B**，sha256 **`90b3866c161c4958a4e17b789e71e541b71e5647be9536ae249f1cde2536e7b9`** |
| WSL 路径 | `/var/tmp/tb371fc-los23-local-20261128/local-test-090-dpu-fix3/tb371fc-android16-firststage.img` |
| Windows 路径 | `outputs/tb371fc-linux618-android16/local-test-090-dpu-fix3/tb371fc-android16-firststage.img` |
| 封装自检 | 脚本回读并比对 `Image / board.dtb / initramfs.cpio.gz / cmdline` 全部 OK；header version 2，kernel_size 37,445,648，ramdisk 28,987,228 |

**启动条件核对**（090 要求）：
- **8 核**：第二级 cmdline 里**没有** `maxcpus=1`（`maxcpus=1` 只加在 Stage-1 R108 的 cmdline，未改动）→ 8 核保持。
- **开机动画**：081 的 initramfs 里没有任何 `bootanim`/`animation` 设置，动画未被禁用 → 保持正常。
- **USB 复合接口（084）与两项 DAC 权限修复（085）**：都在 payload/initramfs 里，未改动。
- 未引入单核、`audit=0`、`time_daemon`、`min-a`。

**卡上一致性**：本次**没有改** transport / vendor / data / system，payload 的 `image-list`、`sd-samples` 与 081 完全相同（未重新生成）。⚠ 但 081 的 `image-list` 记录 vendor sha 为 `3c51c02d…`，而任务描述里写的是 `ea088ba9…`——两者不一致，**上机前请确认卡上 vendor 的实际哈希**；本次候选不依赖该值（未改 vendor）。

---

## 6. 上机后要观察的 4 个判据

1. **不再出现 `dpu_encoder_frame_done_timeout`**：`dmesg | grep -c 'frame done timeout'` 在整段开机动画期间应为 0；若仍出现，见 §7-1。
2. **帧完成路径健康**：`/sys/kernel/tracing/events/dpu/` 里 `dpu_enc_frame_done_cb` 计数随时间增长，且 `..._not_busy` 不占多数（后者大量出现=完成先于武装的另一面）。
3. **带宽/提交不再提前完成**：`dpu_crtc_frame_event_done` 与 `dpu_core_perf_crtc_release_bw` 的 trace 只在真正完成后出现；SurfaceFlinger 侧不再出现连续的 commit 超时。
4. **8 核 + 开机动画下能进桌面**：`sys.boot_completed=1`、`init.svc.surfaceflinger=running`、`dumpsys SurfaceFlinger --latency` 有持续新帧；同时 `/sys/class/watchdog/watchdog0/state`、`/proc/interrupts` 的 `wdt_bark` 无异常增长。

---

## 7. 未解决与风险

1. **若补丁后仍超时**：说明该 phys enc 的 vblank IRQ 真的没来。下一步查 `phys_enc->irq[INTR_IDX_VSYNC]` 的注册与 `dpu_core_irq` 掩码、以及 INTF 绑定（`dpu_encoder_phys_vid_irq_enable` 的返回值被 `WARN_ON` 吞掉，可临时加一条一次性错误日志定位）。
2. **多物理编码器（split/dual-DSI）下仍有 `set_bit`/`clear_bit` 无锁竞争**：本次**没有**扩大改动去加锁（保持最小 diff）。当前设备是单 DSI，不触发该路径；若将来启用双 DSI，需要把 `frame_busy_mask` 的置位/清除放到同一把 `enc_spinlock` 下。
3. **`dpu_encoder_phys_vid.c` 的 DSC 宽度取整改动**（DIV_ROUND_UP → 截断）尚未核对来源与影响，单独立项。
4. 本次修复**没有**在真机验证；上面 4 条判据必须在 090 上机后确认，不能把编译通过当成修好。
