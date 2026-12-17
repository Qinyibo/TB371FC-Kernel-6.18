# Rear Camera3 diagnostic for TB371FC

This candidate targets only the verified S5K4H7 rear camera. Rear kernel
RAW10 delivery was verified separately. Do not advertise front camera,
flash, autofocus, production image quality, or cold-boot persistence yet.

Build with the GPL-2.0 Elish reference checkout at
4197f3f5f66ba486a5c8b65913c65fd582dddd01 from
https://github.com/Lw5959/xiaomi-elish-linux-6.18. Place its untouched LICENSE
and src tree in elish-reference in an isolated working directory. Place
adapt-reference.py and mapper_bridge.cpp in tb371fc-work. Invoke
python3 tb371fc-work/adapt-reference.py from the working directory.
Expected reference source hash:
804eef82310ad26672ecd617d6acb8092766b1a7fafe3431b2d0bfe7a0624ea0.

Use Android 16 official IMapper.h and native_handle.h under
tb371fc-work/include, target VNDK 30 libcamera_metadata.so and libcutils.so,
NDK r26d Android arm64 clang++, API 34, C++20, shared/PIE and camera.qcom.so
soname. Do not add target VNDK libraries, signing material, or images to Git.

Synthetic YUV and JPEG BLOB allocator tests passed on the target minigbm
stable C mapper. The primary provider trace showed camera.qcom.so is not
chosen without an explicit ro.hardware.camera override.
The disposable Camera2 app only checks frame count and in-memory JPEG markers.

## Native registration checkpoint

On the 6.18 trial boot, CameraService registered one rear device (legacy/0
provider v2.5) once the load target and static metadata preparation were fixed.
Aperture and the disposable Camera2 activity both connected to device 0;
Aperture's CameraService dump showed metadata for a received frame and no
camera error traces. That alone is not a successful preview or JPEG test.
The last confirmed boot baseline remains the approved four-speaker image.

Verified with a diagnostics-only HAL on target: Aperture gave the provider a
valid Android 16 minigbm handle, 1600x1200 linear NV12, 2 planes, and the
Camera2 test gave a 640x480 linear NV12 handle with the same ABI. No preview
buffers completed. Both failed the actual DMA allocation/plane bounds check,
not camera enumeration or pixel format matching. Synthetic process-local
allocations of explicit YUV and JPEG BLOB still pass. The next variant
measures DMA-BUF length through lseek when fstat is insufficient, while keeping
the 64 MiB cap, valid native handle checks and DMA sync requirements.

The DMA-BUF length check on the camera provider's first NV12 plane still
rejected the descriptor: expected end 1996736, advertised plane 2023424,
fstat size 0, SEEK_END unsupported (ESPIPE). Camera provider fd listing
showed no live DMA-BUF before rollback. The original HIDL camera device
3.2 and 3.5 implementations export the same HandleImporter import/free
symbols as the GPL reference shim; isolate that bridge in one temporary
provider process before changing any persistent integration.

A bounded alternate legacy provider startup with preloaded compatibility
symbols registered one rear device and launched Aperture, but did not deliver
verified preview output. The camera service was transiently unavailable;
the Camera2 test could not launch its activity. The temporary APK was removed.
The RAM bind mount was busy during cleanup, so the host used the guarded
boot_a rollback. Do not persist this preload configuration. The next clean
experiment is to trace graphics handle FD types at the actual HIDL boundary
without another blind boot or use a provider with Android 16 Mapper v5
import at its normal buffer ownership boundary.

## Third-party acceptance (2026-12-06)

The independent Camera2 stability client installs and launches on the known-good
baseline and correctly returns NO_BACK_CAMERA. It is removed on exit. Acceptance
requires at least 180 valid monotonically timestamped YUV frames, three JPEGs
validated in memory, three opens/releases, and a background-to-foreground
cycle. Test APK com.tb371fc.camerastability; no images are saved.

