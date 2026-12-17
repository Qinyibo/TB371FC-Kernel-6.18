/* Map only a verified, bounded extent of an already read-only block device. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <linux/fs.h>
#include <linux/loop.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>

static int num(const char *s, uint64_t *out)
{
    char *end;
    if (*s < '0' || *s > '9')
        return -1;
    errno = 0;
    *out = strtoull(s, &end, 10);
    return errno || *end ? -1 : 0;
}

int main(int argc, char **argv)
{
    struct loop_config cfg = {0};
    struct stat src_st, dst_st;
    uint64_t offset, length, capacity = 0, mapped = 0;
    int src = -1, loop = -1, src_ro = 0, loop_ro = 0, result = 1, attached = 0;

    if (argc != 5 || num(argv[3], &offset) || num(argv[4], &length) ||
        !length || (offset | length) % 512) {
        fprintf(stderr, "usage: ro-loop READONLY_BLOCK LOOP ALIGNED_OFFSET ALIGNED_LENGTH\n");
        return 2;
    }
    src = open(argv[1], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (src < 0 || fstat(src, &src_st) || !S_ISBLK(src_st.st_mode) ||
        ioctl(src, BLKROGET, &src_ro) || src_ro != 1 ||
        ioctl(src, BLKGETSIZE64, &capacity) ||
        offset > capacity || length > capacity - offset) {
        fprintf(stderr, "source rejected: requires in-range read-only block device\n");
        goto done;
    }
    loop = open(argv[2], O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (loop < 0 || fstat(loop, &dst_st) || !S_ISBLK(dst_st.st_mode) ||
        src_st.st_rdev == dst_st.st_rdev) {
        fprintf(stderr, "loop node rejected\n");
        goto done;
    }
    cfg.fd = (unsigned)src;
    cfg.info.lo_offset = offset;
    cfg.info.lo_sizelimit = length;
    cfg.info.lo_flags = LO_FLAGS_READ_ONLY;
    if (ioctl(loop, LOOP_CONFIGURE, &cfg)) {
        perror("LOOP_CONFIGURE");
        goto done;
    }
    attached = 1;
    if (ioctl(loop, BLKROGET, &loop_ro) || loop_ro != 1 ||
        ioctl(loop, BLKGETSIZE64, &mapped) || mapped != length) {
        fprintf(stderr, "read-only mapping geometry mismatch\n");
        goto done;
    }
    result = 0;
done:
    if (result && attached && ioctl(loop, LOOP_CLR_FD, 0))
        perror("LOOP_CLR_FD");
    if (loop >= 0)
        close(loop);
    if (src >= 0)
        close(src);
    return result;
}
