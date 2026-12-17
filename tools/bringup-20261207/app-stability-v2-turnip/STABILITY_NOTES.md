# TB371FC Third-Party App Stability v2 + Mesa 25.2.8 Turnip / 32-bit EGL Notes (2026-12-07)

## Summary

Phase 1 + Phase 2 third-party app stability bring-up and live-verified graphics/memory configuration on Lenovo Xiaoxin Pad Pro 12.7 (`TB371FC`, SM8250, Android 16 + Linux 6.18.65).

## Verified Runtime State

- **Graphics (64-bit & 32-bit EGL + Vulkan Turnip)**:
  - Live-verified 64-bit and 32-bit **EGL 1.5** (Mesa 25.2.8 Freedreno) and **Vulkan 1.3.318** (Turnip Adreno 650, `vendor=0x5143`).
  - Cross-compiled against Android API 30 (NDK r26d) with a static `drmSyncobjQuery2` shim so zero `drm*` symbols are missing against stock vendor `libdrm.so` (see `verify-report.txt`).
  - Installed with `same_process_hal_file` SELinux contexts for SP-HAL loader compliance.
  - Large (>5 MB) compiled `.so` artifacts (`vulkan.freedreno.so`, `libgallium_dri.so`) are intentionally excluded from Git; rebuild via `step20_build_stable_v2_mesa_turnip.sh`.
- **Memory / ZRAM**:
  - Live-verified 4 GB ZRAM (`lzo-rle`, `vm.page-cluster=0`, `vm.swappiness=100`, `Swap: 4095 MB`).
- **Display Refresh Rate**:
  - Safe **60 Hz** default refresh rate (`mActiveModeId=1`) to avoid 144 Hz Camera 30 fps and Stylus 120/240 Hz beat jitter.
  - Next step: add the stock **120 Hz** display mode alongside 60 Hz / 144 Hz.
- **System Services, Media & Boot Image Integrity**:
  - Masked `nvram.rc` (`CRASH=0`).
  - Preserved AIDL `c2/v4l2` media codecs and ClearKey/Widevine DRM.
  - Verified `boot_a` image:
    - Size: `59.55 MiB`
    - SHA-256: `7111d57a97b70fa2686309179e30426a27c07b699a2ee02dc908c8d97f4399e8`
    - Module audit: `TEST_MODULE_AUDIT checked=100 issues=0`

## Artifacts in This Directory

- `step18_app_stability_audit.sh`: Phase 1 app stability audit script.
- `step20_build_stable_v2_mesa_turnip.sh`: Phase 2 Mesa 25.2.8 32-bit EGL + 64/32-bit Turnip cross-compilation & packaging script.
- `step21_build_gfx_smoke.sh`: 64-bit / 32-bit EGL + Vulkan graphics smoke test build/run script.
- `verify-report.txt`: ELF/NEEDED/SONAME/symbol verification report for the Mesa 25.2.8 outputs.
