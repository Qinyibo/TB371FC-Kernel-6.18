// Configure the diagnostic pretimeout and release the device to Android watchdogd.
#include <fcntl.h>
#include <linux/watchdog.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 2)
        return 2;

    int fd = open(argv[1], O_WRONLY | O_CLOEXEC | O_NOFOLLOW);
    if (fd < 0) {
        perror("open watchdog");
        return 1;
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
