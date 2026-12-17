# TB371FC Native Low-Power Optimization Notes (v2, 2026-12-07)

This directory contains the reproducible native low-power build script and read-only live power/IRQ telemetry script for the Lenovo Legion Y700 2023 (`TB371FC`, SM8475 / Android 16 + Linux 6.18.65).

## Files

- `step17_build_lowpower_v2.sh`: Incremental kernel + SELinux-labeled `vendor-overlay.erofs` + ramdisk/boot repack script applying all native low-power fixes below.
- `step16_power_arch_audit.sh`: Read-only on-device power, cpufreq/cpuidle, RPMh sleep, wakelock, tracing, devfreq, thermal, and 2-second IRQ delta audit script.

## Native Power & Stability Fixes

1. **Remove 2s debug heartbeat timer (`TB371FC_HB`)**:
   - Disabled `tb371fc_hb_timer` (`mod_timer` every 2000 ms) in `drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c` and rebuilt `Image.gz`.
2. **Disable periodic diagnostic beacon storms**:
   - Disabled the 5s `los23-diag-beacon.sh` fork/exec loop in ramdisk `/init`.
   - Masked `etc/init/tb371fc-diag-beacon.rc` in `vendor-overlay.erofs`.
3. **Mask crash-looping `time_daemon`**:
   - Masked `etc/init/init.time_daemon.rc` in `vendor-overlay.erofs` and issued `ctl.stop time_daemon` during late boot cleanup.
4. **Disable 4 leftover debug ftrace instances**:
   - Disabled `tracing_on` across all 4 `/sys/kernel/tracing/instances/*` ring buffers as well as the main `/sys/kernel/tracing/tracing_on` instance to eliminate idle tracing CPU/memory overhead.
5. **Proper SELinux labeling on `vendor-overlay.erofs`**:
   - Rebuilt `vendor-overlay.erofs` with `mkfs.erofs -zlz4hc --mount-point=/vendor --file-contexts=...` so all overlaid binaries/configs carry valid vendor SELinux contexts instead of unlabeled/avc-denial churn.
6. **Load SoC interconnect & RPMh sleep telemetry modules**:
   - Packaged and loaded `icc-bwmon.ko` (interconnect bandwidth monitor / dynamic bus scaling) and `qcom_stats.ko` (RPMh / system sleep residency stats).
7. **Persistent `tb371fc_qseecomd` init service**:
   - Replaced oneshot launch with a persistent `service tb371fc_qseecomd /vendor/bin/qseecomd` (`class core`) alongside `vendor.fps_hal` and `vendor.gatekeeper-1-0`, avoiding cgroup-kill/respawn loops for fingerprint/Gatekeeper/RPMB.
8. **Native `ueventd.rc` torch permission rule**:
   - Added `/sys/devices/platform/soc@0/c440000.spmi/spmi-0/0-05/c440000.spmi:pmic@5:led-controller@d300 tb371fc_torch_sync 0660 cameraserver camera` directly in `vendor/etc/ueventd.rc`.
9. **Native 60/144Hz idle refresh rate**:
   - Preserves native adaptive refresh-rate switching between 60 Hz (idle) and 144 Hz (active) without forcing constant 144 Hz scanout.

## Measured Live Idle IRQ Reductions (2-Second Delta)

Measured on-device with `step16_power_arch_audit.sh` before vs. after applying the native low-power v2 image:

| IRQ Source | Baseline (/2s) | Low-Power v2 (/2s) | Reduction |
| :--- | ---: | ---: | ---: |
| `IPI0` (Rescheduling interrupts) | 190 | 4 | **-97.9%** |
| `apps_rsc` (RPMh RSC) | 279 | 40 | **-85.7%** |
| `arch_timer` | 1637 | 350 | **-78.6%** |
