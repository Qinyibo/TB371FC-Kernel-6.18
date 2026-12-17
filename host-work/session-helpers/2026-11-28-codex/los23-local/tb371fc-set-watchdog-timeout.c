// Borrow watchdogd's /dev/watchdog descriptor through pidfd_getfd and change
// the effective hard timeout, then leave the device exactly as found.
//
// The sysfs attributes timeout/pretimeout are mode 0444, so the only way in is
// the descriptor the userspace feeder already owns.  Nothing here disables the
// watchdog, changes nowayout, or stops the feeder.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <linux/watchdog.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static int parse_number(const char *text)
{
    char *end;
    errno = 0;
    long value = strtol(text, &end, 10);
    if (errno || end == text || *end || value < 0 || value > INT_MAX)
        return -1;
    return (int)value;
}

static int borrow_watchdog(int pid, int original, const char *device)
{
    struct stat expected, actual;

    if (stat(device, &expected) < 0 || !S_ISCHR(expected.st_mode)) {
        fputs("expected watchdog character device is unavailable\n", stderr);
        return -1;
    }

    int pidfd = syscall(SYS_pidfd_open, pid, 0);
    if (pidfd < 0) {
        perror("pidfd_open");
        return -1;
    }
    int fd = syscall(SYS_pidfd_getfd, pidfd, original, 0);
    if (fd < 0)
        perror("pidfd_getfd");
    close(pidfd);
    if (fd < 0)
        return -1;

    if (fstat(fd, &actual) < 0 || !S_ISCHR(actual.st_mode) ||
        actual.st_rdev != expected.st_rdev) {
        fputs("borrowed descriptor is not the expected watchdog\n", stderr);
        close(fd);
        return -1;
    }
    return fd;
}

int main(int argc, char **argv)
{
    int wanted = -1;
    int i;

    /* --borrow PID FD DEVICE --timeout N */
    if (argc < 5 || strcmp(argv[1], "--borrow") != 0) {
        fprintf(stderr, "usage: %s --borrow PID FD DEVICE [--timeout N]\n", argv[0]);
        return 2;
    }
    int pid = parse_number(argv[2]);
    int original = parse_number(argv[3]);
    if (pid <= 0 || original < 0)
        return 2;
    for (i = 5; i + 1 < argc; i++)
        if (strcmp(argv[i], "--timeout") == 0)
            wanted = parse_number(argv[i + 1]);

    int fd = borrow_watchdog(pid, original, argv[4]);
    if (fd < 0)
        return 1;

    struct watchdog_info info;
    memset(&info, 0, sizeof(info));
    if (ioctl(fd, WDIOC_GETSUPPORT, &info) == 0) {
        printf("options=0x%08x fw=%u identity=%.32s\n",
               info.options, info.firmware_version, (char *)info.identity);
    } else {
        printf("GETSUPPORT failed: %s\n", strerror(errno));
    }

    int before = -1, pre_before = -1;
    if (ioctl(fd, WDIOC_GETTIMEOUT, &before) < 0) {
        perror("WDIOC_GETTIMEOUT");
        close(fd);
        return 1;
    }
    if (ioctl(fd, WDIOC_GETPRETIMEOUT, &pre_before) < 0)
        pre_before = -1;
    printf("timeout_before=%d pretimeout_before=%d\n", before, pre_before);

    if (wanted > 0) {
        int set = wanted;
        if (ioctl(fd, WDIOC_SETTIMEOUT, &set) < 0) {
            printf("SETTIMEOUT(%d) failed: %s (errno=%d)\n", wanted, strerror(errno), errno);
        } else {
            printf("SETTIMEOUT(%d) accepted, driver value=%d\n", wanted, set);
        }
    }

    /* keep the same device alive: one keepalive proves the descriptor still works */
    int ping = 0;
    if (ioctl(fd, WDIOC_KEEPALIVE, &ping) < 0)
        printf("KEEPALIVE failed: %s\n", strerror(errno));
    else
        printf("keepalive=ok\n");

    int after = -1, pre_after = -1;
    if (ioctl(fd, WDIOC_GETTIMEOUT, &after) == 0)
        printf("timeout_after=%d\n", after);
    else
        printf("timeout_after=err(%s)\n", strerror(errno));
    if (ioctl(fd, WDIOC_GETPRETIMEOUT, &pre_after) == 0)
        printf("pretimeout_after=%d\n", pre_after);
    else
        printf("pretimeout_after=err(%s)\n", strerror(errno));

    close(fd);
    return 0;
}
