# Rear S5K4H7 to Android YUV buffers

The capture code is scoped to the measured S5K4H7 GRBG10P mode and CAMSS
CSIPHY0 / CSID0 / VFE0 RDI0 route. The kernel supplies the device numbers,
format, row pitch, buffer index and frame timestamp. The caller must own the
media graph exclusively. A callback borrows a completed plane until it
returns. Call stop after a failed start or stream error before reusing the
object. The graph stays configured for the board's single rear route.

Preview.cpp averages each 4x4 Bayer area, applies a transfer curve with the
reference 64 pedestal and emits limited-range 816x612 YCbCr. The pedestal
comes from the board reference in tools/camera/hal/local-build, not a new
calibration. There is no white balance, exposure loop, lens correction or
autofocus here. A future HWL must negotiate stream layouts and synchronize
acquire and release fences with the consumer.

## Reproduce

Run on Linux with g++ and the LLVM directory of Android NDK r574158c.
No device actions are performed by the build.

    bash build-check.sh "$ndk_llvm" "$new_output"

RenderTest uses ASan and UBSan to check GRBG quadrants, low bits, planar,
interleaved UV and VU, padding, truncated input and invalid output pitch.
PreviewTest uses a CPU readable/writable, GPU sampled Android hardware buffer.
On the authorized C208 userdebug tablet with no camera consumer, run
rear-ahb /dev/media0 from executable tmpfs after checking the device, binary
hash and graphics/media ownership. Remove the test executable afterwards.
Never package the test in a shipping image. No pixels are written to files
or sent over ADB. Use a non-private, evenly lit chart for optical validation.

## 2026-12-13 on Venus01 + C208

NDK ELF SHA-256 7171126f8586c041bbbb069ccce5ed854b0b0308840c8574a564d7f214cf8096.
Verified repeated builds with cmp. Three consecutive sessions in one process
each dequeued 30 consecutive frames and requeued after consumption. The
test clears the output samples, converts, unlocks, then locks for reading.
All Y, Cb and Cr samples were within limited range and luma changed between
frames. Row stride was 896 on all three planes, pixel strides 1/2/2.
Input was 3264x2448, 4080 bytes per row and 9987840 bytes per frame.

| Session | fps including checks | Mean conversion ms | Max ms | FDs after close |
|---|---:|---:|---:|---:|
| 1 | 18.54 | 6.441 | 40.757 | 8 |
| 2 | 20.74 | 5.298 | 7.055 | 8 |
| 3 | 21.24 | 5.324 | 6.565 | 8 |

Sensor and CAMSS both returned to suspended after autosuspend. Luma was
only 16 to 19. Temporal changes may be sensor noise. These checks cover
buffer delivery and conversion only. CameraService integration, usable
preview, colors, orientation and scene detail all remain unverified.

## Sensor controls and frame timing on C208

The same build now also produces rear-meter. Use the same exclusive access,
tmpfs and no-client checks as above. Pass only /dev/media0 on the verified
route. The diagnostic changes three volatile V4L2 controls on this sensor.
It requires initial exposure 976 lines and analogue gain 32. It restores
those settings and the initial frame length and verifies the readbacks.
No flash, pixel dump, or partition changes are involved.

Tested SHA-256 for rear-meter
7d02af8efa01da93a3fbbb03781a50a407273d3c67f7297a8cc1cacf96bf029a.
With the sensor fd held open, rear-ahb
a4f54fb7556827edc814054c71032f0cb854e33151cc10a5828439e60efd41f7
also passed 3 x 30 frames (8 FDs after each close).

The meter used aggregate central samples and a monotonic timestamp delta,
excluding eight frames on each transition. Readbacks followed exposure
976 -> 1952 and gain 32 -> 128. The mean stayed near 64 and the noise
standard deviation rose from 0.55 to 1.31. This dark scene cannot verify
optical exposure, color, focus or gain accuracy.

