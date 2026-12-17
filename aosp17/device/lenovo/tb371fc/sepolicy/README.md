# TB371FC vendor policy for Android 17 QPR2

Use the matching QPR2 tree with the device sources installed, including
the pinned libperfmgr project described in ../power/INTEGRATION.md. In
a private checkout with its own relative out directory run, in order:

    export OUT_DIR=out
    source build/envsetup.sh
    lunch tb371fc trunk_staging userdebug
    m -j4 nothing
    bash device/lenovo/tb371fc/tools/check-policy.sh

Regenerate the graph after changing product settings or adding inputs.
Use one build process at a time. BoardConfig declares the physical EROFS
vendor image. Without it, system/sepolicy/build/soong/build_files.go
omits both platform vendor policy and BOARD_VENDOR_SEPOLICY_DIRS for this
product. The vendor CIL target can succeed with one newline.

The check builds the real vendor policy with the platform, mappings,
neverallows and vendor file-context tests. It verifies the installed
files, tests each board expression with checkfc, checks the sysfs
labels and scoped Power and Lights grants, and lists permissive domains.
The userdebug build permits only the AOSP su domain to be permissive.

The AOSP vendor policy owns btlinux, Wi-Fi AIDL and sensors multihal.
The audio executable inside com.android.hardware.audio uses APEX labels.
The vendor expression only applies to a vendor copy. The two ION ioctls
come from tb_ion_ioctl at b8ad652c. Maintain the driver heap constraints.

## Device gate

    python3 device/lenovo/tb371fc/tools/check-live-genfs.py SERIAL

This read-only gate resolves each physical path and compares its label
during one completed boot. C208 still has the older policy. It matched
30 supply nodes and failed on CPU policies 0/4/7, the GPU minimum and
backlight brightness. Its active Lights and Wi-Fi executables still
have legacy filenames. Their runtime paths must be checked at migration.

Do not transplant the compiled output onto C208. The current stock-derived
vendor has additional QTI types, contexts, rules and an older platform
contract. Reconcile every retained service, firmware and device node
against the actual system policy before an enforcing boot. Keep FCM
and SELinux policy version checks separate. No GLOBAL permissive setting
or unscoped sysfs access is required for this build test.

## Physical image gate

From the build root, mount the candidate vendor EROFS read-only on a
private host mount point. Run with an account that can read its xattrs.

    python3 device/lenovo/tb371fc/tools/check-image-contexts.py \
        "$MOUNT" out/target/product/tb371fc/vendor/etc/selinux/precompiled_sepolicy \
        --checkfc out/host/linux-x86/bin/checkfc

This checks type compatibility on existing files, including symlinks.
It does not test relabeling, allow rules, mounted sub-filesystems, APEX
contents or the actual policy loaded by Android. C208 has 3191 entries
and 120 distinct contexts. Its own compiled policy accepted them all.
The first QPR2 board policy lacked 84 types used by 222 entries.

The dedicated QS container rule follows an actual C208 firmware_load
denial from vendor_init. It must take precedence over the directory rule
at image creation. The YC container is not covered by that permission.
After defining the firmware types, 83 old types used by 110 entries
remain undefined. Do not flash. Independently check the firmware_file
and bt_firmware_file VFAT contexts from fstab and adsprpcd_file on the
mounted DSP volume before any transition. Do not import obsolete QTI
types or domains just to pass the existence check.
