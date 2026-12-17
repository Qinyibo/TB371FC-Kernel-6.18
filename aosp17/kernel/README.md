# TB371FC 6.18.65 driver delta

Before changing the kernel or replacing any module set, run the [board configuration and ABI checks](config-audit/README.md). The original 0001 memory experiment is superseded for comparison by the C208-based M3 candidate. Neither is a validated flash package.

The 2026-12-07 source snapshot already exposes panel0-backlight at 0..255.
For this snapshot apply aosp17/patches/0002-ktz8866-1207-android-scale.patch
in src. For the original Batch 3 tree the equivalent series is display
0007 then 0008. Each uses rounded 11-bit hardware levels, an initial
brightness of 102 and caches only successful paired writes.

Apply patches/peripherals/0006-usb-typec-ps5169-propagate-i2c-errors.patch
and patches/touch/0002-input-nt36523-bound-spi-transfers.patch in src.
Also apply the touch patch with -p5 in modules/touch for the separately
built panel follower variant. Use LF patch files on Linux.

audio/modules.load lists the USB audio closure in dependency order.
Merge these names once with the board RAM disk module list before depmod.
Keep the already shared PCM and media core modules single-instance.
The nine modules from the same kernel output passed depmod -ae against
System.map and matched the built drivers' vermagic. Both touch variants,
the backlight and PS5169 passed arm64 LLVM Kbuild with -Werror.
