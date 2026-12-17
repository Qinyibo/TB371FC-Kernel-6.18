#include <errno.h>
#include <fcntl.h>
#include <linux/videodev2.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv) {
    const char *dev = argc > 1 ? argv[1] : "/dev/v4l-subdev25";
    int fd = open(dev, O_RDWR);
    if (fd < 0) { perror("open"); return 1; }
    struct v4l2_queryctrl qc = { .id = V4L2_CID_FOCUS_ABSOLUTE };
    if (ioctl(fd, VIDIOC_QUERYCTRL, &qc) < 0) { perror("QUERYCTRL"); close(fd); return 2; }
    printf("QUERYCTRL ok: min=%d max=%d step=%d def=%d\n", qc.minimum, qc.maximum, qc.step, qc.default_value);
    int targets[] = { 350, 600, 200, 350 };
    for (int i = 0; i < 4; i++) {
        struct v4l2_control c = { .id = V4L2_CID_FOCUS_ABSOLUTE, .value = targets[i] };
        if (ioctl(fd, VIDIOC_S_CTRL, &c) < 0) {
            printf("S_CTRL %d FAILED: %s\n", targets[i], strerror(errno));
            close(fd);
            return 3;
        }
        printf("S_CTRL %d OK\n", targets[i]);
        usleep(30000);
    }
    close(fd);
    return 0;
}
