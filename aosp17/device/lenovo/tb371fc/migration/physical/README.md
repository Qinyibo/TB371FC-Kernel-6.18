# TB371FC physical vendor

This is a deterministic migration of two pinned EROFS inputs. It is not a
from-source build of proprietary components. Use the AOSP host tools on an
ext4 filesystem with loop mount support. From this directory run

    bash pack-native.sh /path/to/vendor-thermal01.img /path/to/updated.erofs \
        ../../../../../kernel/audio/m1/audit-labels.py /absolute/new/workdir \
        /aosp/out/target/product/tb371fc/vendor/bin/vndservicemanager \
        /absolute/venus-stage /absolute/rear-build/modules \
        /aosp/prebuilts/vndk/v34/arm64/arch-arm64-armv8-a/shared/vndk-core/libcrypto.so \
        /absolute/power-stage

Prepare the last two arguments using ../../venus/stage.py and
../../camera/build-rear.sh, respectively. The latter receives the ACK
source, the kernel object directory and a fresh rear-build directory.
The build retires two stale lists covering 44 absent Linux 4.19 modules.
The pinned camera input manifest belongs to the source tree.

The second argument is the vendor-overlay.erofs file extracted from the
Static01 boot ramdisk. It supplies individual files during the build only.
Read-only input mounts are released on exit. board.patch uses zero context
against a SHA-256 pinned base. A changed base needs a reviewed rebase.
retired.txt is exhaustive for deleted files. The former 25-file manifest
remains historical. FUSE moves to lib/modules. Audio uses the existing
firstcard and TFA drivers. Camera bring-up payloads stay in the source
archive pending M4. Do not reinstall the script or its property spoofing.

On the test tablet the charger pump is held off via its module parameter.
PM8150B and the gauge remain in use. PD and physical high power tests are
pending. The former HIDL display stack's feature enabler and old 4.19
loaders are excluded. The QTI diagnostic group already owns GID 2901.
The sensor registry is copied to RAM in an existing sensor init domain.
The full vendor verifier still rejects proprietary HIDL entries outside
the AOSP host table, including IPostProcService. Every changed init file
is checked separately and the complete vendor VINTF manifest is merged.
Permissive results do not prove enforcing compatibility.

## M2V01 transition test

- 556978176 bytes, SHA-256 5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d.
- Exact vendor_a readback on slot A. 3124 entries, 0 unlabeled.
- Static01 boot still has the old overlay. First ADB 25.6 s from recovery
  reboot request. Boot complete and user unlocked observed by 18.61 s
  kernel uptime. Early mount_all 5 ms, 41 sensors, BT ON, Wi-Fi connected,
  DNS ping 2/2, native mmd_setup exited 0 and zram0 has 4194300 KiB swap.
- Both GPT copies match on sdb and sde, 22 slot pairs checked. Boot A
  attribute byte 0x77. Successful via bootctl. No manual slot marking.
- Eight restarting services at 144 s including the legacy upper qseecomd.
  C2, recording, fingerprint and physical listening are not certified here.
  Do not treat the transition as acceptance of the overlay-free boot.

## SVC01, Android feature truthfulness

Commit ea40f36e7 builds SVC01. Rebuild the previous M2V01 from 40915296f.
With the real Goodix prerequisites missing, do not advertise an Android
fingerprint sensor. SystemServer checks FEATURE_FINGERPRINT before
starting its provider. On this build vendor.fps_hal is disabled with
no startup trigger and qseecomd cannot resolve libandroidicu.so via
the legacy libxml2. Supplying a framework feature without a provider
caused a continuous retry loop. No HAL, VINTF, driver, security policy,
user data, authentication state or enrollment was changed.

Only etc/permissions/android.hardware.fingerprint.xml was omitted.
The merged manifest remained identical. Compare metadata, labels and
payload digests against M2V01. The output was 556978176 bytes, SHA-256
4fc63097190c886b99aa5bac27b5099c81ba9bfe5fe5bfd6bfdf6a1663018b5f.
Exact TWRP vendor_a readback matched. 3123 entries, 0 unlabeled.
Boot RTC01 unchanged. To restore the old declaration use M2V01.

Before, 20415 IBiometricsFingerprint requests occupied 20629 kernel
log lines covering uptime 25.734 to 34.671 s. At 258 s the same boot
still showed 96.1% CPU for hwservicemanager in a top sample.
On boot 369afc90-ddf6-4c34-8ebb-c9e791e9ff26, kernel boot_completed
action at 13.538504 s, ADB 23.75 s after recovery reboot. Early mounts
2 ms. User 0 unlocked, GPT copies and CRCs agreed, slot A successful,
Bluetooth ON, Wi-Fi IPv4 and DNS ping 2/2, thermal HAL ready, 41 sensors.
At uptime 125.51 s the kernel buffer had zero standard fingerprint
requests. PID 345 used 16 ticks at 100 Hz over 108.08 s starting at
uptime 17.43, about 0.15% of a core. The proprietary extended interface
still had two requests. Seven unrelated services still restart and
wfdhdcp retries remain. The SEPolicy VINTF warning is still present.

Fingerprint remains unavailable. Re-enable this feature only together
with a working hardware provider after real QSEE listener and key service
integration and an end-to-end enrollment and reboot test. Do not use
the absence of the framework sensor as biometric acceptance.

## SVC02, retire unavailable optional legacy providers

Rebuild SVC01 from ea40f36e7. Its pack-native.sh inputs produce
555421696 bytes, SHA-256
81b0b4b2e405600ec1ca423bfe0c868a8800fd9a3168d332dfb71d0ea0db68f9.
A repeat build matched byte for byte. TWRP readback matched, 3113
entries, 0 unlabeled. Source delta in retired.txt and board.patch.

