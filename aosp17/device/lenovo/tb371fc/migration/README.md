# RC19h extraction boundary

The original vendor was checked against the 33,267,712-byte overlay.
Of 259 regular files, 200 matched and 20 collided with different content.
Discard those overlay entries. Of 39 missing files, boot-media.tsv accounts
for 25 (3,646,119 bytes), including the RC outside the boot-media directory.
Treat the remaining 14 separately. Empty masks and legacy helpers are
excluded. Mesa comes from the graphics build and the active A17 Bluetooth
HAL comes from the platform.

Use the allowlist as vendor-relative extraction paths with SHA-256 pins.
The early firmware section is normalized from the boot firmware root.
The other input roots are the A17 vendor and the extracted boot-media
payload. The SLPI registry on persist and Goodix TA on modem stay on
their respective partitions. Keep the AOSP multihal service and Goodix
kernel module in their source builds. Verify 41 hardware sensors after boot.

The 25 entries are accounted for individually. Build 19 modules against
the target kernel. Preserve two camera payloads and the extractor policy.
Retire the late wrapper and RC and regenerate hashes for the selected build.
Never install the overlay, shell launcher or its blanket service overrides.

For an existing RC19h vendor staging tree, omit retired-vendor-files.txt
at extraction and apply retire-services.patch from inside vendor. The patch
removes both peripheral manager services, their triggers and the three
obsolete HAL declarations. The five standalone service RCs and seven
executables are listed separately. cpustatsd is already absent in the
audited vendor. Reject vendor/ODM CPU stats entries, but require the
platform service from /system/bin/cpustatsd. Run on a fully booted device.
The read-only probe observes both positions of each of the eight ring
buffers without consuming data and checks that the same process survives
a 60 s observation. Build the probe outside the source checkout.

```sh
export CPU_STATS_PROBE="$PWD/cpustats-progress"
"$NDK_BIN/aarch64-linux-android36-clang" -std=gnu11 -O2 -Wall -Wextra -Werror \
    "$DEVICE_DIR/tools/cpustats-progress.c" -o "$CPU_STATS_PROBE"
bash "$DEVICE_DIR/tools/verify-cpustats.sh" "$CPU_STATS_PROBE"
```

Run tools/verify_tb371fc.sh from a Bash host with GNU timeout and a wired
root debug transport. ADB selects the platform tool executable, ANDROID_SERIAL
selects the tablet. Keep the display awake, Wi-Fi connected, Bluetooth on,
and play audio on the speakers before starting. The network check uses
HTTP from the device shell. Verify the browser and individual speakers
separately. Charging is evaluated both at the input and at the cell.
A USB data port may deliver too little current for a net charge.

Use --stress with an unlocked test screen that supports rotation.
A screen blank alone does not count as suspend. The kernel suspend counter
must advance. If USB prevents suspend or a protected lock screen blocks
rotation the log shows the failed condition. The host restores the
brightness, rotation and radio state on exit while transport is available.
The report directory contains local diagnostic logs. Review before sharing.

## RC12 ramdisk handoff

Apply 0001-remove-vendor-loop.patch at the unpacked ramdisk root. Line 157
protects the persistent layout. Keep it and the physical erofs vendor entry.
Remove the loop setup, staging mount, overlay module load, success marker
and the corresponding first-stage fstab layer. Omit bin/vendor-overlay.erofs
and bin/overlay.ko from the new ramdisk file list. The former 25 entries in
boot-media.tsv remain the transfer ledger. Do not re-activate the old RC or
start.sh. Include the payloads selected there and the service exclusions in
the native vendor before pairing it with the new ramdisk. This diff alone
does not install the payloads, retire the old services or rebuild a boot image.
