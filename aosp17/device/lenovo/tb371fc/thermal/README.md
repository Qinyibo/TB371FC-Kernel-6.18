# TB371FC Thermal AIDL V3 (M1 Thermal01)

Board service for AOSP 17 QPR2. The kernel owns every actuator and trip.
The HAL reads the boot inventory in name order. Passive trips map to
LIGHT and MODERATE in ascending order, hot to SEVERE, critical to SHUTDOWN.
These severity mappings are board policy. All temperatures come from
thermal zones, including the MM8013 battery. No calibrated SKIN is exposed.

The worker uses CLOCK_MONOTONIC, without a suspend wakeup. It samples at
two-second intervals. Temperature read failures yield NaN and cannot
publish a false recovery. Each cooler must first supply a valid state.
V3 has no missing integer value and requires stable lists. An offline
cooler retains its last measured state, logs the loss and emits no
transition until it reports a changed state. The HAL never writes sysfs.

## Build and test

Use LF files, AOSP host tools on PATH, the NDK LLVM prebuilt root and
a fresh ext4 scratch directory. Build the non-installed Binder probe
against the very same generated objects. For a full product build use
the Android.bp module, its rc and manifest, and merge file_contexts into
the board policy. End-to-end product integration remains pending.

    bash build-thermal.sh "$AOSP" "$NDK" "$SCRATCH/build"
    bash build-probe.sh "$AOSP" "$NDK" "$SCRATCH/build"
    bash pack-thermal.sh "$USB01" "$SCRATCH/build/android.hardware.thermal-service.tb371fc" \
        "$REPO/aosp17/kernel/audio/m1/audit-labels.py" "$SCRATCH/pack"

The temporary M1 EROFS packer requires root for read-only mounts and
xattrs. Reject any difference outside the two removed QTI Thermal 2.0
files, the three new files and the replaced exec label rule. Leave
thermal-engine and the separate QTI limits service untouched. The latter
still fails to link android.hardware.thermal@2.0.so. Its removal needs a
separate consumer check. Do not install old HIDL libraries.

## Hardware results, 2026-12-13

- USB01 input 556662784 bytes, 4cb83a37125a94c56c31a08ca86378552d1b35e3e9262b6fd4684a76dcbfa573
- Thermal01 output 558559232 bytes, 95fe73ba0b760c0c28838802835d71960699fd67dc3c49e2e083d021c3e28ab7
- Unchanged boot affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9
- TWRP vendor_a SHA-256 matched over the exact image length. 3214 entries,
  zero unlabeled. ADB watcher 25.89 s, early mount_all 4 ms.
- Android boot df3ee2c4-7415-42c1-b6b8-01ba4d0af513. At uptime 30.03 s
  boot_completed=1, user 0 RUNNING_UNLOCKED, slot A successful, USB
  sink/UFP configured, 41 sensors, BT on, Wi-Fi enabled, both PCM nodes.
- HAL Ready: true. PID 1229 in hal_thermal_default. CPU0 52.6 to 33.5 C,
  GPU top 40.1 to 30.7 C and battery 20.8 to 21.0 C. Kernel policy
  clocks 1804800/2419200/844800 kHz at one sample, all five cooling
  states 0. No forced heating. No synthetic event or threshold changes.
- Live probe: IThermal V3 zones=26 limits=26 cooling=5, stable lists,
  SKIN absent, CPU coolers 3. Both listener types registered, rejected
  duplicate registration, unregistered and rejected double unregister.
  Actual over-temperature notification and throttling, sensor loss,
  enforcing and power-off cold start remain unverified.
