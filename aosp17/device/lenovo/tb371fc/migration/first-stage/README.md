# Venus01 native first stage for physical vendor SVC03

Rebuild as root on ext4, in an unused directory, with Debian bootimg tools,
kmod, GNU cpio and gzip. The build does not flash anything.

Use the perfetto122 build with its Clang r596125 and pahole 1.22
environment (see aosp17/kernel/cpustats/build-native.sh). Keep the
AOSP bootimg tools and depmod on PATH.

    bash build-ion.sh "$SRC" "$PERFETTO_OUT" /absolute/new/module
    bash build-venus.sh "$SRC" "$PERFETTO_OUT" "$PATCHES" /absolute/new/venus
    bash build.sh /path/to/boot-static01.img /absolute/new/workdir \
        /absolute/new/module/tb371fc_qseecom_compat.ko /absolute/new/venus
    python3 verify.py /path/to/adb

This is a deterministic migration from a pinned input, not yet a clean AOSP
source build. Static01 supplies the original AOSP ELF init, kernel, DTB,
firmware and the other modules. The build checks header v2 replay, module order,
ramdisk contents and partition fit. modules.list defines the load order
explicitly, including the three V4L2 dependency providers. No shell runs
as PID 1. Only the four real first-stage fstab entries are present.
The new archive excludes the recovery-style shell tools, forced read-only
loop, timer, synthetic partition files, overlay module, secondary vendor
image, loop mapping, and diagnostic USB startup.

For this particular 128 GB unit the six physical layout checks moved to
the host. Run verify.py on this booted baseline before subsequent changes
and after boot. It also checks slot success, FRP resolution, user 0,
early mount time and PID 1 mount sources. It does not authorize flashing.
The vendor must already be M2V01 (see ../physical). Roll back boot first
to Static01 with M2V01 still installed. Their pairing was tested before
this transition. Do not restore Thermal01 under the new boot.

## M2B02 hardware evidence, 2026-12-13

* boot.img 40935424 bytes, SHA-256
  e438ab5dc15cfca0673972ca1eab6937b01b5b6629df6c6dddd981d317bc2fc8
  matched boot_a readback and an independent fresh rebuild.
* Vendor SHA-256
  5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d.
  Module ABI audit across 100 first stage + 14 vendor modules found
  zero errors in 6471 checks.
* Boots f29b8ea7-f157-487d-89fa-f27573357003 and
  a06619d9-def3-46f4-9342-18e8bb9128cd. init loaded 100 modules
  in 1833 / 1779 ms. Early mount_all 5 / 2 ms. Both boots reached
  RUNNING_UNLOCKED. First boot observed through uptime 467.38 s.
  Second boot from bootloader reboot to ADB 23.64 s on host, kernel
  uptime 9.21 s at ADB, sys.boot_completed=1 action at 14.206179 s.
* One ro EROFS vendor_a mount. Single ro mounts for persist, modem,
  DSP and Bluetooth. The previous 92 of 97 UFS nodes flagged ro are
  down to sde4, sde5 and sde9, the three read-only firmware partitions.
  No writable override. Slot A successful, retries 6 in bootloader.
  Both subsequent GPT audits agree on primary and backup, valid CRCs
  for sdb and sde, boot_a attribute 0x77. Boot control was automatic.
* Both boots had Wi-Fi IPv4 and 2/2 DNS-name pings, Bluetooth ON,
  41 sensors, thermal HAL ready, USB device mode, eight power labels
  and AOSP cpustatsd running. No acoustic or external supply test.
* Still permissive. Eight legacy restart loops remain. Launcher is
  behind an Android system warning. Host VINTF comparison rejects
  vendor SEPolicy 30.0 against the framework matrix. No policy
  override. Cold power-on and full system acceptance remain open.

## RTC01, PM8150 RTC probe, 2026-12-13

Revision 10885bdb3 produces RTC01. For M2B02 without RTC use
the complete b553ae336 source directory. Input Static01 and M2V01
vendor are unchanged. The resource matches arch/arm64/boot/dts/qcom/
pm8150.dtsi and 401970773 hardware/tb371fc/patches/12-board.patch.
Deleting the added node reproduces the original DTB exactly. There is
no allow-set-time, UEFI or NVMEM offset configuration. The packaged
rtc-pm8xxx.ko has build ID 9190ce68336d710901a555128e8e57beec409ad1.
The other 100 modules and firmware are byte identical. 115 modules,
6502 symbol checks, 0 errors.

Two builds and the exact 40935424-byte boot_a readback agreed on
1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5.
Boot 488ddec7-d828-4add-b3a7-4ab13e0b22c2 reached ADB in 23.89 s
from fastboot reboot. wm_boot_animation_done at uptime 13.891 s was
read back by event tag. The live message-regex waiter timed out.
User 0 unlocked, slot A marked successful, primary and backup CRCs
verified on both parent disks, 4 ms early mounts, sensor count 41,
Bluetooth ON, Wi-Fi IPv4, USB UFP, pump offline, Thermal HAL ready.

The previous missing /dev/rtc0 and repeated time_daemon exit 234
are resolved for this boot. The new rtc_device node has hctosys=1.
PID 761 was unchanged from uptime 19.95 to 122.33, and since_epoch
advanced from 3660634 to 3660736. This proves a ticking counter only.
Raw RTC date 1970-02-12, then Android used the build-date lower
bound before network time at 31.270 s. Offline UTC retention,
alarm wake and cold boot are open. No change to time services or
system policy. Seven unrelated services still restart. The on-device
VintfObject log confirms SEPolicy 30.0 fails the framework matrix.
Rollback to the previous M2B02 boot while retaining M2V01 vendor.

