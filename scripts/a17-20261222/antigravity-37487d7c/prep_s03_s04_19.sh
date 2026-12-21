#!/bin/sh
set -eu
CHROOT=/var/tmp/role47-01a293b9/ubuntu
W=$CHROOT/work
SF_PATCH=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sf.patch
HWUI_PATCH=/mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/perf/hwui-01-reset-reused-frame-info.patch
OUT=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/probes

mkdir -p "$OUT"

echo "=== 1. DRY-RUN SF.PATCH & HWUI PATCH ==="
git -C "$W/frameworks/native" apply --check "$SF_PATCH" && echo "SF_PATCH_CLEAN_APPLY" || echo "SF_PATCH_CONFLICT"
git -C "$W/frameworks/base" apply --check "$HWUI_PATCH" && echo "HWUI_PATCH_CLEAN_APPLY" || echo "HWUI_PATCH_CONFLICT"

echo "=== 2. FIND EXACT LIBHWUI TARGET IN NINJA ==="
grep -E '^build .*libhwui/android_arm64_armv8-a_shared/libhwui\.so:' "$W/out/soong/build.tb371fc.ninja" | head -n 5 | cut -c1-200 || true
grep -E '^build .*libhwui\.so:' "$W/out/soong/build.tb371fc.ninja" | grep -v 'host\|fuzz\|testcases\|symbols' | head -n 10 | cut -c1-200 || true
grep -E '^build .*RenderSurfaceTest:' "$W/out/soong/build.tb371fc.ninja" | head -n 5 | cut -c1-200 || true
grep -E '^build .*surfaceflinger/android_arm64_armv8-a/surfaceflinger:' "$W/out/soong/build.tb371fc.ninja" | head -n 3 | cut -c1-200 || true
ls -la "$W/out/soong/.intermediates/frameworks/base/libs/hwui/" | head -n 25 || true

echo "=== 3. CHECK V4L2_CODEC2 ENCODER SUPPORT ==="
ls -la "$W/external/v4l2_codec2/components/" "$W/external/v4l2_codec2/v4l2/" 2>&1 || true
grep -rn 'HEVC\|H265\|hevc\|265' "$W/external/v4l2_codec2/components/" "$W/external/v4l2_codec2/v4l2/" 2>/dev/null | grep -iE 'enc|output|store|name' | head -n 30 || true
echo "--- media_codecs_c2.xml ---"
cat "$W/device/lenovo/tb371fc/venus/media_codecs_c2.xml"

echo "=== 4. CHECK MESA SOURCE & BUILD ARTIFACTS ==="
ls -d /var/tmp/role47-01a293b9/* "$W/external/mesa"* "$CHROOT/tmp/"* 2>/dev/null | head -n 30 || true

echo "=== 5. COMPILE TINY V4L2 ENUM_FMT PROBE (ARM64) ==="
cat > /tmp/v4l2_probe.c <<'C'
#include <errno.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static void dump_fmts(int fd, uint32_t type, const char *label) {
    struct v4l2_fmtdesc d;
    printf("  [%s]\n", label);
    for (uint32_t i = 0; i < 64; i++) {
        memset(&d, 0, sizeof(d));
        d.index = i;
        d.type = type;
        if (ioctl(fd, VIDIOC_ENUM_FMT, &d) != 0) break;
        char fc[5] = {
            (char)(d.pixelformat & 0xff),
            (char)((d.pixelformat >> 8) & 0xff),
            (char)((d.pixelformat >> 16) & 0xff),
            (char)((d.pixelformat >> 24) & 0xff),
            0
        };
        printf("    %u: %s (0x%08x) flags=0x%x desc=%s\n", i, fc, d.pixelformat, d.flags, d.description);
        struct v4l2_frmsizeenum fs;
        memset(&fs, 0, sizeof(fs));
        fs.pixel_format = d.pixelformat;
        if (ioctl(fd, VIDIOC_ENUM_FRAMESIZES, &fs) == 0) {
            if (fs.type == V4L2_FRMSIZE_TYPE_STEPWISE) {
                printf("       stepwise %ux%u..%ux%u (step %ux%u)\n",
                    fs.stepwise.min_width, fs.stepwise.min_height,
                    fs.stepwise.max_width, fs.stepwise.max_height,
                    fs.stepwise.step_width, fs.stepwise.step_height);
            } else if (fs.type == V4L2_FRMSIZE_TYPE_DISCRETE) {
                printf("       discrete[0] %ux%u\n", fs.discrete.width, fs.discrete.height);
            }
        }
    }
}

static void probe_dev(const char *path) {
    int fd = open(path, O_RDWR | O_NONBLOCK);
    if (fd < 0) { printf("%s: open failed: %s\n", path, strerror(errno)); return; }
    struct v4l2_capability cap;
    memset(&cap, 0, sizeof(cap));
    if (ioctl(fd, VIDIOC_QUERYCAP, &cap) == 0) {
        printf("%s: driver=%s card=%s bus=%s caps=0x%08x dev_caps=0x%08x\n",
            path, cap.driver, cap.card, cap.bus_info, cap.capabilities, cap.device_caps);
    }
    dump_fmts(fd, V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE, "OUTPUT_MPLANE");
    dump_fmts(fd, V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE, "CAPTURE_MPLANE");
    // Query HEVC encoder controls on encoder node
    struct v4l2_queryctrl qc;
    memset(&qc, 0, sizeof(qc));
    qc.id = V4L2_CID_MPEG_VIDEO_HEVC_PROFILE;
    if (ioctl(fd, VIDIOC_QUERYCTRL, &qc) == 0) {
        printf("  CTRL HEVC_PROFILE: min=%d max=%d def=%d\n", qc.minimum, qc.maximum, qc.default_value);
    }
    memset(&qc, 0, sizeof(qc));
    qc.id = V4L2_CID_MPEG_VIDEO_HEVC_LEVEL;
    if (ioctl(fd, VIDIOC_QUERYCTRL, &qc) == 0) {
        printf("  CTRL HEVC_LEVEL: min=%d max=%d def=%d\n", qc.minimum, qc.maximum, qc.default_value);
    }
    memset(&qc, 0, sizeof(qc));
    qc.id = V4L2_CID_MPEG_VIDEO_H264_LEVEL;
    if (ioctl(fd, VIDIOC_QUERYCTRL, &qc) == 0) {
        printf("  CTRL H264_LEVEL: min=%d max=%d def=%d\n", qc.minimum, qc.maximum, qc.default_value);
    }
    close(fd);
}

int main(void) {
    probe_dev("/dev/video0");
    probe_dev("/dev/video1");
    return 0;
}
C
CLANG=$(ls "$W/prebuilts/clang/host/linux-x86/"*/bin/clang 2>/dev/null | head -n 1 || true)
SYSROOT="$W/out/soong/ndk/sysroot"
echo "CLANG=$CLANG"
if [ -n "$CLANG" ]; then
  chroot "$CHROOT" /bin/bash -c '
  set -e
  C=$(ls -d /work/prebuilts/clang/host/linux-x86/clang-r*/bin/clang | sort | tail -n 1)
  SR=$(ls -d /work/prebuilts/ndk/*/toolchains/llvm/prebuilt/linux-x86_64/sysroot 2>/dev/null | head -n 1 || true)
  echo "USING C=$C SR=$SR"
  '
fi
cp /tmp/v4l2_probe.c "$OUT/v4l2_probe.c"