Ordinary Binder FD and complete AHardwareBuffer parcel tests passed on-device
for YUV, implementation-defined preview and JPEG BLOB. Selective minigbm
import retained and cleaned 3/3 clones without invalidating originals. Native
qualification is still blocked: preserving the real stock UID/GID and SELinux
domain did not make the preload provider reliable. It registered one rear
camera, but Aperture did not deliver verified frames and the third-party
activity could not launch in the trial even though package installation
succeeded. This is not a passing third-party result. Do not persist the
manual provider configuration or infer stability across other apps.

## Capture buffer trace

The original init-managed provider is used for the FD test. The diagnostic HAL
does not change buffer ownership, stream negotiation or mapping checks. It
records up to 30 entry and 30 worker observations with handle pointer, fd,
stat size, inode and fd type. No pixel data is logged.

Link the diagnostic library with -static-libstdc++ to match the working
camera module dependency set. The variant linked with a dynamic NDK
libc++_shared did not register a camera. The corrected build independently
loaded on the four-speaker baseline (HMI API 0x204; zero cameras expected).
Preserve the guard and rollback and do not use the dynamic variant again.

Real Aperture session: four request-entry handles expose valid minigbm
DMA-BUFs (3047424 bytes). The handle pointer is reused; by the first worker
callback fd 10 points to /dev/v4l-subdev24 and fds 11/12 are invalid with
EBADF. Later cached requests already have bad fds at entry. Keep the
duplication at HandleImporter before binder returns, not a per-frame clone
with an unreliable incoming handle. Keep the worker's DMA-BUF checks.

The init-managed fix uses the normal vendor camera provider identity. Its
temporary local executable copy gains exactly one first DT_NEEDED on
/vendor/lib64/hw/camera.qcom.so, with no source code changes to the original
provider. The camera HAL exports only the scoped CROS import/free bridge;
the compiler archives are hidden. Do not redistribute Lenovo/QTI binaries.
The test mounts live copies in RAM and automatically restores boot_a.

## Verified with the init-managed provider

Camera2 passed on the real tablet with camera-init-import.qcom.so
SHA-256 7e06775e7f7522cde24ee5c4a7d6ee432d9065d69569ceccddc2e680d43e4a49:
three open/release cycles (45 + 90 + 45 real 640x480 YUV frames), three
1280x960 JPEG results checked in memory, and a background/foreground
round trip. System server, SurfaceFlinger and cameraserver retained their
PIDs across that test. Preinstalling the isolated Camera2 APK on the
baseline resolved the previous package activity problem. The test app
was temporary; no images were retained.

Aperture independently received a real preview buffer with zero mapping
errors, but a sustained preview was not verified; media.camera briefly
became unavailable in the subsequent sample. The verified rear path
does not establish front support or arbitrary third-party app behavior.
The follow-up flush candidate waits for the worker to finish its last
buffer callback before the old provider can release the buffer pool.

## Native display failure and narrow preview fix

The delayed-start control was stable before camera launch. At the first
real Aperture frame (1600x1200), SurfaceFlinger RenderEngine aborted
creating its private preview texture (format 34, GaneshBackendTexture).
Android's init rules restarted Zygote and then cameraserver; the original
failure was in display rendering, not a camera driver reboot.

In the RGB candidate, only implementation-defined non-encoder previews
omit camera-write usage. The minigbm producer then uses linear XBGR8888.
Explicit YUV, JPEG and encoder streams retain the original usage flags.
The real target validated XBGR8888 fourcc 0x34324258 at 1600x1200, sustained
Aperture frames, at least 127 SurfaceFlinger presentation timestamps, no
buffer errors or camera-service PID change. The exact same test build
passed the three-cycle Camera2 regression (180 preview frames, three
1280x960 JPEGs, background/resume). This is a RAM-only test, not a
persistent boot integration or front-camera/video verification.