* HIDL CAS 1.2 (32 bit) lacks cas@1.1. No TV/tuner feature.
* QTI Neural Networks 1.3 (64 bit) lacks neuralnetworks@1.0.
  The old rc also targets a missing stune directory.
* Dolby DMS (64 bit) requires unavailable ICU through the old libxml2.
  The active A17 AIDL effects factory uses audio_effects_config.xml
  without DAP. No Dolby modules were mapped by either audio HAL or
  audioserver. Legacy audio_effects.xml is not the AIDL config.
* Removed those three service executables, rc and HAL fragments.
  The obsolete 32-bit WFD service lacks libminijail and has no init
  entry. Removed the orphan executable and just the wfdhdcp factory
  declarations from the main manifest. No new libraries or policy.
  No substitute providers. No claim of NN acceleration, CAS, Dolby
  processing, protected casting or Widevine playback.

RTC01 boot dff3c09e-ee0b-462b-9348-f8f4a21ede6c. ADB 24.094 s from
recovery reboot, animation done at 13.781 s kernel uptime, boot_completed
action at 13.885179 s, early mounts 3 ms. Slot A success, GPT CRCs match,
user 0 unlocked. Wi-Fi IPv4 and ping 2/2, 41 sensors, Bluetooth ON,
thermal HAL ready, AIDL default audio module, effect factory, MIXER
and ClearKey registered. No human listening test. At 86.10 s zero
standard fingerprint and wfdhdcp requests. Seven services restarting
became four. The remaining retries now expose Widevine CBS_init,
camera provider 2.4, capabilityconfigstore ICU and vndservicemanager
BpBinder errors. Do not equate removal of the WFD request with a
working DRM stack. The VINTF SEPolicy mismatch remains separate.

## SVC03, AOSP vendor Binder manager and per-process library selection

Rebuild the previous SVC02 from f0f976cde. In the A17 QPR2 build tree
with the generated tb371fc graph, frameworks/native revision
593e3052380a5890d9c5fcefcda1e7275f6a2c01, run

    prebuilts/build-tools/linux-x86/bin/ninja -j4 -f out/combined-tb371fc.ninja \
        out/target/product/tb371fc/vendor/bin/vndservicemanager \
        out/target/product/tb371fc/vendor/bin/vndservice

Only the first binary is installed. Source remained unchanged. The
previous manager imported BpBinder::handle(), absent from both sets
of libraries. Its 103184-byte replacement hash is checked at packaging.
Keep the product's core service scope. Use ServiceCapacityLow and the
kmsg descriptor, without adding group restart actions. Both this manager
and the existing capability store now use the existing a17-hals directory
in their own processes. The default XML library depended on unavailable
libandroidicu. No global library change. All other files, module bytes,
file modes, owners, labels and merged VINTF declarations were preserved.

Two clean packs and exact TWRP readback matched 555429888 bytes,
SHA-256 86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944,
3113 entries, zero unlabeled. Boot 2c8d99a3-e916-4850-b45e-f058f29243ae
on RTC01. Recovery reboot to ADB 24.015 s, early mounts 3 ms,
boot_completed at uptime 13.762672 s. User 0 unlocked. GPT copies and
CRCs agreed on both parent disks. Slot A marked successful. Bluetooth ON,
41 sensors, thermal HAL ready, Wi-Fi IPv4 and DNS ping 2/2.

PID 337 on /dev/vndbinder used a17-hals/libbinder.so and owned node 1.
The AOSP vndservice probe in tmpfs with the same library path reported
manager: [android.os.IServiceManager]. The old vendor CLI still fails on
Parcel::print. Do not use its failure as a manager test. PID 618 mapped
a17-hals/libxml2.so and lshal reported ICapabilityConfigStore/default.
Both services remained in their original processes through 76 s.

Enforcing is not validated. Permissive AVCs include manager kmsg write
and capability store debug property read. Camera and Widevine still
restart. Restoring SVC02 reverts these three changes.

## C207 provider dependency

Use the AOSP arm64 VNDK snapshot from platform/prebuilts/vndk/v34
at 5eee09243b35562f09ecc9e38f7c3b297c6eac47. Verify its file digest
with the packer. No library from this directory is redistributed here.
The stock 64-bit libwvhidl.so imports CBS_init as a function. The system's
current BoringSSL headers define it inline. The captured linker list
contained 25 ELF files. Matching global imports with llvm-readelf, including
IFUNC and symbol versions, left only CBS_init missing in the vendor objects.
The snapshot exports it. Scope this dependency to the existing 1.3 provider.
Keep the global crypto provider and the software security stack unchanged.
Review the pinned library separately for maintenance before distribution.
Retire the private copy with the old provider.

On C206 a 1617 s sample contained 1601 Widevine linker errors and
eight long WidevineProvisioner partial locks. On C207, lshal listed the
1.0 through 1.3 factories under one PID. The process mapped only
/vendor/lib64/widevine/libcrypto.so for libcrypto. At 123 s, Android
reported no wake locks with the screen off. The USB controller was still
active, and suspend success remained zero. Protected playback, provisioning
and USB-disconnected suspend are unverified. Camera provider still restarts.

The changed RC, a directory and one library are the entire delta from C206.
Both builds and the exact 563920896-byte device readback yielded SHA-256
9551d4a7b6252e73447d78ace9a3cd759dcd2a661cc6ecae674ba224de8fbb45.

## C208 board Power V7

The ninth argument holds the two basename entries in ../../power/inputs.sha256.
Use the vendor arm64 stripped intermediate and the matching shared library
from the build in ../../power/INTEGRATION.md. The physical migration keeps
the existing private A17 HAL library path in this service only. It removes
both old binaries, the example service RC, both old executable label patterns
and the old VINTF fragment. There is one replacement IPower/default.
