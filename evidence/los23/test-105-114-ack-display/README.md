# test-105 … test-114 — ACK display bring-up continues: SMMU takeover, GPU firmware, DSI command stall

Continues `test-097-104-display-bisect`. The two blockers from that round are now
both understood; a third one (DSI command completion) is isolated.

## Round-by-round

| round | change | result |
|---|---|---|
| 105 | `dsi_get_config()` now checks `pm_runtime_get_sync()`; DSI probe delayed by `tb371fc_dsi_delay_ms=180000` | **8.6 s reset gone.** DSI released at 185 s, DRM `card0`/`renderD128` registered, SurfaceFlinger + allocator + composer3 + bootanim all up at once; survived 227 s+ |
| 106 | A650 firmware embedded via `CONFIG_EXTRA_FIRMWARE` | `failed to load a650_sqe.fw` gone; GPU/GMU initialise |
| 108 | instrumentation: `TB371FC_KMSVM/FB/DSITX/SSPP/SMMU` | **SMMU fault at 185.336**: IOVA `0x9c057100…0x9c2xxxxx` (inside the bootloader `framebuffer@9c000000` window), `iommu_iova_to_phys` = `0`, 0.8 ms after the KMS VM was created and *before* any kernel framebuffer pin |
| 109 | `dpu_kms_halt_legacy_scanout()` in `dpu_kms_hw_init()` before `_dpu_kms_mmu_init()`: stop INTF timing, bounded wait on CTL pending flush, CTL reset, then allow the context switch (fail with `-EBUSY` if not quiesced) | **SMMU translation faults: 20+ → 0** (`TAKEOVER legacy scanout halted intf=4 ctl=6 stuck=0`) |
| 110 | `msm_dsi_host_xfer_prepare()`: propagate `pm_runtime_get_sync` / `link_clk_set_rate` / `link_clk_enable`, rollback via `err_pm_put` | none of the three failure paths fire → the DSI `-110` is **not** a clock/power failure |
| 111/112 | drop `ftrace_dump_on_oops`; add `TB371FC_IRQIN` (ISR before clearing) and `TB371FC_DMATX pre/post` | captured the full Oops call trace and the DSI register snapshots |
| 113 | **fix**: the 109 helper released `dpu_hw_intf_init()`/`dpu_hw_ctl_init()` objects with plain `kfree()`, but they allocate with `drmm_kzalloc()`. Now `drmm_kfree(dev, …)` (+ `IS_ERR_OR_NULL`, + `<drm/drm_managed.h>`) | **Oops eliminated**; `dpu_rm_init` completes; baseline re-validated |
| 114 | temporary clear of `DSI_TRIG_CTRL.BLOCK_DMA_WITHIN_FRAME` during command transfers, restored on every path | **hypothesis disproved** — reverted in 115 |

## Root cause: bootloader scanout vs display SMMU

The display hardware was still fetching from the bootloader's framebuffer
physical address when the kernel installed its own page tables. The fault IOVAs
sit exactly in `framebuffer@9c000000` (0x9c000000–0x9c78c000), `iova_to_phys`
returns 0, and the first fault lands 0.8 ms after the KMS VM is created, before
any kernel framebuffer is pinned. Stopping the legacy DMA first removes every
fault.

## Root cause: the intermittent Oops

```
drmm_kmalloc+0x44  ←  dpu_hw_ctl_init+0x38  ←  dpu_rm_init+0x2e4  ←  dpu_kms_hw_init
```

`fault address 0x101`, `Workqueue: deferred_probe_work_func`. The 109 helper freed
`drmm_kzalloc()`ed objects with `kfree()`, corrupting the SLUB freelist; the crash
surfaced later at the next allocation, which is why it looked intermittent.
Switching to `drmm_kfree()` fixed it.

## Remaining blocker: DSI command never completes

```
DMATX pre  len=8 ctrl=0x1f7 st0=0x0 intr=0x2010002 clk=0x23f
DMATX post ret=-110 ctrl=0x1f7 st0=0x0 intr=0x2010002
TB371FC_IRQIN = 0
```

Decoded with ACK's `dsi.xml`: `INTR_CTRL = 0x2010002` = MASK_CMD_DMA_DONE (b1) +
VIDEO_DONE (b16) + MASK_ERROR (b25), and **CMD_DMA_DONE (b0) = 0** — the DMA
completion event never happens, so this is *not* an interrupt-delivery fault.
Every command burns exactly the 200 ms software timeout.

Excluded so far:
- power/clock prep (the 110 failure paths never fire; `clk=0x23f` all on)
- `BLOCK_DMA_WITHIN_FRAME` (114: was set as bit12, clearing it changed nothing)

Next: dual-DSI clock/PHY chain — PLL0 lock state (bonded mode drives both links;
slave PLL1 must not be required to lock), PHY usecase, clock source select,
per-link `CLK_STATUS/LANE_STATUS/LANE_CTRL/CMD_DMA_CTRL`, and the trigger side in
`msm_dsi_manager_cmd_xfer_trigger()`.

## Artifacts

| round | Image sha256 | recovery sha256 |
|---|---|---|
| 106 | `cb33a7b0…74476c28` | `719a3bef…ad1766de` (111 payload lineage) |
| 109 | `61d8216d…8065656e` | `863e355e…ccbfe4d` |
| 110 | `05479b53…babc29d5d` | `98197deb…87ae22d4` |
| 112 | `11333dae…17a9c70210` | `438a1044…511c3f127` |
| 113 | `99556672…5fc3923f5` | `2d5515e1…124e308ba5` |
| 114 | `48779309…217a208d` | `8e6071c2…6d0cda01` |
| 115 (revert) | `24d03f3e…30d2db3` | – |

Firmware embedded (same bytes as the 094-verified initramfs set):
`a650_sqe.fw c863ceac…`, `a650_gmu.bin df79fa84…`,
`qcom/sm8250/lenovo/tb371fc/a650_zap.{mdt,b00,b01,b02}` with the device-specific
relative path preserved (the DTB `zap-shader` name was **not** changed).
