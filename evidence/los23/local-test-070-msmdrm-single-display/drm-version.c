#include <drm/drm.h>
#include <fcntl.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    const char *node = argc > 1 ? argv[1] : "/dev/dri/card0";
    char name[128] = {0};
    struct drm_version version = {
        .name_len = sizeof(name) - 1,
        .name = name,
    };
    int fd = open(node, O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        perror(node);
        return 1;
    }
    if (ioctl(fd, DRM_IOCTL_VERSION, &version) < 0) {
        perror("DRM_IOCTL_VERSION");
        close(fd);
        return 1;
    }
    printf("%s driver=%s version=%d.%d.%d\n", node, name,
           version.version_major, version.version_minor, version.version_patchlevel);
    close(fd);
    return 0;
}
