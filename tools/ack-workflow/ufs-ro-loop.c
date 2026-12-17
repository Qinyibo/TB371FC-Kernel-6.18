/*
 * ufs-ro-loop.c
 *
 * Attach a 4096-byte-aligned range of an already read-only block device to a
 * specified, unbound /dev/loopN device using LOOP_CONFIGURE.  The loop device
 * is always configured read-only.  On a verification failure after a
 * successful LOOP_CONFIGURE, detach only that freshly configured loop device.
 *
 * Usage: ufs-ro-loop SUPER BLOCK_LOOP OFFSET SIZE
 * OFFSET and SIZE are decimal byte counts.
 */

#define _GNU_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#include <linux/fs.h>
#include <linux/loop.h>

#define PROGRAM         "ufs-ro-loop"
#define ALIGNMENT       UINT64_C(4096)

static int parse_decimal_u64(const char *text, uint64_t *value)
{
    const unsigned char *p = (const unsigned char *)text;
    uint64_t result = 0;

    if (p == NULL || *p == '\0')
        return -1;

    while (*p != '\0') {
        unsigned int digit;

        if (*p < '0' || *p > '9')
            return -1;
        digit = (unsigned int)(*p - '0');
        if (result > (UINT64_MAX - digit) / 10U)
            return -1;
        result = result * 10U + digit;
        ++p;
    }

    *value = result;
    return 0;
}

static int is_loop_path(const char *path)
{
    static const char prefix[] = "/dev/loop";
    const size_t prefix_len = sizeof(prefix) - 1;
    size_t i;
    size_t len;

    if (path == NULL)
        return 0;
    len = strlen(path);
    if (len <= prefix_len)
        return 0;
    if (memcmp(path, prefix, prefix_len) != 0)
        return 0;

    for (i = prefix_len; i < len; ++i) {
        if (path[i] < '0' || path[i] > '9')
            return 0;
    }
    return 1;
}

static void report_errno(const char *operation, const char *path, int error)
{
    fprintf(stderr, "%s: %s '%s': %s\n", PROGRAM, operation, path,
            strerror(error));
}

