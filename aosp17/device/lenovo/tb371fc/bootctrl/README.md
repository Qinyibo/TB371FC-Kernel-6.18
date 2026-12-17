# TB371FC A17 Boot Control

Build the board AIDL V1 service with the source instructions in
`vendor/lenovo/tb371fc/README.md`. Its only registered instance is
`android.hardware.boot.IBootControl/default`. Soong supplies the init
service, VINTF fragment, Qualcomm GPT implementation and AOSP snapshot
support. The 1.1 types are a build dependency of the snapshot implementation.
No HIDL Boot Control service is installed.

The current slot comes from the boot suffix. The active slot is selected
only when the active bit identifies exactly one slot and the primary and
backup GPT attribute bytes agree. Initialization requires both boot nodes
and a known slot. It never initializes a Virtual A/B record. Snapshot APIs
require a valid existing record. Do not infer OTA support from a successful
link or from the historical device results below.

The old two-library build and EROFS repack recipe are archived at
`a5b880e16`. Do not feed a new binary to that image-specific recipe.

## Historical M1 first stage and hardware evidence

These results used the old backend. The new backend still needs independent
device verification. Preserve the validated partition layout and permissions
until the native first-stage migration.

On this 128 GB board, the active A slot maps xbl and xbl_config to sdb,
and the other 20 paired entries to sde. The original A17 ramdisk made
these LUNs read-only. A trace captured the first GPT header write at byte
4096 of sdb returning EPERM. In persistent mode the A17 patch validates
the layout and keeps both raw parent LUNs writable. Partition nodes on
both remain read-only. A privileged raw write still spans the entire LUN.
Do not generalize this layout to other devices or B-slot OTA support.
The guard is transitional until native first-stage migration.

## Device evidence

Boot SHA-256 a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17
(61,390,848 bytes). Vendor SHA-256
735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c
(555,274,240 bytes, 3212 entries, zero unlabeled).
Verified service SHA-256 c34bea20e9225f6b4a83b8c421abffd1197c4fcca84a2d8aa6e268461b80477b.

First full boot from bootloader, with the AIDL vendor already installed

    TB371FC_ANDROID_STORAGE_PERSISTENT disks=6 block_nodes=97 ro=92 metadata=sda11 userdata=sda15 gpt=sdb,sde
    BootControlTB371FC: registered android.hardware.boot.IBootControl/default
    vold: Using AIDL version of IBootControl
    BootControlTB371FC: markBootSuccessful caller=997 slot=0 readback=1
    sys.boot_completed=1
    User 0 RUNNING_UNLOCKED
    bootctl is-slot-marked-successful 0 -> 1 (exit 0)
    Fastboot slot-successful:a=yes slot-retry-count:a=6

Both GPT headers and entry arrays on both LUNs passed CRC checks.
Only boot_a byte 54 changed (0x2f to 0x77) in the partition arrays.
The last pre-flash Fastboot count was 5. An earlier manual slot reset
predated these observations. No manual success mark was used.

Second full boot from bootloader (different Linux boot ID)

    vold: Using AIDL version of IBootControl
    BootControlTB371FC: markBootSuccessful caller=984 slot=0 readback=1
    sys.boot_completed=1
    User 0 RUNNING_UNLOCKED
    bootctl is-slot-marked-successful 0 -> 1 (exit 0)
    Fastboot slot-successful:a=yes slot-retry-count:a=6

All saved GPT regions matched the first boot byte for byte. Both exact
boot image readbacks matched. No obsolete HIDL version or mark failure
appeared in the collected logs. Independent shell queries were used after
an early sampling race and an event watcher interrupted by the planned
return to Fastboot. These are bootloader restarts, not hard power cycles.
ADB appeared after 112.235 and 111.750 seconds. Early mount_all still
took 80178 and 80192 ms. No mount changes are included here.