## ION01, 2026-12-13

RTC01 loaded the module from boot (3ed9b1ae19bd69fd747f0496d248709ce62f5c67).
The physical vendor copy already had the heap filter but was never selected.
Use the repository source matching the 27/19 guard from 063c1cb and b8ad652c.
The filter requires a mask containing at least one of these bits. The new
module's .text matches the SVC03 copy, SHA-256
91c62cd19d63b2fc3d852d4b1d657fd30473740086a8175de9906e26588997cf.
No change to kernel, DTB, options, load order, firmware or other 100 modules.

Two independent packs and the exact 40935424-byte boot_a readback matched
f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493.
The deployed kernel and SVC03 vendor module set passed 6502 CRC checks.
First stage loaded the driver at 3.696 s. The running module's sysfs
.note.gnu.build-id payload was 301ca2fd5cd90b3358d332f903f7bf9d07f6987f.
On this build only, the standalone root probe compiled with NDK r30 passed.

    aarch64-linux-android36-clang -std=c11 -D_GNU_SOURCE -Wall -Wextra -Werror -O2 \
        -I"$ANDROID_BUILD_TOP/system/memory/libion/kernel-headers" heap-check.c -o heap-check
    generic ION heaps=0, system ION=ENODEV, dma_heap/system=4096 OK

The probe never requests secure heaps. Neither secure clients nor video
decoding are covered. /dev/ion still has the generic device label and
access denials in permissive mode. Track policy separately before enforcing.

Host reboot to ADB 23.672 s, wm_boot_animation_done at uptime 13.485 s,
mount_all.early 4 ms, user 0 unlocked, A marked successful, sdb and sde
primary and backup GPT CRCs valid. This is a warm reboot. SVC03 stays
unchanged. Rollback is the RTC01 boot built at 10885bdb3 with SVC03.

## Venus01, 2026-12-13

Extract the four 0017/0018/0020/0021 patches under patches/ack-61865
from 4019707736ea0c38e976afc4776bd7fda6ca2275. Supply that directory as
PATCHES. The pinned 12/7 sources already contain 0012. build-venus.sh
checks the patch files and the resulting hfi.c and vdec.c Git blob IDs
against the integrated 07-venus.patch. It builds on ext4 outside the
source tree. These two modules have the external build flag (O).
For a full source build, apply that same sequence in the kernel tree.

Only venus-core.ko and venus-dec.ko changed in the 228-entry boot archive.
Two module builds, two image builds and the exact 40935424-byte readback
matched. Boot SHA-256 a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240.
The 115 deployed modules passed 6503 symbol checks. SVC03 is unchanged.
Fastboot reboot to ADB 24.109 s, wm_boot_animation_done 13.725 s,
sys.boot_completed action 13.860 s, user 0 unlocked, A successful,
early mounts 4 ms. Rollback boot is ION01 at 664414567 paired with SVC03.

Build venus-session.c with aarch64-linux-android36-clang -std=c11 -Wall
-Wextra -Werror -O2. Only run on the fixed driver after verifying the live
sysfs module build IDs against the freshly built pair. The tested IDs were
1672ec1ec6a1b7899f91448731e125aa392e2fac (core) and
14b6ae12a0f127edc2fb7d1bf6fb2d6f625a6edb (dec). On the tablet the test
obtained four DMA-BUF output slots and closed without attaching buffers
in 24/24 sessions, alternating AVC and HEVC at 1920x1080 and 3840x2160.
The decoder returned to zero users and runtime PM suspended. No HFI error
was seen in that window. Both ION01 and Venus01 have two early ICC
debugfs warnings before the module loads. Only the software C2 store
is registered. Frame decoding, crop, seek and Surface output remain untested.

## Verify the installed firmware inputs (Venus01 and C208)

Use trusted local read-only inputs and Python 3.11 or newer on Linux.
Run from the board directory. Pass the ramdisk root containing lib/firmware
and the physical vendor root containing lib64. The default only verifies.

    python3 -B tools/extract-inputs.py "$ramdisk" "$vendor"

To extract the pinned subset from your own device images, use a private
destination outside all checkouts. Its parent must already exist. Use a
single writer. The output appears only after its files pass verification.

    umask 077
    python3 -B tools/extract-inputs.py "$ramdisk" "$vendor" --output "$private/inputs"
    python3 -B tools/extract-inputs.py "$private/inputs/ramdisk" "$private/inputs/vendor"

The two manifests are migration/first-stage/firmware.sha256 and
proprietary-files.txt. Review digest changes and inventory counts in
tools/extract-inputs.py together when updating either baseline.
The first manifest covers the 55 retained files under lib/firmware, including
regulatory.db and its signature and both Venus paths. The second retains
124 vendor pins. The C208 sensor sub-HAL directly needs the QTI mapper
1.1 and 3.0 interface libraries. Retain these for sensor linking only.
They provide no display service or new VINTF instance. Extract privately
from the owner’s C208 image (SHA-256
`2b031db477c4e237a86e7bcb49205fbae23bcf1e48ab588729c41011a0ee9d80`).
Redistribution rights for these vendor binaries are unverified.
The board now builds Boot Control from source. The former two Boot Control
libraries are excluded. Of the old pins, 40
were only present in the ramdisk. The two obsolete camera wrapper inputs
remain documented in migration/boot-media.tsv for historical comparisons.
Do not install either wrapper as part of vendor extraction.

These are input checks only. Use separate image SHA-256 readback and
module ABI verification before deployment. No redistribution rights are
implied for firmware, calibration data or vendor binaries.
