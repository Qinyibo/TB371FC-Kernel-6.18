#define _FILE_OFFSET_BITS 64
#include <fcntl.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

/* Used only by the volatile FBE diagnostic initramfs. */
int main(void)
{
    static const char backing[] = "/tb371fc-test-data.img";
    const off_t capacity = 1073741824;
    int fd = open(backing, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0600);
    if (fd < 0) {
        perror("open scratch data image");
        return 1;
    }

    struct stat st;
    if (ftruncate(fd, capacity) || fstat(fd, &st)) {
        perror("size scratch data image");
        close(fd);
        unlink(backing);
        return 1;
    }
    if (!S_ISREG(st.st_mode) || st.st_size != capacity || st.st_blocks != 0) {
        fputs("scratch data image is not a fresh sparse file\n", stderr);
        close(fd);
        unlink(backing);
        return 1;
    }
    if (close(fd)) {
        perror("close scratch data image");
        unlink(backing);
        return 1;
    }
    return 0;
}
