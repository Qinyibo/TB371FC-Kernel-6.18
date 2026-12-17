# Power V7 handoff

Use android.hardware.power-service.tb371fc and the powerhint.json prebuilt
from device.mk. Drop RC19h bin/hw/android.hardware.power-service.example,
etc/init/android.hardware.power-service.rc and etc/vintf/manifest/power.xml
from extraction. The service owns the sole IPower/default V7 declaration.
Do not install the retired QTI perf service.

## Source and build

Use the Google Pixel library only. The AOSP 17 QPR2 checkout used for
C207 did not contain this project. In a clean source tree whose
hardware/google/pixel path is unoccupied, set BOARD to the absolute board
directory, PIXEL to a local clone of
https://android.googlesource.com/platform/hardware/google/pixel and run
from the Android root in Bash:

    set -e -o pipefail
    rev=8612656e216075f79a1efa3bb9be6b6943d6e8cc
    lib=power-libperfmgr/libperfmgr
    test "$(git -C "$PIXEL" rev-parse "$rev:$lib")" = 80f4ce58c5b1a369d53d9d8c3aceaaee3925b030
    mkdir hardware/google/pixel
    git -c core.autocrlf=false -C "$PIXEL" archive "$rev" "$lib" | tar -xf - -C hardware/google/pixel
    (cd hardware/google/pixel && patch --batch --forward --fuzz=0 -p1 < "$BOARD/power/libperfmgr-functional.patch")
    export OUT_DIR=out
    source build/envsetup.sh
    lunch tb371fc trunk_staging userdebug
    m -j4 nothing
    mod=android.hardware.power-service.tb371fc
    prebuilts/build-tools/linux-x86/bin/ninja -j4 -f out/combined-tb371fc.ninja \
        "out/soong/.intermediates/device/lenovo/tb371fc/power/$mod/android_vendor_arm64_armv8-a/$mod"

The two headers use std::function directly. Include functional explicitly
for the A17 libc++ toolchain. HintManager owns the object returned by
GetFromJSON. The single-threaded client never reloads it. Do not wrap the
returned raw pointer in a second owner.

Tested with a fresh, isolated relative out directory on the local device
tree (SDK 37, CP4A.261205.010). A separate build of both modules in empty
object directories produced identical outputs. The product graph included
existing local device files. This is a module build, not a ROM rebuild.
An absolute OUT_DIR outside the AOSP tree broke path validation for the
platform_testing metric tests. The empty release_config_map.mk is correct
at build/release 1dd4bb079b8d31788dded6bb16758b868944e225. A17 reads the
textproto file instead.

## Bounded hints

LAUNCH, INTERACTION and DISPLAY_UPDATE_IMMINENT retain their 600, 80
and 14 ms defaults. An explicit boost is capped at 150 ms. Noninteractive
mode cancels votes. There is no frequency ceiling or fixed performance vote.

The Power V7 implementation accepts duration reports over Binder and
per-process synchronized FMQ. A missed CPU budget or CPU_LOAD_UP requests
a 14 ms minimum of 1,171,200 kHz on the shared policy for CPUs 4 through 6.
A GPU-dominated sample does not trigger a CPU request. The newest sample
in a batch decides. Session pause, close, thread replacement, efficiency
mode and screen-off clear the corresponding request. The frame budget
reference is 1 s / 144. This controls a shared frequency floor. It does
not change thread affinities, per-thread clamps, thermal limits or GPU
clocks. Headroom and composition reporting remain unsupported.

## Read-only validation

From the board directory on a wired test host, run both checks on the
same boot image. The DTB by itself cannot prove the cpufreq speed bin.

    python3 tools/check-power.py "$BOOT_DTB"
    python3 tools/check-power-live.py --serial "$ANDROID_SERIAL"

## C208 on Venus01

Boot DTB SHA-256
de030436163b669fc1e4854980c1396d99d38e589114ac63759752caac4bedd4.
All 4 nodes, 3 hints and 8 votes matched the running speed bin.
The AIDL service ran as system in hal_power_default. Launching Settings
with am start -W -a android.settings.SETTINGS showed these floors in
policy0/4/7 kHz and devfreq Hz. The first column is uptime in seconds.
Sequential reads may span transitions.

    25.70 300000 710400 844800 305000000
    25.75 1171200 1766400 1862400 490000000
    26.35 300000 710400 844800 305000000
    26.85 300000 1171200 844800 305000000
    26.93 300000 710400 844800 305000000

A hot return to the same Settings task released the launch hint early.
GPU floors also briefly reached 610 and 670 MHz outside this profile.
Do not attribute those peaks to the HAL. The sampled ceilings remained
1804800, 2419200, 2841600 and 670000000. No speedup is inferred.

The migrated C208 policy is permissive. GPU min_freq still has the generic
sysfs type and CPU floors use sysfs_devices_system_cpu. The log shows
denials from NodeLooperThread. The board genfscon declarations require
a vendor policy rebuild and enforcing retest. Keep write access scoped to
the four floors. Do not grant writes to generic sysfs.