| Horizontal total | Frame lines | Frames | Measured fps | Inferred pixels/s |
|---:|---:|---:|---:|---:|
| 3580 | 2530 | 60 | 30.031 | 271999279 |
| 3580 | 3036 | 40 | 25.027 | 272013976 |
| 3580 | 2530 | 40 | 30.031 | 272000054 |

The original module reported 292800000 pixels/s from the CSI link,
predicting 32.327 fps. Use the pixel array timing in camera metadata.
The diagnostic rate with full YUV readback includes CPU verification time.
See [sensor timing](https://docs.kernel.org/userspace-api/media/drivers/camera-sensor.html)
and [CSI link rate](https://docs.kernel.org/driver-api/media/tx-rx.html).

The current meter additionally fails if the frame length does not match
the requested value or if the measured rate differs by over 1% from
V4L2_CID_PIXEL_RATE. Use 70d7f4f90 for the old measurement-only binary.
With the corrected sensor in RAM the 212-frame test reported 272000000,
30.031 -> 25.041 -> 30.028 fps. The sensor and CAMSS returned to suspend.
The same 90-frame YUV test passed. The other 3264x1836 mode has the
same VT divider registers but has not been tested here.

    192390a574baa24d8fe9a4085bfc61800a3fab877876e038bfa842221f54c134  rear-meter
    d6ef6d5f7fabb6fffe2162f423857348ba35d71f02892620f3fadf82beb5da92  s5k4h7.ko

## Android queue round trip

The production static library accepts YUV420 buffers already imported by
the A17 camera session. Complete the acquire fence before calling
writeImported. Keep the buffer alive for the call, then return the release
fence even on an error. The session owns the import. The library never
re-imports or releases it. Use only 816x612 single-layer flexible YUV
buffers with CPU write usage.

Build the test on demand from the AOSP root with this directory installed
at device/lenovo/tb371fc/camera/rear and the default relative out path.
Regenerate the graph after changing Android.bp. The diagnostic has
installable: false, so its target is the generated file path.

    source build/envsetup.sh
    lunch tb371fc-trunk_staging-userdebug
    m -j4 nothing
    bash device/lenovo/tb371fc/camera/rear/build-reader.sh

Run the printed tb371fc_camss_reader_test binary with /dev/media0 as
its argument from a fresh device tmpfs directory on C208. Give it
exclusive access to the graph. The test imports a buffer from the native
window through GraphicBufferMapper as CameraDeviceSession does, writes
the mapped planes, releases the import and passes the fence to the queue.
It compares the consumer's three plane digests to a tightly packed render
of the same RAW frame. The shared conversion math is tested separately
in RenderTest.cpp. No exported private gralloc layout is required.

Three open/close cycles must each acquire 30 consecutive frames with
exact hardware buffer IDs, timestamps, full crop and active pixel digests.
The test rejects unchanged consecutive luma, residual queued images and
descriptor growth. C208 returned 896-byte rows with pixel strides 1/2/2
and seven descriptors after each cycle. Success prints
REAR_MAPPER_IMAGE_READER_PASS.

C208 can print a BufferQueueProducer message about 1024 extended slots
during connect. Check the result of connect and the actual consumer frames.
The log alone does not mean connect failed. This single-process test does
not exercise Camera2, the vendor service namespace, or optical calibration.

### A17 request queue

RearPipeline consumes the Google camera HWL request and callback types. It owns
one CAMSS worker, up to four outstanding buffers and a cancellation eventfd.
The session must keep imported handles alive until their result. Acquire fences
are duplicated before accepting the batch. A synchronous callback must consume
the release descriptor before returning, including on a canceled request.
A callback may submit the next batch. Flush and destruction run off the worker.

RequestTest exercises real camera buffers, manual exposure changes, rejected
batches, reentrant submission, cancellation and repeated close on a 272 MHz
S5K4H7. It is a board diagnostic, not a Camera2 client. An estimated row-zero
timestamp from VFE completion must not be advertised as hardware SOF or REALTIME.
Only one flexible YUV output and AE OFF are implemented at this layer.
