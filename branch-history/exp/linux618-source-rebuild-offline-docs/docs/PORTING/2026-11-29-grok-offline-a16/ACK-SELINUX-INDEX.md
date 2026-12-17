> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# ACK 差异索引与 SELinux（复核）

文档 34 的官方快照（2026-11-29）仍是对照锚点：`android17-6.18@531718cea1e32dd7cc6c91731f0f6a07c8aae153`、`android17-6.18-lts@c22205f6c5bc5c483d45ffd8d39340a505976a2a`。本轮仍不做整树试合或内核切换，但对 `patches/` 里的板级补丁做了逐项对照，并用公开的 `kernel/common` / Linux 6.18 源码核对两处最可能重合的功能。

## 板级补丁 ↔ ACK / 上游是否已有原生实现

| 本仓库补丁 | 主题 | 与 ACK android17-6.18 / 上游 6.18 的关系 |
| --- | --- | --- |
| （073 `config.diff`，非 patches 文件） | `DMABUF_HEAPS` + `DMABUF_HEAPS_SYSTEM` | **ACK 已有原生实现，不必再作为「独有板级补丁」往 ACK 上搬。** 公开树：[`drivers/dma-buf/heaps/`](https://android.googlesource.com/kernel/common/+/refs/heads/android17-6.18/drivers/dma-buf/heaps/)，Kconfig 含 `DMABUF_HEAPS_SYSTEM`。相关历史提交 [4f27a6bc48bc](https://android.googlesource.com/kernel/common/+/4f27a6bc48bc967d64cb1b3ac2bdeeff0c45e95b)（`ANDROID: dma-buf: heaps: Allow the DMA-BUF system heap to be a module`）。073 是在 stable 6.18.64 上打开已有选项。 |
| 文档 34 记录的 063 回移；[`configfs.c` on android17-6.18](https://android.googlesource.com/kernel/common/+/refs/heads/android17-6.18/drivers/usb/gadget/configfs.c) | USB gadget `UDC` 写入 `none` 解绑 | **ACK 已有原生实现。** 提交 [957b40b3b769](https://android.googlesource.com/kernel/common/+/957b40b3b769bc23db3d6491db267e3166f91316)（`ANDROID: usb: gadget: configfs: Add Uevent to notify userspace`）把 `UDC_store` 改成 `!strlen(name) \|\| strcmp(name, "none") == 0` 时 `unregister_gadget()`。这正是文档 34 / 063 要回移的行为。切到 ACK 后应直接用该实现，而不是长期维护一份分叉。 |
| `patches/diagnostic/r108/0001-firmware-disable-sysfs-fallback-by-default.patch` | 关闭 firmware sysfs fallback | Android/GKI 通常也不走用户态 sysfs helper。具体提交需在正式 ACK worktree 里对补丁做 `git log` / `git blame`，本轮未把该小补丁逐行对到单一 Change-Id。 |
| `patches/platform/0003` UFS 拓扑、`0003` diagnostic UFS reset deassert | UFS | 通用 `ufs-qcom` 在 ACK/上游存在；**TB371FC 复位/拓扑是板级补丁**，不能当成 ACK 已覆盖。 |
| `patches/platform/0004`–`0006`、SD redriver | SDCC2 | 绑定与 `sdhci-msm` 时序是板级改动，ACK 无 TB371FC 等价 DT。 |
| `patches/display/0001`–`0007`、`patches/touch/0001` | 天马 NT36523、KTZ8866、Novatek SPI | **板级独有**，ACK 没有这些产品补丁。 |
| `patches/prototype/0003`、`diagnostic/0007`、`peripherals/0002` | QCA6390 PMU / PCIe / BT UART | 通用驱动（`ath11k_pci`、`qcom,qca6390-pmu`、`qcom,qca6390-bt`、`BT_HCIUART_QCA`）在 6.18/ACK 中存在；**GPIO、电源和使能脚是板级 DT**，ACK 不会自带 TB371FC 节点。 |
| `patches/peripherals/0001` HID wake GPIO、`0003`–`0004` MM8013、`0005` PS5169 | 外设 | 板级或 staged 驱动，不应假定 ACK 已有相同行为。 |
| `patches/diagnostic/0002`、`recovery/0001`、kexec 系列 | 诊断用 kexec | 不是产品 ACK 基线的一部分。 |
| Venus（无板级补丁） | `qcom,sm8250-venus` | 上游/ACK 的 `sm8250.dtsi` 已有节点但 `status = "disabled"`，默认固件 `qcom/vpu-1.0/venus.mbn`。启用与固件布局仍要板级完成，见 `VENUS-HANDOFF.md`。 |

文档 34 点名的 Redwood SMMU / `IOMMU_IO_PGTABLE_FAST` / UFS DMA 经验仍然只是 SM7325 参考，不能原样搬到 SM8250。当前 system/vendor/data 走 RAM loop、UFS 只读，这条仍不是 072/073 启动阻塞的解释。

## SELinux：扩大检索后仍看到的拒绝

072/073 指定日志（`graphics-targeted.txt`、`crash.txt`、`graphics-logcat.txt`、`device-nodes.txt`、`final-state-before-return.txt`）以及 072 `getprop.txt`：**没有 `avc:`**。两轮均为 Permissive。zygote 写 `/sys/power/wake_lock` 失败（`graphics-targeted.txt` 第 152 行起）不是 avc。

第二轮在允许范围内扩大检索（`evidence/**/*.md|*.txt`、`docs/PORTING/*.md`、072/073 指定 txt）后，`avc:` 只出现在更早的 LOS23 诊断摘录里，且全部 `permissive=1`：

| 条件 | 证据 | 拒绝 |
| --- | --- | --- |
| test-025 IPI/passive 诊断，约 344 s | `evidence/los23/local-test-025-ipi-trace/passive-stage2-excerpts.txt` 第 34–35 行 | `hal_bootctl_default` 对已删除的 `/dev/ttyGS0`（CDC gadget 控制台）`use` / `write` |
| test-032 NCM detach，约 345 s | `evidence/los23/local-test-032-ncm-detach/stage2-excerpts.txt` 第 132、144 行 | `tombstoned` 写同一 `ttyGS0`；`keystore2` binder `call` 到 `hal_gatekeeper_default` |
| test-045 / 049 看门狗追踪，约 366–371 s | 上述两个 `stage2-excerpts.txt` 第 214 / 218 行 | `init`（`scontext=kernel`）读诊断用 `tracefs` 路径 `/instances/tb371fc-watchdog/trace_pipe` |

这些发生在 CDC/NCM/看门狗诊断路径上，不是 072/073 图形链的新阻塞。`evidence/android/2026-11-20-init-vintf-selinux.md` 只比较了归档镜像的 vendor CIL 文件差异，没有运行时 avc。enforcing 验收仍要等图形栈稳住后再抓完整 `avc:`。

**本报告结论：若稍后对照 ACK，优先直接使用 ACK 已有的 USB `UDC=none` 解绑和 DMA-BUF system heap，不要把 063/073 的同类改动再打成重复补丁。显示、触控、QCA6390 板级 DT、SD redriver、UFS 复位仍是本板补丁，切分支时必须单独带上。072/073 仍然没有 avc 清单。**
