# TB371FC Venus on AOSP 17

Use the AIDL Codec2 store with the matching ACK Venus decoder. Keep the
service, policy, VINTF fragment and vendor libraries together.
The default policy alone lacks the nonblocking close-on-exec eventfd
created by V4L2Device. The extension permits exactly that call.

## Build and stage

1. In a clean AOSP 17 QPR2 checkout pin external/v4l2_codec2 to
   3eabef81d95df571c075a6007e56d41e1bcc4f86. Apply a17-v4l2.patch once
   from that directory using git apply --check then git apply. It includes
   the board decoder changes, including P010, HEVC Main10 and the AVC
   level conversion. The V4L2 level constants are enum values. Checking
   their existence with the preprocessor hid Level 5.1 on this board.
   The driver's QUERYMENU results determine the advertised levels.
2. Include this device directory in the product and build tb371fc_codec2_venus
   and its vendor dependencies. Use the matching kernel with the Venus
   capture queue and session lifetime changes. INPUT must be running before
   waiting for SOURCE_CHANGE. Use pooled gralloc for ByteBuffer mode and the
   typed BufferPool2 accessor for AIDL blocks.
3. The native product links the vendor libraries in /vendor/lib64.
   The following staging instructions and inputs.sha256 apply only to
   the historical C208 bring-up image.

### Historical C208 build

Run python3 device/lenovo/tb371fc/venus/stage.py "$ANDROID_BUILD_TOP" NEW_DIR
   with llvm-readelf in PATH. The manifest pins the tested build. A mismatch
   requires an explicit ABI and provenance review. Pass NEW_DIR as argument
   six of migration/physical/pack-native.sh. It installs the libraries under
   lib64/codec2-venus for the service alone. Do not copy them into lib64.

The validation build used the existing Soong graph with isolated component
and V4L2 targets. The graph predates the explicit BufferPool2 dependency,
so its public headers were supplied to Clang for the component target.
A full clean graph regeneration and binary reproduction are still pending.

## A17 hardware checks

P1V01 on P1G01 (2026-12-15) changed only libv4l2_codec2_v4l2.so.
For the 3840x2160 AVC Constrained Baseline Level 5.1 fixture, the
MediaCodecList format lookup changed from null to c2.v4l2.avc.decoder.
The reported maximum moved from 5.0 to 5.1. The type-based decoder
already worked before this fix. For both AVC and HEVC, 1080p and UHD
delivered 36/36 timestamped Surface images to ImageReader with EOS.
The UHD HEVC B-frame samples also delivered 120/120 at 60 fps and
240/240 at 120 fps. This checks the decoder and buffer consumer only.

P1V02 commits picture size updates only after Codec2 accepts the request
and reports the same visible size. Flush and stop invalidate the last
reported size. The regular four-phase HEVC test passed on both P1V01 and
P1V02. Each phase drained 36 frames to EOS, then flushed before the next
clip (1080p, UHD, 1080p, 1080p). The test checks PTS, image crop, visible
size and readable luma. This does not inject a failure into Codec2 config.

On P1V02 the eight pixel fixtures below matched all 288 reference hashes.
The Surface seek and reopen test completed all 600 frames. A separate
silent 60-second test repeated a two-second 3840x2160 HEVC 60 fps sample
with B frames, using MediaCodec by MIME and a SurfaceControl on the
internal display. The decoder returned 3600 frames and 3600 render
callbacks. The named layer was on the physical output. FrameTimeline
provided aggregate display data only. Excluding two seconds at each end
gave 60.034 fps and 9 intervals over 25 ms. This does not establish
zero drops, visual quality, HDR or playback in third-party applications.

## HEVC static metadata (P1V04)

For clear HEVC the component reads prefix SEI messages for mastering
display colour volume and content light level. It uses the Android NAL
bit reader, associates metadata with the work before frame reordering
and attaches it to the decoded buffer. The stream state resets on SPS,
flush and stop. The secure path is unchanged. No HDR10+ or display
capabilities are added.

With a 3840x2160 Main10 BT.2020 PQ sample carrying mastering data and
MaxCLL/MaxFALL, the full format lookup changed from null to
c2.v4l2.hevc.decoder. Buffer and Surface each matched 30 FFmpeg P010
frame hashes. The same decoder then ran 30 frames each at 1000-nit PQ,
BT.709 SDR, 600-nit PQ and 1000-nit PQ with flush and fresh CSD between
segments. All 120 timestamps, dimensions and metadata records matched.
The SDR segment carried zeroed static fields with SDR transfer.

The 30-second SurfaceControl test returned 900 render callbacks with
timestamps matching the submitted frames. SurfaceFlinger saw P010 and
BT2020_ITU_PQ on a client-composed layer. The internal display remained
in SDR mode. The Perfetto trace reported lost patches, so do not infer
physical frame delivery from those callbacks. Panel HDR, tone mapping
quality, protected playback and third-party streaming remain unverified.

## Encoder conversion (P1V03)

Use the existing libyuv_static NV21ToNV12 and ABGRToNV12 functions when
the encoder requests NV12. Same-format inputs still take the zero-copy
path. The service no longer allocates two full chroma planes per converter.
Rebuild common and components together because FormatConverter changed size.

On TB371FC, the before and after converters matched across five even
widths (128, 638, 1918, 1920, 3840), two stride configurations and both
input formats. With tightly packed 3840x2160 data the median of three
paired benchmark medians was 2.218 to 0.945 ms for NV21 and 4.304 to
3.864 ms for ABGR. These timings isolate conversion. Surface AVC encode
times were essentially unchanged. For 90 frames at 1080p and 60 frames
at UHD the Annex B streams and all FFmpeg-decoded frame hashes matched.
The 60-frame UHD sample took about 4.35 s. Real-time 4K30 recording
remains unverified.

