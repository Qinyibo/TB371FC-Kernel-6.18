# ACK 6.18.65 bring-up — build artifacts, module port, SD redriver fix

The Android Common Kernel 6.18.65 build lives outside the repo at
`/var/tmp/ack-61865-build` (`src/` = kernel_common, `out/` = build output).
Everything below is reproducible from that tree; only the deltas we applied are
recorded here.

## Board deltas applied to the ACK tree

| patch | file(s) | why |
|---|---|---|
| `platform/0005-mmc-sdhci-msm-sequence-optional-sd-redriver.patch` | `drivers/mmc/host/sdhci-msm.c` | without it the SDHCI controller probes but **no card is ever detected** (no redriver power sequencing), so system/vendor can never be mounted |
| `display/0003-drm-msm-dsi-add-tb371fc-phy.patch` | `dsi/phy/dsi_phy.c`, `dsi_phy.h`, `dsi_phy_7nm.c` | ACK has no `lenovo,tb371fc-dsi-phy-7nm` entry, so the DSI PHY never binds and the MDSS component master can never complete (no `card0`) |
| `display/0002…` (panel) | `drivers/gpu/drm/panel/panel-novatek-nt36523.c` | ACK only knows j606f/elish variants; our DTB declares `lenovo,tb371fc-tianma-nt36532` |

Not needed: `display/0007` (DPU compressed-width round-up) is **already upstream
in ACK**. `0001/0004` are dt-bindings docs. `0006` is DTS.

ACK native KABI was preserved: `drivers/mmc/host/sdhci.h` was deliberately **not**
ported (its diff is upstream-vs-ACK `ANDROID_KABI_RESERVE` / `tuning_err` layout,
not a board fix).

## Module build pitfalls (recorded so they are not rediscovered)

1. `scripts/config` must be called with an absolute path or the symbol is never
   written into `.config`.
2. A symbol that was just appended to `Kconfig` has no line in `.config`; a `sed`
   replacement silently does nothing and `olddefconfig` then defaults it to `n`.
3. `make M=<dir>` skips `syncconfig`, so `include/config/auto.conf` never learns
   the new symbol and no `.ko` is produced. Use the directory target
   (`make O=out drivers/.../`) first, then `make M=... modules` to link.

## Artifacts

### Kernel images

| build | sha256 | size |
|---|---|---|
| ACK, no board display patch | `d62ede5f63928fccd514b48819a0881d34318ffd12b60469e8de31b62af2e47a` | 49,006,600 |
| ACK + DSI PHY cfg + panel | `8efa8b392a8d48cbc2fb11a54865feee0a406af367b5898ae44695489668ab98` | 48,941,064 |
| + `TB371FC_MK` markers | `05d7fd01bd8f2bbc5269a1420274d3a375a450f35cda184f9aa6a04f4ed284d9` | 48,941,064 |
| PHY mapped to stock 7nm cfg (101) | `d0301bd70a6221648fc415597ecad41e14fa5381403c16914ce72aa06d99e8e2` | 48,941,064 |
| + `clk_skip_sync_release` switch (104) | `a38ae186be3a7a7af22214d643ebc566d945681cd487b4c1e84373a9de16a93c` | 48,941,064 |

### Modules (all vermagic `6.18.65-tb371fc-android16-firststage`)

| module | sha256 | size |
|---|---|---|
| `sdhci-msm.ko` (with 0005) | `95b5657f2dc366d61d546306ec3ae38246d6f83aa65d2c876f771fcf71fb5f55` | 505,904 |
| `sdhci-msm.ko` (stock ACK) | `5fddc9b11ad47281787da1e77d7b0652e343cc0f50c315c831571cee5fca9eb0` | 515,536 |
| `tb371fc-ktz8866.ko` | `331e570b66fce411184e15ee2a69713da6c6c0058bc55f2dd92220580000808c` | 355,096 |
| `panel-novatek-nt36523.ko` (TB371FC) | `574de3982455a78f0b4a55784ccfb5ef60287b7507b2375702cc523816fcba31` | 830,128 |
| `panel-novatek-nt36523.ko` (stock ACK) | `7afa67efe7b0651dc42c858418b17dce49b6115812fc00399e33dd3ce25c0fbc` | 620,408 |

Symbol CRC check against `out/Module.symvers`: 91 + 21 + 43 modversion entries,
0 mismatches, 0 unresolved symbols missing from the kernel. `CONFIG_MODVERSIONS=y`,
no `CONFIG_MODULE_SIG_FORCE`.

## Config delta vs our own 6.18 tree

Only 26 real `CONFIG_*` value differences, and **none** in clock, interconnect,
pmdomain, DRM/MSM or IOMMU. The kernels differ in source, not in configuration.