int main(int argc, char **argv)
{
    const char *super_path;
    const char *loop_path;
    uint64_t offset;
    uint64_t size;
    uint64_t super_size = 0;
    int super_fd = -1;
    int loop_fd = -1;
    int configured = 0;
    int result = EXIT_FAILURE;
    struct stat st;

    if (argc != 5) {
        fprintf(stderr,
                "usage: %s SUPER BLOCK_LOOP OFFSET SIZE\n"
                "       OFFSET and SIZE are decimal byte counts\n",
                PROGRAM);
        return EXIT_FAILURE;
    }

    super_path = argv[1];
    loop_path = argv[2];

    if (!is_loop_path(loop_path)) {
        fprintf(stderr,
                "%s: BLOCK_LOOP must be a /dev/loopN path: '%s'\n",
                PROGRAM, loop_path);
        return EXIT_FAILURE;
    }

    if (parse_decimal_u64(argv[3], &offset) != 0) {
        fprintf(stderr, "%s: invalid decimal OFFSET: '%s'\n",
                PROGRAM, argv[3]);
        return EXIT_FAILURE;
    }
    if (parse_decimal_u64(argv[4], &size) != 0) {
        fprintf(stderr, "%s: invalid decimal SIZE: '%s'\n",
                PROGRAM, argv[4]);
        return EXIT_FAILURE;
    }

    if (offset % ALIGNMENT != 0) {
        fprintf(stderr, "%s: OFFSET must be a multiple of %" PRIu64
                " bytes\n", PROGRAM, ALIGNMENT);
        return EXIT_FAILURE;
    }
    if (size == 0) {
        fprintf(stderr, "%s: SIZE must be greater than zero\n", PROGRAM);
        return EXIT_FAILURE;
    }
    if (size % ALIGNMENT != 0) {
        fprintf(stderr, "%s: SIZE must be a multiple of %" PRIu64
                " bytes\n", PROGRAM, ALIGNMENT);
        return EXIT_FAILURE;
    }

    /* The kernel's loop byte positions are signed 64-bit values. */
    if (offset > (uint64_t)INT64_MAX ||
        size > (uint64_t)INT64_MAX - offset) {
        fprintf(stderr, "%s: OFFSET + SIZE is too large\n", PROGRAM);
        return EXIT_FAILURE;
    }

    /* SUPER is only ever opened read-only. */
    super_fd = open(super_path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW);
    if (super_fd < 0) {
        report_errno("cannot open SUPER", super_path, errno);
        goto out;
    }

    if (fstat(super_fd, &st) != 0) {
        report_errno("cannot stat SUPER", super_path, errno);
        goto out;
    }
    if (!S_ISBLK(st.st_mode)) {
        fprintf(stderr, "%s: SUPER is not a block device: '%s'\n",
                PROGRAM, super_path);
        goto out;
    }

    {
        int read_only = 0;

        if (ioctl(super_fd, BLKROGET, &read_only) != 0) {
            report_errno("BLKROGET failed on SUPER", super_path, errno);
            goto out;
        }
        if (read_only != 1) {
            fprintf(stderr, "%s: SUPER is not read-only: '%s'\n",
                    PROGRAM, super_path);
            goto out;
        }
    }

    if (ioctl(super_fd, BLKGETSIZE64, &super_size) != 0) {
        report_errno("BLKGETSIZE64 failed on SUPER", super_path, errno);
        goto out;
    }
    if (offset > super_size || size > super_size - offset) {
        fprintf(stderr,
                "%s: OFFSET + SIZE is outside SUPER (SUPER size %" PRIu64
                " bytes)\n", PROGRAM, super_size);
        goto out;
    }

    /*
     * Open the specified loop device read-only.  O_EXCL keeps any other
     * process from changing or clearing the configuration while it is being
     * set up and verified.  O_NOFOLLOW requires the supplied /dev/loopN path
     * itself to be the block device.
     */
    loop_fd = open(loop_path,
                   O_RDONLY | O_CLOEXEC | O_EXCL | O_NOFOLLOW);
    if (loop_fd < 0) {
        report_errno("cannot open BLOCK_LOOP", loop_path, errno);
        goto out;
    }

    if (fstat(loop_fd, &st) != 0) {
        report_errno("cannot stat BLOCK_LOOP", loop_path, errno);
        goto out;
    }
    if (!S_ISBLK(st.st_mode) || major(st.st_rdev) != 7) {
        fprintf(stderr, "%s: BLOCK_LOOP is not a loop device: '%s'\n",
                PROGRAM, loop_path);
        goto out;
    }

    {
        struct loop_config config;

        memset(&config, 0, sizeof(config));
        config.fd = (uint32_t)super_fd;
        config.info.lo_offset = offset;
        config.info.lo_sizelimit = size;
        config.info.lo_flags = LO_FLAGS_READ_ONLY;

        if (ioctl(loop_fd, LOOP_CONFIGURE, &config) != 0) {
            report_errno("LOOP_CONFIGURE failed on BLOCK_LOOP", loop_path,
                         errno);
            goto out;
        }
        configured = 1;
    }

    {
        int read_only = 0;
        uint64_t loop_size = 0;

        if (ioctl(loop_fd, BLKROGET, &read_only) != 0) {
            report_errno("BLKROGET failed on configured BLOCK_LOOP",
                         loop_path, errno);
            goto out;
        }
        if (read_only != 1) {
            fprintf(stderr,
                    "%s: configured BLOCK_LOOP is not read-only: '%s'\n",
                    PROGRAM, loop_path);
            goto out;
        }

        if (ioctl(loop_fd, BLKGETSIZE64, &loop_size) != 0) {
            report_errno("BLKGETSIZE64 failed on configured BLOCK_LOOP",
                         loop_path, errno);
            goto out;
        }
        if (loop_size != size) {
            fprintf(stderr,
                    "%s: configured BLOCK_LOOP size is %" PRIu64
                    " bytes, expected %" PRIu64 ": '%s'\n",
                    PROGRAM, loop_size, size, loop_path);
            goto out;
        }
    }

    result = EXIT_SUCCESS;

out:
    if (result != EXIT_SUCCESS && configured) {
        if (ioctl(loop_fd, LOOP_CLR_FD, 0UL) != 0) {
            report_errno("cannot detach configured BLOCK_LOOP", loop_path,
                         errno);
        }
    }

    if (loop_fd >= 0)
        close(loop_fd);
    if (super_fd >= 0)
        close(super_fd);

    return result;
}
