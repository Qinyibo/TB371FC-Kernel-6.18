# test-097 … test-104 — ACK display bring-up and the reset it exposes

Short version: on the ACK 6.18.65 kernel the display stack can now be brought up
(TF card, system/vendor, Android init, ADB all work), but **the device resets
≈8.6 s after the 6.18 CDC console appears whenever the two DSI hosts bind**.
With the DSI hosts not binding it is stable.

## Round-by-round

| round | Image | DTB | payload | result |
|---|---|---|---|---|
| 095 | ACK, no board display patch | standard | ACK modules | boots, but **no TF card** (sdhci lacks 0005) |
| 096 | ACK + 0005 module only | standard | ACK modules | TF card OK (`mmcblk0 SDU1 58.2 GiB`), Android init + ADB OK, **no DRM** (`/sys/class/drm` empty), SurfaceFlinger aborts `no suitable EGLConfig found`; **stable 647 s** |
| 097 | 096 + DSI PHY cfg + TB371FC panel module | standard | full display | display path enters, **reset 8.7 s** after `android_usb` appears |
| 098 | same as 097 | standard | stock panel module (panel can never bind) | **reset 8.6 s** — panel driver is not the cause |
| 099 | 097 Image + 7 `TB371FC_MK` markers | standard | full | reset 8.6 s; markers never visible (the CDC console only exists from ≈2.9 s, the markers fire at ≈2.0–2.2 s) |
| 100 | 099 Image | standard | init replays `dmesg` into `/dev/kmsg` | no 6.18 console at all this run (reboot cycle), experiment invalid |
| 101 | PHY bound but mapped to stock `dsi_phy_7nm_cfgs` | standard | stock panel | **reset 8.56 s** — the board cfg/quirks are not the cause |
| 102 | 101 Image | **DPU node disabled** | stock panel | **reset 8.58 s** — DPU disabled verified by reading `status` back from the flashed image, DSI/PHY still `okay` |
| **103** | 097 Image (TB371FC PHY cfg) | **DSI controller compatibles replaced**, PHY untouched | stock panel | **stable**: `android_usb` stayed up, ADB came back at 468 s uptime, and `ae94400.phy → msm_dsi_phy` confirmed bound |
| 104 | DSI PHY cfg + `clk_skip_sync_release` switch | standard, full display | full | **reset 8.56 s** |

## Where the fault is pinned

```
096  PHY not bound, DSI deferred      -> stable 647 s, no DRM
102  PHY bound, DSI bound, DPU off    -> reset 8.6 s
103  PHY bound, DSI NOT bound         -> stable (>=468 s), PHY confirmed probed
```

The PHY's own probe, its PLL registration and its clock registration are fine —
103 proves it. The reset needs the **DSI host / DSI controller bind** to happen.

## Two hypotheses disproved by source inspection

1. **clk boot-state hold / `sync_state` release.** ACK's `clk.c` carries the
   `clk_sync_state()` / `CLK_DONT_HOLD_STATE` machinery and our 094 tree does
   not, which looked like a perfect fit for `sync_state() pending due to
   ae94000.dsi`. But `.sync_state = clk_sync_state` is registered **per driver**,
   and `dispcc-sm8250`, `gcc-sm8250` and `gpucc-sm8250` do not register it at
   all. The switch added in 104 is therefore inert on sm8250 — confirmed by the
   round still resetting at 8.56 s.
2. **`clk_rcg2_shared_floor_ops.init`.** ACK adds `.init =
   clk_rcg2_shared_no_init_park` there. sm8250 does not use that ops:
   `dispcc-sm8250` uses `clk_rcg2_ops` / `clk_rcg2_shared_ops`, `gcc-sm8250`
   uses `clk_rcg2_ops` / `clk_rcg2_floor_ops`.

## Source comparison summary (our 094 tree vs ACK)

- `.config`: 26 value differences, none in clk/icc/pmdomain/DRM/IOMMU.
- DTB: identical.
- `drivers/gpu/drm/msm/dsi/*`: **byte identical** after porting the three PHY
  files (`dsi.c`, `dsi_manager.c` and `dsi_host.c` untouched).
- `drivers/pmdomain/qcom`, `drivers/interconnect/qcom/icc-rpmh.c`,
  `drivers/clk/qcom/{dispcc,gcc,gpucc}-sm8250.c`: identical.
- Remaining differences are all *ACK being newer* (runtime-PM device_link flags,
  `attach_dev(..., old)` IOMMU API, adreno RGMU support, …), i.e. ACK has more,
  not less.

Meanwhile our own 6.18 tree demonstrably has working DRM on this device:
```
TB371FC_DIAG GFX up=95.12 allocator=found composer=found sf=found drm=card0,renderD128,
```
(094 `kernel-kmsg.txt`). So the reference implementation exists — it just is not
the ACK tree.

## Artifacts

| round | recovery sha256 |
|---|---|
| 096 | `366160396400e1bd1ed8fb578adb7c1dc25835d8c31495f1081598fc308fcd6b` |
| 097 | `86368fd6137a09e2705d01e528ce9dc7026b4ef7c8fd6275e102e1b8be6899f8` |
| 098 | `95eadf7402a5b025077dcde6f0a89d255a31f2bd188e687197316d6b9ca78ae7` |
| 099 | `de76daad0e3b588b6210cae6bd240c5650718596d8437a512b1b9de324063743` |
| 100 | `cf2a69e8dcb340ae4bfd4ff9e83062fe2e80d10b57bf8081c287cff8620ba5bf` |
| 101 | `2afcc0fd58354a1bdbee905388018fda9c4827eff320e8b83d5524c3b192e60f` |
| 102 | `657cb4ae66f47efe19a1110d80a1c89588bf9a3c2f1771c11b961387d3461d44` |
| 103 | `1352097383fae901ca30e2050a053a6e19158144fc0b7126f7ec1ba0c6b7b5a7` |
| 104 | `75ca916c53881a23e1dc1fb37ce0d93ad9c5512723e7e3534ec44824bcb33959` |

Console captures and the ACK build tree stay outside the repo (they are hundreds
of MB); the extracts needed to re-derive the table above are quoted inline.
