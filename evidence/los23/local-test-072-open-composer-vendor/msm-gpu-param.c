#include <drm/msm_drm.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(void)
{
    const char *node = "/dev/dri/renderD128";
    const struct {
        const char *name;
        __u32 id;
    } params[] = {
        { "GPU_ID", MSM_PARAM_GPU_ID },
        { "CHIP_ID", MSM_PARAM_CHIP_ID },
        { "TIMESTAMP", MSM_PARAM_TIMESTAMP },
    };
    int fd = open(node, O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        perror(node);
        return 1;
    }
    int status = 0;
    for (size_t i = 0; i < sizeof(params) / sizeof(params[0]); i++) {
        struct drm_msm_param param = { .pipe = MSM_PIPE_3D0, .param = params[i].id };
        if (ioctl(fd, DRM_IOCTL_MSM_GET_PARAM, &param) != 0) {
            fprintf(stderr, "%s MSM_PIPE_3D0 failed: %s\n", params[i].name, strerror(errno));
            status = 1;
        } else {
            printf("%s MSM_PIPE_3D0: 0x%" PRIx64 "\n", params[i].name, (uint64_t)param.value);
        }
    }
    close(fd);
    return status;
}
