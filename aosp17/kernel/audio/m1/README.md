# M1 cold boot and capture DAI

Use build-boot.sh with the pinned boot and vendor images, the slot A overlay
(index 2), matching Kbuild output, Android platform file contexts and a new
work directory. Requires root on Linux for read-only loop mounts. Run with
AOSP host tools and the kernel toolchain on PATH. No device write is made.
The QS card source is tools/audio/qs/tb371fc_firstcard_listen.c, identical
after LF normalization to the clean machine driver. Do not add another copy.

2026-12-12 A17 QPR2, slot A, boot only. SHA-256 of the first 61390848 bytes
read from boot_a matched cddf4165bd501327862d23cbb458721411e4389f71a7779a9b5e42f424394e81.
The Image and boot arguments were unchanged. The board overlay adds the
capture DAIs. A single loader in physical vendor now owns the card and TFA.
The remaining legacy overlay must be migrated in M2.

    sys.boot_completed=1
    [102.344984] TB371FC_QS_CARD: registered TB371FCFirstTFA links=5 codecs=4 qs_group=1 android_media=1
    00-00: MultiMedia1 (*) :  : playback 1
    00-02: MultiMedia2 (*) :  : capture 1

This proves enumeration only. The old vendor still requires a replacement
for its S32-only amplifier driver, stereo HAL and stalled Codec2 declaration.
