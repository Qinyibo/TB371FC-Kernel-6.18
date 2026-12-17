/* SPDX-License-Identifier: GPL-2.0-only */
/* Read DRM mode and framebuffer metadata. The ioctl ABI has no physical address. */
#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include <drm.h>

static int drm_get(int fd, unsigned long op, void *data)
{
    int ret;

    do {
        ret = ioctl(fd, op, data);
    } while (ret == -1 && errno == EINTR);

    return ret;
}

static int show_fb(int fd, uint32_t id)
{
    struct drm_mode_fb_cmd2 fb = { .fb_id = id };
    struct drm_mode_fb_cmd legacy = { .fb_id = id };

    if (drm_get(fd, DRM_IOCTL_MODE_GETFB2, &fb) == 0) {
        printf("fb=%u width=%u height=%u fourcc=0x%08x\n",
               id, fb.width, fb.height, fb.pixel_format);
        for (unsigned i = 0; i < 4; i++) {
            if (fb.pitches[i])
                printf("plane=%u pitch=%u offset=%u modifier=0x%llx\n",
                       i, fb.pitches[i], fb.offsets[i],
                       (unsigned long long)fb.modifier[i]);
        }
        return 0;
    }

    if (errno != ENOTTY && errno != EINVAL && errno != EOPNOTSUPP &&
        errno != ENOSYS) {
        perror("DRM_IOCTL_MODE_GETFB2");
        return 1;
    }
    if (drm_get(fd, DRM_IOCTL_MODE_GETFB, &legacy) != 0) {
        perror("DRM_IOCTL_MODE_GETFB");
        return 1;
    }

    printf("fb=%u width=%u height=%u pitch=%u bpp=%u depth=%u\n",
           id, legacy.width, legacy.height, legacy.pitch, legacy.bpp, legacy.depth);
    return 0;
}

int main(void)
{
    uint32_t ids[64];
    struct drm_mode_card_res res = {
        .crtc_id_ptr = (uintptr_t)ids,
        .count_crtcs = sizeof(ids) / sizeof(ids[0]),
    };
    int fd = open("/dev/dri/card0", O_RDONLY | O_CLOEXEC);
    int status = 0;

    if (fd < 0) {
        perror("/dev/dri/card0");
        return 1;
    }
    if (drm_get(fd, DRM_IOCTL_MODE_GETRESOURCES, &res) != 0) {
        perror("DRM_IOCTL_MODE_GETRESOURCES");
        status = 1;
        goto close_fd;
    }
    if (res.count_crtcs > sizeof(ids) / sizeof(ids[0])) {
        fputs("CRTC count exceeds probe capacity\n", stderr);
        status = 1;
        goto close_fd;
    }

    for (unsigned i = 0; i < res.count_crtcs; i++) {
        struct drm_mode_crtc crtc = { .crtc_id = ids[i] };

        if (drm_get(fd, DRM_IOCTL_MODE_GETCRTC, &crtc) != 0) {
            perror("DRM_IOCTL_MODE_GETCRTC");
            status = 1;
            continue;
        }
        printf("crtc=%u mode_valid=%u width=%u height=%u refresh=%u x=%u y=%u fb=%u\n",
               crtc.crtc_id, crtc.mode_valid, crtc.mode.hdisplay, crtc.mode.vdisplay,
               crtc.mode.vrefresh, crtc.x, crtc.y, crtc.fb_id);
        if (crtc.fb_id != 0)
            status |= show_fb(fd, crtc.fb_id);
    }

close_fd:
    close(fd);
    return status;
}
