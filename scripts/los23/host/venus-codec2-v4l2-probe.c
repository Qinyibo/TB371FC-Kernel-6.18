/* SPDX-License-Identifier: GPL-2.0-only */
#include <fcntl.h>
#include <linux/videodev2.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    const char *path = argc >= 2 ? argv[1] : "/dev/video0";
    enum v4l2_buf_type output = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE;
    struct v4l2_capability caps = {0};
    struct v4l2_decoder_cmd stop = {.cmd = V4L2_DEC_CMD_STOP};
    struct v4l2_event_subscription event = {.type = V4L2_EVENT_SOURCE_CHANGE};
    struct v4l2_format input = {
        .type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
        .fmt.pix_mp.pixelformat = V4L2_PIX_FMT_H264,
        .fmt.pix_mp.num_planes = 1,
        .fmt.pix_mp.plane_fmt[0].sizeimage = 1024 * 1024,
    };
    struct v4l2_requestbuffers buffers = {
        .count = 16,
        .type = V4L2_BUF_TYPE_VIDEO_OUTPUT_MPLANE,
        .memory = V4L2_MEMORY_DMABUF,
    };
    struct v4l2_control min_capture = {.id = V4L2_CID_MIN_BUFFERS_FOR_CAPTURE};
    const uint32_t required = V4L2_CAP_VIDEO_M2M_MPLANE | V4L2_CAP_STREAMING;
    int start_empty_queue = 0;
    int fd;
    int rc = 1;

    if (argc == 3 && !strcmp(argv[2], "unspecified")) {
        input.fmt.pix_mp.width = UINT32_MAX;
        input.fmt.pix_mp.height = UINT32_MAX;
        start_empty_queue = 1;
    } else if (argc == 3 && !strcmp(argv[2], "sample")) {
        input.fmt.pix_mp.width = 176;
        input.fmt.pix_mp.height = 144;
        start_empty_queue = 1;
    } else if (argc == 3 && !strcmp(argv[2], "1080p")) {
        input.fmt.pix_mp.width = 1920;
        input.fmt.pix_mp.height = 1080;
    } else if (argc == 3 && !strcmp(argv[2], "2160p-hevc")) {
        input.fmt.pix_mp.width = 3840;
        input.fmt.pix_mp.height = 2160;
        input.fmt.pix_mp.pixelformat = V4L2_PIX_FMT_HEVC;
    } else if (argc > 2) {
        fprintf(stderr, "Usage: %s [device [unspecified|sample|1080p|2160p-hevc]]\n", argv[0]);
        return 2;
    }
    const uint32_t requested_format = input.fmt.pix_mp.pixelformat;

    fd = open(path, O_RDWR | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) {
        perror(path);
        return 1;
    }
    if (ioctl(fd, VIDIOC_QUERYCAP, &caps) < 0) {
        perror("VIDIOC_QUERYCAP");
        goto done;
    }
    if ((caps.device_caps & required) != required) {
        fprintf(stderr, "%s lacks MPLANE M2M or STREAMING\n", path);
        goto done;
    }
    printf("device=%s driver=%s card=%s\n", path, caps.driver, caps.card);
    if (ioctl(fd, VIDIOC_TRY_DECODER_CMD, &stop) < 0) {
        perror("VIDIOC_TRY_DECODER_CMD(STOP)");
        goto done;
    }
    puts("TRY_DECODER_CMD(STOP)=ok");
    if (ioctl(fd, VIDIOC_SUBSCRIBE_EVENT, &event) < 0) {
        perror("VIDIOC_SUBSCRIBE_EVENT(SOURCE_CHANGE)");
        goto done;
    }
    puts("SOURCE_CHANGE subscription=ok");
    printf("S_FMT request=%ux%u\n", input.fmt.pix_mp.width, input.fmt.pix_mp.height);
    if (ioctl(fd, VIDIOC_S_FMT, &input) < 0) {
        perror("VIDIOC_S_FMT(OUTPUT_MPLANE)");
        goto done;
    }
    if (input.fmt.pix_mp.pixelformat != requested_format) {
        fputs("S_FMT substituted a different input format\n", stderr);
        goto done;
    }
    printf("S_FMT negotiated=%ux%u sizeimage=%u\n", input.fmt.pix_mp.width,
           input.fmt.pix_mp.height, input.fmt.pix_mp.plane_fmt[0].sizeimage);
    if (ioctl(fd, VIDIOC_REQBUFS, &buffers) < 0) {
        perror("VIDIOC_REQBUFS(OUTPUT_MPLANE, DMABUF)");
        goto done;
    }
    if (buffers.count == 0) {
        fputs("REQBUFS returned zero input buffers\n", stderr);
        goto done;
    }
    printf("DMABUF input slots=%u\n", buffers.count);
    if (ioctl(fd, VIDIOC_G_CTRL, &min_capture) < 0) {
        perror("VIDIOC_G_CTRL(MIN_BUFFERS_FOR_CAPTURE)");
        goto done;
    }
    printf("MIN_BUFFERS_FOR_CAPTURE before streaming=%d\n", min_capture.value);
    if (start_empty_queue) {
        struct v4l2_streamparm parm = {.type = output};

        if (ioctl(fd, VIDIOC_G_PARM, &parm) == 0)
            printf("G_PARM timeperframe=%u/%u\n", parm.parm.output.timeperframe.numerator,
                   parm.parm.output.timeperframe.denominator);
        else
            perror("VIDIOC_G_PARM(OUTPUT_MPLANE)");
        fflush(stdout);
        if (ioctl(fd, VIDIOC_STREAMON, &output) < 0) {
            perror("VIDIOC_STREAMON(OUTPUT_MPLANE)");
            goto done;
        }
        puts("STREAMON(OUTPUT_MPLANE)=ok");
        if (ioctl(fd, VIDIOC_STREAMOFF, &output) < 0) {
            perror("VIDIOC_STREAMOFF(OUTPUT_MPLANE)");
            goto done;
        }
    }
    rc = 0;

done:
    close(fd);
    return rc;
}
