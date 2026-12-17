# TB371FC A17 early UFS mounts, 2026-12-13

The early vendor fstab ran before the late bootdevice repair. Its four
waits used an invalid UFS path. Use soc@0 in init.target.rc and the
existing by-name links with slotselect for the three firmware volumes.
Keep a single read-only persist mount before the ADSP registry copy.
The M1 changes apply to the currently effective copy in the ramdisk.
During M2 move these rules to the physical vendor tree before removing
the overlay. Remove the duplicate modem mount from init.tb371fc.memfd.rc
(line 17, EBUSY after this change) and its redundant link replacement.
Do not reintroduce the old DWC3 name or drop the GPT parent policy.

## Reproduce

Use WSL ext4 as root, the same AOSP boot v2 tools, cpio, gzip, erofs-utils
and Python 3 with assertions enabled. The arguments below are absolute
paths. The third argument must not exist. The script never flashes.

    bash build-early.sh "$GPT2_BOOT" "$AIDL_VENDOR" "$NEW_BUILD"
    sha256sum "$NEW_BUILD/pack/boot.img"

| Input or output | Bytes | SHA-256 |
|---|---:|---|
| boot-a17-qti-gpt2.img | 61390848 | a15f2c60a028e6b71e50e2fb79b20bdd7202a8e99d0013d0ec30d10e49e3fe17 |
| vendor-bootctl.img | 555274240 | 735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c |
| boot-a17-early-ufs.img | 61390848 | affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9 |

Two identical builds. Only bin/vendor-overlay.erofs changed among 271
members. The upper tree retained 225 entries, both fstab names share an
inode. The physical vendor retained 3212 entries. Both audits returned
zero unlabeled. Kernel, DTB, command line, modules and guard were retained.

## One bootloader reboot on slot A

Host send + flash 1.784 s. ADB watcher elapsed 26.156 s including its
short pre-reboot lead. Previous runs were 112.235 and 111.750 s.
ro.boottime.init.mount_all.early 80177 -> 3 ms, late 168 -> 181 ms.
PID 1 mountinfo previously had only persist among these four volumes.

    /mnt/vendor/persist   sda2  ext4 ro
    /vendor/firmware_mnt  sde4  vfat ro
    /vendor/dsp           sde9  ext4 ro
    /vendor/bt_firmware   sde5  vfat ro

    boot_progress_ams_ready: 13500
    boot_progress_enable_screen: 14740
    BootControlTB371FC: markBootSuccessful caller=990 slot=0 readback=1

At uptime 29.97 s sys.boot_completed was 1, user 0 RUNNING_UNLOCKED,
boot animation stopped. This bounds completion and does not time a user tap.
Board readback matched the output hash for the exact image length.
AIDL was in hal_bootctl_default. Only sda, sda11, sda15, sdb and sde
reported ro=0. Before and after: 41 sensors, BT ON, wlan0 IPv4, PCM
00-00 and 00-02, audio core default and media services. Camera count
remained zero. No audio or camera functional claim for this run.
The eight TCPM labels persisted. The USB host provided default power,
pump offline. PPS was disabled for this boot after sampling. No wall
charger or mechanical cold-start test.

Local evidence in TB371FC-20261212-POWER-01/boot-control includes
ufs-before-gpt2, ufs-build02.log, ufs-build03.log, ufs-flash.txt,
ufs-early-return, ufs-early-live, ufs-proof1 and ufs-after.
