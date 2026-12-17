# MM8013 on TB371FC, M1 runtime test

Apply the patch to the matching 6.18.65 tree, then build the existing
CONFIG_FUEL_GAUGE_MM8013=m target with the same kernel configuration,
Module.symvers and LLVM toolchain. The source SHA-256 before patching was
95424024fd2eb892b70d47360a15a6381afe00393107245ac440d1bb88525891.
The tested build used clang r596125, ARCH=arm64 LLVM=1 KCFLAGS=-Werror.
For an isolated rebuild put the patched mm8013.c and a Makefile containing
`obj-m := mm8013.o` in an empty directory and run

```sh
make -C "$KERNEL_OUT" ARCH=arm64 LLVM=1 M="$PWD" KCFLAGS=-Werror modules
llvm-strip --strip-debug -o "$ARTIFACTS/mm8013.ko" mm8013.ko
```

The module lives in ramdisk /bin/mm8013.ko, not the physical vendor partition.
The live A/B changed only the in-memory module. Running ELF build IDs were
a1d0ca95ee769dfe47119dd6ec6ad61200e03176 and
7a61e47f7caa7bbb2087ccbf918de84f3c0cb6d0. A reboot restores the first one.
The isolated test caused a short battery removal event. Package the module
at build time for production, never reload the module from an init script.

## Evidence

Before the change, 64 samples over 315 s all showed 3789 mV in BatteryService
while the gauge voltage moved and charge_now increased 2301 to 2328 mAh.
The driver had no change notifier. This explains an update gap, but the
historical 34% vs 0% event has not been reproduced from the same boot.
The new worker checks the actual status, SOC and voltage every 10 s when
awake. It does not wake a suspended device. It reports status and SOC changes
and voltage deltas of at least 10 mV. The gauge current sign and hardware
charge controls are untouched.

After the change, all 66 pairs in device/lenovo/tb371fc/power/diagnostics/MM8013-sync.csv
matched on SOC and status, including 26 to 27 percent and two screen cycles.
SystemUI BatteryController showed mLevel=27 and mCharging changed with load.
Do not interpret the ADC deltas as proof of an original charger or PD contract.

The board genfs rules label gauge and charger telemetry as sysfs_batteryinfo.
Live labels were tested on the measured attributes only. health@2.1-service
logged no new denials in the second screen cycle, in permissive mode.
The board subset check passed. The combined legacy vendor 30.0 and current
system inputs failed strict secilc with 431 neverallow diagnostics before
any changes. Adding only the gauge rule gave byte-identical diagnostics.
This is not full enforcing validation. No policy binary was installed.

Raw data and pre-change files are under D:/capture/TB371FC-20261212-POWER-01.

## Pinned boot packaging

Run `bash pack-m1-gauge.sh BOOT_M1 TESTED_KO EMPTY_NEW_PATH` as a user able
to restore the device nodes from the original ramdisk. Use the AOSP host
mkbootimg and unpack_bootimg tools. All inputs are SHA-256 pinned to the
tested M1 image and gauge module. This verifier does not flash anything.
Both repacks yielded 61,390,848 bytes with SHA-256
1301ad0d5a0d825a06e975f4f746990a085e80b4ad7e7e25824705f517d52f8f.
All 271 ramdisk entries were compared including modes, owners, device IDs
and link targets. Only the gauge file content changed. The candidate has
not been booted. It does not include the separate vendor policy changes or
temporary init service stops.
