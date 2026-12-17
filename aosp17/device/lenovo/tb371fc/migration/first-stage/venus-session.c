// SPDX-License-Identifier: Apache-2.0
// Exercise decoder open, format and teardown on a device with the
// unattached-session fix. No buffer is queued and no frame is decoded.
#define _GNU_SOURCE
#include <err.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static void session(unsigned codec, unsigned width, unsigned height) {
    int fd = open("/dev/video0", O_RDWR | O_CLOEXEC | O_NONBLOCK);
    if (fd < 0) err(1, "open");
    struct v4l2_capability cap = {0};
    if (ioctl(fd, VIDIOC_QUERYCAP, &cap)) err(1, "QUERYCAP");
    unsigned required = V4L2_CAP_VIDEO_M2M_MPLANE | V4L2_CAP_STREAMING;
    if (strcmp((char *)cap.driver, "qcom-venus") || (cap.device_caps & required) != required)
        errx(1, "unexpected driver %s capabilities %#x", cap.driver, cap.device_caps);
    struct v4l2_format fmt = {
        .type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
        .fmt.pix_mp = {.width = width, .height = height, .pixelformat = codec,
                       .field = V4L2_FIELD_NONE, .num_planes = 1},
    };
    if (ioctl(fd, VIDIOC_S_FMT, &fmt)) err(1, "S_FMT");
    if (fmt.fmt.pix_mp.pixelformat != codec || fmt.fmt.pix_mp.width < width ||
        fmt.fmt.pix_mp.height < height) errx(1, "unexpected output negotiation");
    struct v4l2_requestbuffers buffers = {
        .count = 4, .type = fmt.type, .memory = V4L2_MEMORY_DMABUF,
    };
    if (ioctl(fd, VIDIOC_REQBUFS, &buffers)) err(1, "REQBUFS");
    if (buffers.count == 0) errx(1, "no output slots");
    if (close(fd)) err(1, "close");
    printf("%s %ux%u slots=%u close=ok\n", codec == V4L2_PIX_FMT_H264 ? "AVC" : "HEVC",
           width, height, buffers.count);
}

int main(void) {
    for (int i = 0; i < 6; i++) {
        session(V4L2_PIX_FMT_H264, 1920, 1080);
        session(V4L2_PIX_FMT_HEVC, 1920, 1080);
        session(V4L2_PIX_FMT_H264, 3840, 2160);
        session(V4L2_PIX_FMT_HEVC, 3840, 2160);
    }
    return 0;
}
