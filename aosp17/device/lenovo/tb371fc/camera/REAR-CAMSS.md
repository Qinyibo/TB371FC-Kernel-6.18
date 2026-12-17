# TB371FC rear CAMSS on AOSP 17 QPR2

## Scope

A live driver test on 2026-12-13, with no changes to installed partitions.
The C205 image does **not** load this stack on its own. No front sensor
was declared in the running DT. No pixels were mapped, saved or inspected.

| Input | SHA-256 |
|---|---|
| Venus01 boot | a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240 |
| C205 vendor | 53645e3d02cf64ff04dd301c52e717d2974396503ea163757b4b1e35ad25533a |
| dtbo_a | c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372 |
| boot kernel payload, identical to ACK Image.gz | 94228c425da66e115aa574f53c5ed547263c81e5e5f258aeb722852f343ba1e1 |
| installed camera.qcom.so, not reached | 28e8d1ba2a7e1f769b6d315118f08ff3a12c6c7526569aeba9bbb040ed24257f |
| installed s5k4h7.ko | 2b2b43d336679f0765304aa3a083509b90ed7612ea12a472af088bffaf3222df |

The four additional modules came from the matching unstripped kernel build.
The full 119-module MODVERSIONS check had zero errors. The sensor driver was
already present under /vendor/lib/modules. RAM-only module digests:

~~~
0a4c167448fa155631a5f28262c3b09f45058bdc73d941e136f5b443ec4bd8dc  camcc-sm8250.ko
c43ffbb14fd6be56bae0dfd48796ad46af32a99fb7687b316b12c4ed89d59c76  i2c-qcom-cci.ko
6ed114f9f87d499b8e69db48848d71c041e81eaf6d2d194ab372c768e85b4c50  qcom-camss.ko
3c915dec3ae133696f9991f1ddfa294d6d1a1456046ac35971ddaf043bc8d001  videobuf2-dma-sg.ko
~~~

## Reproduction

Build tools/camera/tb371fc-rear-raw-probe.c with the NDK r574158c compiler
using aarch64-linux-android36-clang -O2 -Wall -Werror. After validating the
image and module inputs, load camcc-sm8250, i2c-qcom-cci and s5k4h7 in
sequence. Confirm the rear sensor bound at CCI0 address 0x10 before loading
videobuf2-dma-sg and qcom-camss. Enumerate the media graph using the probe
with /dev/media0 alone, then supply msm_vfe0_video0 as the second argument.
Do not assume /dev/video0 is a camera. On this build it is the Venus decoder.

~~~
route s5k4h7 20-0010:0 -> msm_csiphy0:0
route msm_csiphy0:1 -> msm_csid0:0
route msm_csid0:1 -> msm_vfe0_rdi0:0
route msm_vfe0_rdi0:1 -> msm_vfe0_video0:0
frame 0 bytes=9987840
frame 1 bytes=9987840
frame 2 bytes=9987840
REAR_3_RAW10_FRAMES_OK 3264x2448
~~~

Both sensor and CAMSS runtime power returned to suspended. The kernel
taint value stayed at 4608. The result covers frame completion and size
(4080 bytes per row), not image quality or application access.

Android still reports zero cameras. The old QTI provider exits before
registration because its camera.provider@2.4 shared interface is absent.
Bringing up hardware alone does not resolve that dependency. Keep the A17
provider integration, permanent module installation, front DT and AF,
and preview/recording as separate checks.

## C206 persistent kernel path

C206 keeps the Venus01 boot payload and DT. Native vendor init loads
the same four platform drivers and the source-built sensor module.
No manual insmod, overlay, test modules or provider changes are required
for this kernel test. The Android provider blocker above still applies.

From the repository root, with r596125 Clang/LLVM and pahole v1.22:

    camera=aosp17/device/lenovo/tb371fc/camera
    bash "$camera/build-rear.sh" "$ACK_SOURCE" "$ACK_OBJECTS" "$NEW_BUILD"
    (cd "$NEW_BUILD/modules" && sha256sum -c "$CAMERA_MANIFEST")

Set CAMERA_MANIFEST to the absolute path of camera/modules.sha256.
Pass "$NEW_BUILD/modules" as the final argument to the physical vendor
packer. The exact ACK Image.gz, config and Module.symvers are pinned.
The four platform drivers are taken from that kernel build. The fifth
driver is rebuilt from tools/camera/kernel/s5k4h7 with -Werror.
Its executable .text matched the previous object. The build IDs differ.
Use the manifest for the stripped files. The earlier checksums above
apply only to the unstripped RAM experiment.

The two independent builds yielded identical five-module sets.
The two EROFS packs matched byte for byte. The device read back 563068928
bytes, SHA-256
610aca952ab127d3611e890abe76e46ecbbccabb123e29cdc069258021f429a1.
All 119 module ABI checks passed and all 3188 vendor entries had labels.
The two removed text files listed 44 absent Linux 4.19.231 modules;
neither list described the deployed 6.18.65 set.

After reboot, /dev/video0 still belonged to Venus. The rear route was
S5K4H7 -> CSIPHY0 -> CSID0 -> VFE0 RDI0 -> VFE0 video0. The three
3264x2448 frames carried 9987840 bytes each. Both CAMSS and sensor returned
to runtime suspend. Android init processed sys.boot_completed=1 at
13.723 seconds of kernel time. This is not a wall-clock power-on time.

## VT clock correction after C208

For the exact C206/C208 sensor and module pins use commit 70d7f4f90.
The current manifest targets the 272 MHz array clock. Only the S5K4H7
module changed. No link frequency or mode registers changed. The RDI0
clock requirement including the CAMSS 5% margin stays below the first
350 MHz VFE0 step in either case. See rear/README.md for measurements.

On C208 a temporary test in RAM identified the new module by the hash
of its .note.gnu.build-id. The running vendor partition was unchanged.
Removing the old sensor **after** CAMSS caused a clock warning in
device_release_driver_internal -> rpm_resume -> s5k4h7_power_on:
"cam_cc_mclk0_clk status stuck at 'off'". The first media node check also
preceded uevent device creation. Do not cycle these live drivers to deploy
a fix. Test the new package through normal init at the next validated boot.
The warning was observed before loading the new sensor, not during capture.
No claim of clean hot removal or cold-boot verification.
