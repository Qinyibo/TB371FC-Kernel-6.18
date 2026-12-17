# TB371FC Native Smoothness v1 (`boot_a-tb371fc-a16-smooth-v1.img`)

- **Device**: Lenovo Xiaoxin Pad Pro 12.7 2023 (`TB371FC` / SM8250 / Snapdragon 870)
- **OS / Kernel**: Native LineageOS 23 / Android 16 + ACK Linux `6.18.65-tb371fc-android16-firststage`
- **Image**: `boot_a-tb371fc-a16-smooth-v1.img` (`100,663,296` bytes / exact 96 MiB slot image; payload `59.55 MiB`, `TEST_MODULE_AUDIT checked=100 issues=0`)
- **SHA-256**: `0d6f742497d8f8a0ebded31b6a1d91f9acaab684ab9113119fa373ca416e2858`
- **Includes**: All prior live-verified tracks (Low-Power v2, Torch + GT9772 AF, PD/PPS 4 PDOs, Pogo Keyboard, Fingerprint/RPMB `qseecomd`, 64+32-bit Mesa 25.2.8 Turnip Vulkan 1.3.318 + 32-bit Freedreno EGL/GLES, 4 GB ZRAM `lzo-rle`, safe 60 Hz default) + Native Smoothness v1 + deadlock-free cold boot (removed temporary `nonsecure` Gatekeeper APEX whiteout).

## 1. Native Smoothness Changes

1. **SM8250 big.LITTLE `cpuset` Isolation** (`init.tb371fc.stability.rc` + `start.sh`):
   - `top-app`: `0-7` (all 8 cores including Prime `cpu7`)
   - `foreground`: `0-6` (Little + Big, reserving Prime for `top-app`)
   - `system-background`: `0-3` (Little cluster only)
   - `background`: `0-2` (3 Little cores, isolating background tasks from UI threads)
   - `restricted`: `0-3`
2. **Fast `schedutil` Ramp on Big & Prime Clusters**:
   - `cpu4/cpufreq/schedutil/rate_limit_us = 500`
   - `cpu7/cpufreq/schedutil/rate_limit_us = 500`
   - `cpu0/cpufreq/schedutil/rate_limit_us = 1000` (power-efficient Little cluster)
3. **Native UFS 3.1 I/O Tuning**:
   - `sda`/`sde` `scheduler = [none]` (direct hardware NCQ without software I/O scheduler overhead)
   - `iostats = 0` (zero per-I/O stat accounting overhead)
4. **SurfaceFlinger & HWUI Stability Guardrails**:
   - `ro.surface_flinger.use_content_detection_for_refresh_rate = true`
   - Keep HWUI on `Skia (OpenGL)` (`skiagl`) — global `skiavk` causes Android 16 HWUI `queueCount >= 2` `SIGABRT` on Turnip (`queueCount == 1`), while third-party Vulkan apps/games use Turnip Vulkan 1.3.318 directly.
   - Keep stock `dalvik.vm.heapsize` (`768m/384m` on `zygote64_32`) + 4 GB `lzo-rle` ZRAM (`swappiness=100`, `page-cluster=0`).
5. **ART Profile Compilation**:
   - Ran `cmd package bg-dexopt-job` on cold boot to compile hot system/app profiles.

## 2. Cold-Boot Hardware & Telemetry Verification

- **Cold Boot Time**: `uptime=30.82s` (`sys.boot_completed=1`, `init.svc.bootanim=stopped`, deadlock-free).
- **Zero App/Framework/HAL Crashes**: `tombstones` unchanged after cold boot.
- **All Hardware Intact**:
  - `qseecomd` (PID active) + `android.hardware.biometrics.fingerprint@2.1-service`
  - Camera AF (`GT9772 V4L2 focus node registered`, `afAvailableModes`) + Torch (`android.flash.info.available`)
  - Type-C PD/PPS (`[sink]`, 4 PDOs)
  - Pogo (`i2c_hid=2`), Audio (`TB371FCFirstTFA`), `icc_bwmon=1`, `qcom_stats=1`
  - 64-bit & 32-bit Turnip Vulkan (`VK_DEV[0] name=Turnip Adreno (TM) 650 api=1.3.318 vendor=0x5143`, `EGL_OK ver=1.5`)
  - Safe 60 Hz default (`mActiveModeId=1`)

## 3. Reproducible `dumpsys gfxinfo com.android.settings` Benchmark

| Metric | Baseline (Before Smoothness v1) | Live Tuning Test (Pre-Flash) | Cold-Boot `smooth-v1` + `bg-dexopt` (12-swipe, 468 frames) | Delta vs Baseline |
| :--- | :---: | :---: | :---: | :---: |
| Total frames rendered | 281 | 285 | 468 | +66.5% sample |
| **Janky frames** | **2 (0.71%)** | 1 (0.35%) | **0 (0.00%)** | **-100% jank** |
| **50th percentile** | 6 ms | 6 ms | **6 ms** | 0% |
| **90th percentile** | 15 ms | 15 ms | **8 ms** | **-46.7%** |
| **95th percentile** | 17 ms | 17 ms | **8 ms** | **-52.9%** |
| **99th percentile** | 23 ms | 19 ms | **10 ms** | **-56.5%** |
| Missed Vsync / Slow UI / Deadline missed | — | — | **0 / 0 / 0** | Perfect |
| GPU 50th / 90th / 95th / 99th | 3–8 ms | 3–8 ms | **5 / 6 / 6 / 8 ms** | Stable |
| `Settings` Cold Start (`TotalTime`) | — | — | **603 ms** | Fast |

## 4. Optional Phase 2 Roadmap (Deferred to Avoid ABI/Panel Regressions)

1. **Stock 120 Hz Panel Mode**: Locate the exact OOT `panel-novatek-nt36523` `DCS B3=0x40` source before rebuilding `panel-novatek-nt36523.ko` to safely expose the stock 120 Hz mode (while keeping 60 Hz as safe default for Camera 30fps / Stylus 120/240Hz).
2. **`CONFIG_UCLAMP_TASK_GROUP=y`**: Requires a full kernel + all 100 `.ko` modules ABI rebuild (`struct task_struct` layout change).
3. **Post-`boot_completed` `read_ahead_kb=128`**: Android's `init.qcom.rc` resets `read_ahead_kb` to `1024` on `boot_completed`; add an `on property:sys.boot_completed=1` block in `init.tb371fc.stability.rc` in the next `boot_a` iteration to lock `128 KB` after `boot_completed`.
