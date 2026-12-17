// Configure a watchdog pretimeout before or after Android takes ownership.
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
    int fd;
    int borrowed = argc == 5 && strcmp(argv[1], "--borrow") == 0;
    if (borrowed) {
        int pid = parse_number(argv[2]);
        int original = parse_number(argv[3]);
        if (pid <= 0 || original < 0)
            return 2;
        fd = borrow_watchdog(pid, original, argv[4]);
    } else if (argc == 2) {
        fd = open(argv[1], O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
        if (fd < 0)
            perror("open watchdog");
    } else {
        fputs("usage: set-pretimeout DEVICE | --borrow PID FD DEVICE\n", stderr);
        return 2;
    }

    if (fd < 0)
        return 1;
    if (borrowed) {
        int timeout, previous;
        if (ioctl(fd, WDIOC_GETTIMEOUT, &timeout) < 0 ||
            ioctl(fd, WDIOC_GETPRETIMEOUT, &previous) < 0) {
            perror("read watchdog timeouts");
            close(fd);
            return 1;
        }
        if (timeout != 30) {
            fprintf(stderr, "unexpected watchdog hard timeout: %d\n", timeout);
            close(fd);
            return 1;
        }
        printf("hard_timeout=%d pretimeout_before=%d\n", timeout, previous);
    }

    struct watchdog_info info;
    int seconds = 15;
    int result = 1;
    if (ioctl(fd, WDIOC_GETSUPPORT, &info) < 0) {
        perror("WDIOC_GETSUPPORT");
    } else if (!(info.options & WDIOF_PRETIMEOUT)) {
        fputs("watchdog does not support pretimeout\n", stderr);
    } else if (ioctl(fd, WDIOC_SETPRETIMEOUT, &seconds) < 0) {
        perror("WDIOC_SETPRETIMEOUT");
    } else if (ioctl(fd, WDIOC_GETPRETIMEOUT, &seconds) < 0) {
        perror("WDIOC_GETPRETIMEOUT");
    } else if (seconds == 15) {
        if (borrowed)
            printf("pretimeout_after=%d\n", seconds);
        result = 0;
    } else {
        fprintf(stderr, "unexpected watchdog pretimeout: %d\n", seconds);
    }
    if (close(fd) < 0) {
        perror("close watchdog");
        return 1;
    }
    return result;
}