## Firmware recovery and HEVC encode (P1V05)

The device tree requests `qcom/tb371fc/venus.mdt`. After switch_root,
the ramdisk is gone. Keep the same signed MDT and segments b02 through
b10 and b19 available under `/vendor/firmware/qcom/tb371fc/` for
`venus_sys_error_handler`. The board copy rules select the existing
first-stage pins. The 11 files total 937888 bytes. Their absence on
SS03 + UG01 produced repeated ENOENT errors after a firmware fatal
event. Earlier firmware cache lookups alone did not establish a crash.

In the same boot, supplying those 11 verified files temporarily allowed
the kernel to report recovery at 9710.320231. The log reader timed out
after printing that event. The search path was restored to
`/vendor/firmware`, the temporary files were removed, and the original
30-frame decode plus two 12-frame clips passed frame hashes, PTS and
EOS. This verifies the missing-file diagnosis. The cause of the first
firmware fatal and recovery from a newly built Vendor image remain open.
Do not force a firmware crash to test the package.

Direct V4L2 HEVC Main encoding at 1920x1080 and 3840x2160 produced
30 frames each. The device HEVC decoder and FFmpeg agreed on the
visible I420 hashes. An isolated candidate Codec2 store produced
12 frames per size including a final frame carrying EOS. The captured
streams and their VPS/SPS/PPS were checked independently. This used
a private test process, outside the registered AIDL service. The
installed Android encoder list still exposes only software HEVC.
Keep the candidate out of the product until the transition from
encode to decode is stable and the normal MediaCodec path is tested.
Local evidence is in `D:/capture/TB371FC-20261215-P0/P1V05/`.

## ByteBuffer validation

The pixel runner uses the host probe's `--hash-buffer` mode. It feeds
visible I420 rows to SHA-256 on the device and returns one hex digest per
frame. The last sample of each interleaved chroma row is read without
accessing a padding byte after it. Keep `--image-buffer` for raw captures.
P1V03 matched all 288 reference hashes, including both chroma planes.
Rebuild the probe JAR before running the updated Python runner.

C204 on Venus01 decoded 36 frames per stream via c2.v4l2.avc.decoder and
c2.v4l2.hevc.decoder, 1920x1080 and 3840x2160, GOP 1 and 36, no B frames.
All eight streams delivered EOS and matched FFmpeg on all 288 I420 hashes.
This test does not exercise Surface presentation, protected content,
encoding, B frames or sustained playback.

## Surface regression and test commands

C205 adds the AOSP IGBA allocator case. Surface buffers can be re-imported
with different fd numbers. VideoFramePool identifies the DMA-BUF backing the
first CAPTURE plane as it already does for BufferQueue. The library is the
only changed vendor file relative to C204. The test waits for ImageReader
callbacks, checks PTS, crop and readable luma, drains 240 frames to EOS,
flushes, seeks to the preceding 4 s sync sample, drains the last 120 frames
and reopens for another 240. It does not measure physical display timing.

Run in a fresh scratch directory with FFmpeg (x264/x265), Python 3,
the AOSP host build tools and an already-rooted userdebug device.
Use absolute paths. The test uses synthetic media and a temporary RAM
directory on the tablet. A failed test prints the directory for inspection.
Keep ADB exclusive while measuring. The host running run.py needs the same
clips and venus.jar produced by build.sh, but does not need Soong.

    export ANDROID_BUILD_TOP=/absolute/path/to/aosp
    export TB371FC_HOST=/absolute/path/to/repository/scripts/los23/host
    tests_dir=/absolute/path/to/repository/aosp17/device/lenovo/tb371fc/venus/tests
    bash "$tests_dir/build.sh"
    python3 "$tests_dir/run.py" . results --serial "$ANDROID_SERIAL"

Use --mode pixels or --mode surface to isolate one path. Rebuild both
streams and reference hashes together when changing encoders.
The shared fixture and probe originate from 4019707736ea0c38e976afc4776bd7fda6ca2275.

C205 device result (2026-12-13, stock AOSP client APIs on userdebug):
8/8 streams, 288/288 exact hashes. Surface returned 240 + 120 + 240
images with EOS on all three drains. Store PID 598 stayed up and Venus
returned to runtime suspend. The service logged missing level enumeration
and an IGBA allocation error after Draining -> Idle at client teardown.
These remain open for capability and lifetime testing. No claim of
error-free teardown, DRM playback, or physical panel output.

Use --mode cycle separately to run ten explicit stop/release cycles in a
single client. This controls for the lifetime of the client process and
records the store PID, boot ID, resident memory, threads, open file count
and start time. Treat resources.log as local data. It contains the boot ID.

On C205, 10 x 240 HEVC UHD frames completed (1,533 to 1,634 ms per
240-frame decode, not synchronized to display). The same store kept
8 descriptors and 14 threads. RssAnon went from 8648 to 8708 KiB.
In this window the store logged 10 drains, 10 level-enumeration warnings
and no IGBA fetch failures. This does not rule out a race on direct release.
The level message says H264 even during HEVC playback because the string
in DecodeInterface.cpp is unconditional when supportedLevels is empty.

A second independent EROFS pack of C205 with the same inputs passed cmp.
Size 563146752, SHA-256
53645e3d02cf64ff04dd301c52e717d2974396503ea163757b4b1e35ad25533a.
