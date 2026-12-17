# TB371FC Native Smoothness v2 (`boot_a-tb371fc-a16-smooth-v2.img`)

- **Device**: Lenovo Xiaoxin Pad Pro 12.7 2023 (`TB371FC` / SM8250 / Snapdragon 870)
- **OS / Kernel**: Native LineageOS 23 / Android 16 + ACK Linux `6.18.65-tb371fc-android16-firststage`
- **Image**: `boot_a-tb371fc-a16-smooth-v2.img` (`100,663,296` bytes / 96 MiB slot image; raw payload `59.55 MiB`, `TEST_MODULE_AUDIT checked=100 issues=0`)
- **SHA-256**: `7436199c2d64ff8c929e0a153555a5ec67d820673439e2b8c8a542fd013bc13c`

## 1. Three-Tier Native Refresh Rate Architecture (`144 / 120 / 60 Hz`)

Patched `drivers/gpu/drm/panel/panel-novatek-nt36523.c` (`tb371fc_modes[]`, enabled for both BOE & Tianma panels) to expose all three native DRM modes:

| DRM Mode ID | Refresh Rate | Pixel Clock | HTotal x VTotal | Role |
| :---: | :---: | :---: | :---: | :--- |
| **id=1 (PREFERRED)** | **144.00 Hz** | `1030248 kHz` | `3490 x 2050` | Primary default for daily UI, scrolling, and high-refresh apps |
| **id=2** | **120.00 Hz** | `858540 kHz` | `3490 x 2050` | Compatibility tier (exact integer multiple of 30/60fps & 120/240Hz stylus, zero 144Hz beat jitter) |
| **id=3** | **60.00 Hz** | `858540 kHz` | `3490 x 4100` | Ultra-low / app-requested / Camera / Battery Saver tier (same 858.54 MHz clock as 120Hz, VFP-only) |

### Native DisplayModeDirector Policy
- `settings put secure match_content_frame_rate 2` (`SWITCHING_TYPE_ACROSS_AND_WITHIN_GROUPS` — unlocks cross-group seamless mode switching across all 3 modes)
- `settings put system min_refresh_rate 120.0` (overrides AOSP `PRIORITY_DEFAULT_REFRESH_RATE=60` clamp so `primary` stays in `[120.0, 144.0]`)
- `settings put system peak_refresh_rate 144.0`
- Result: `mDesiredDisplayModeSpecs={baseModeId=1 allowGroupSwitching=true primary=(120.0..144.0) appRequest=(0.0..144.0)}`

## 2. Deeper Native Hardware Tuning (Smoothness v2)

- **GPU Devfreq (`3d00000.gpu`)**: `polling_interval` reduced `50 ms -> 10 ms` (5x faster frequency ramp for 144/120 Hz frames; 99th GPU frame time dropped `8 ms -> 5 ms`).
- **UFS 3.1 Controller Devfreq (`1d84000.ufshc`)**: `polling_interval` reduced `60 ms -> 15 ms` (4x faster ramp from 37.5 MHz to 300 MHz on cold app launches).
- **VM & Block I/O**: `vm.vfs_cache_pressure = 50`, `iostats = 0` on `sda`, `sde`, and `dm-0..dm-5`, `scheduler = [none]`.
- Retains all Smoothness v1, Low-Power v2, Stability v2 (64/32-bit Turnip Vulkan 1.3.318 + 4 GB ZRAM), Torch+AF, PD/PPS, Pogo, Fingerprint/RPMB features.

## 3. Live Hardware Verification & `dumpsys gfxinfo` Benchmarks

| Benchmark / Check | Result (Cold-Boot Live Verified) |
| :--- | :--- |
| Cold boot | `uptime=35.00s`, `boot_completed=1`, `bootanim=stopped`, `tombstones_new=0`, zero DRM/DSI errors |
| DRM modes | `DRM_MODES_COUNT=3` (`[144.00002, 120.00001, 60.0]`, `defaultModeId=1`) |
| **144 Hz Scroll (`com.android.settings`, 12-swipe)** | **1,008 frames**, **Janky: 2 (0.20%)**, **50th=5ms / 90th=8ms / 95th=9ms / 99th=11ms**, **GPU 50/90/95/99th = 2/3/3/5ms**, `Missed Vsync=0`, `Slow UI=0` |
| **120 Hz Scroll (`com.android.settings`, 12-swipe)** | **497 frames**, **Janky: 4 (0.80%)**, **GPU 50/90/95/99th = 3/4/4/5ms**, `Missed Vsync=0` |
| **Camera (`org.lineageos.aperture`)** | Cold start **441 ms**, `Stream 0 + Stream 1` active, SurfaceFlinger **auto-switched out of 144 Hz** (`activeMode=60.00 Hz`) with zero beat jitter, restores 144 Hz on exit |
| Devfreq & VM | `3d00000.gpu/polling_interval=10`, `1d84000.ufshc/polling_interval=15`, `vfs_cache_pressure=50`, `iostats=0` |
| Hardware Regression | `qseecomd` + `fps_hal`, `cameraserver`, `Swap: 4095 MB`, Wi-Fi ADB `<LAN-IP>:5555` all intact |
