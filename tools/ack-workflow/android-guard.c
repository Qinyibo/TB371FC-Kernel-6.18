#define _GNU_SOURCE
#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/mount.h>
#include <linux/fs.h>
#include <linux/loop.h>
#include <linux/reboot.h>
#include <poll.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysmacros.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#ifndef TB371FC_RETURN_AT
#error Set TB371FC_RETURN_AT to the intended return time in seconds since boot
#endif

static long seconds(void)
{
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now))
        return 0;
    return now.tv_sec;
}

static int block_name(const char *name)
{
    if (strncmp(name, "sd", 2) || !islower((unsigned char)name[2]))
        return 0;
    name += 2;
    while (islower((unsigned char)*name))
        ++name;
    while (isdigit((unsigned char)*name))
        ++name;
    return *name == '\0';
}

static int make_block_node(const char *name, const char *path)
{
    char attr[96];
    unsigned int major_no, minor_no;
    if (snprintf(attr, sizeof(attr), "/sys/class/block/%s/dev", name) >= (int)sizeof(attr))
        return -1;
    FILE *input = fopen(attr, "r");
    if (!input)
        return -1;
    int parsed = fscanf(input, "%u:%u", &major_no, &minor_no);
    fclose(input);
    if (parsed != 2)
        return -1;
    return mknod(path, S_IFBLK | 0600, makedev(major_no, minor_no));
}

static int validate_data_partition(const char *name, const char *partname, int partno,
                                   uint64_t bytes)
{
    static const char node[] = "/dev/tb371fc-ufs-guard";
    char path[96], line[256], expected[64];
    snprintf(path, sizeof(path), "/sys/block/sda/%s/partition", name);
    FILE *input = fopen(path, "r");
    if (!input)
        return -1;
    int number;
    int match = fscanf(input, "%d", &number) == 1 && number == partno;
    fclose(input);
    if (!match)
        return -1;

    snprintf(path, sizeof(path), "/sys/block/sda/%s/uevent", name);
    input = fopen(path, "r");
    if (!input)
        return -1;
    snprintf(expected, sizeof(expected), "PARTNAME=%s\n", partname);
    match = 0;
    while (fgets(line, sizeof(line), input))
        match |= !strcmp(line, expected);
    fclose(input);
    if (!match || make_block_node(name, node))
        return -1;

    int fd = open(node, O_RDONLY | O_CLOEXEC);
    unlink(node);
    if (fd < 0)
        return -1;
    uint64_t size;
    int status = ioctl(fd, BLKGETSIZE64, &size);
    close(fd);
    return status == 0 && size == bytes ? 0 : -1;
}

static int lock_ufs(int persistent)
{
    static const char node[] = "/dev/tb371fc-ufs-guard";
    if (persistent &&
        (validate_data_partition("sda11", "metadata", 11, 16777216) ||
         validate_data_partition("sda15", "userdata", 15, UINT64_C(112170184704)))) {
        fprintf(stderr, "TB371FC_ANDROID_STORAGE_LAYOUT_MISMATCH\n");
        return -1;
    }
    DIR *blocks = opendir("/sys/class/block");
    if (!blocks)
        return -1;
    unsigned int disks = 0, count = 0, writable = 0;
    int rc = -1;
    struct dirent *entry;
    while ((entry = readdir(blocks)) != NULL) {
        if (!block_name(entry->d_name))
            continue;
        if (make_block_node(entry->d_name, node))
            goto done;
        int fd = open(node, O_RDONLY | O_CLOEXEC);
        unlink(node);
        if (fd < 0)
            goto done;
        /* A read-only parent also makes both data partitions read-only. */
        int allow_write = persistent && (!strcmp(entry->d_name, "sda") ||
                          !strcmp(entry->d_name, "sda11") || !strcmp(entry->d_name, "sda15"));
        int read_only = 1;
        int status = allow_write ? 0 : ioctl(fd, BLKROSET, &read_only);
        if (!status)
            status = ioctl(fd, BLKROGET, &read_only);
        close(fd);
        if (status || !!read_only == allow_write)
            goto done;
        writable += allow_write;
        ++count;
        if (strlen(entry->d_name) == 3 && entry->d_name[2] >= 'a' && entry->d_name[2] <= 'f')
            disks |= 1U << (entry->d_name[2] - 'a');
    }
    if (disks == 0x3f && persistent && writable == 3) {
        printf("TB371FC_ANDROID_STORAGE_PERSISTENT disks=6 block_nodes=%u ro=%u metadata=sda11 userdata=sda15\n",
               count, count - writable);
        rc = 0;
    } else if (disks == 0x3f && !persistent) {
        printf("TB371FC_ANDROID_STORAGE_RO disks=6 block_nodes=%u\n", count);
        rc = 0;
    }
done:
    closedir(blocks);
    return rc;
}

static void send_line(int tty, const char *line, size_t length)
{
    long deadline = seconds() + 2;
    while (length && seconds() < deadline) {
        ssize_t n = write(tty, line, length);
        if (n > 0) {
            line += n;
            length -= (size_t)n;
        } else if (errno == EAGAIN || errno == EINTR) {
            struct pollfd fd = {.fd = tty, .events = POLLOUT};
            poll(&fd, 1, 100);
        } else {
            break;
        }
    }
}

static void report_reboot(int tty, int kmsg, const char *stage, pid_t pid, int code)
{
    char line[128];
    snprintf(line, sizeof(line), "TB371FC_ANDROID_REBOOT_%s pid=%ld code=%d\n",
             stage, (long)pid, code);
    if (kmsg >= 0)
        dprintf(kmsg, "<4>%s", line);
    send_line(tty, line, strlen(line));
}

static void report_reboot_stack(int tty, int kmsg, pid_t child, const char *entry)
{
    char path[64];
    snprintf(path, sizeof(path), "/proc/%ld/%s", (long)child, entry);
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        report_reboot(tty, kmsg, entry, child, -errno);
        return;
    }
    char stack[1024];
    ssize_t size = read(fd, stack, sizeof(stack));
    int error = errno;
    close(fd);
    report_reboot(tty, kmsg, entry, child, size < 0 ? -error : (int)size);
    if (size > 0) {
        if (kmsg >= 0)
            dprintf(kmsg, "<4>TB371FC_ANDROID_REBOOT_DETAIL pid=%ld %s=%.*s\n",
                    (long)child, entry, (int)size, stack);
        send_line(tty, stack, (size_t)size);
    }
}

static int reboot_bootloader(int tty, int kmsg)
{
    static const char command[] = "bootloader";
    pid_t child = fork();
    if (child < 0) {
        report_reboot(tty, kmsg, "FORK_FAILED", getpid(), -errno);
        return -1;
    }
    if (child == 0) {
        report_reboot(tty, kmsg, "SYSCALL_ENTER", getpid(), 0);
        long result = syscall(SYS_reboot, LINUX_REBOOT_MAGIC1, LINUX_REBOOT_MAGIC2,
                              LINUX_REBOOT_CMD_RESTART2, command);
        report_reboot(tty, kmsg, "SYSCALL_RETURN", getpid(), result < 0 ? -errno : (int)result);
        _exit(1);
    }

    long deadline = seconds() + 5;
    while (seconds() < deadline) {
        int status;
        pid_t observed = waitpid(child, &status, WNOHANG);
        if (observed == child) {
            report_reboot(tty, kmsg, "CHILD_EXIT", child, status);
            return -1;
        }
        if (observed < 0 && errno != EINTR) {
            report_reboot(tty, kmsg, "WAIT_FAILED", child, -errno);
            return -1;
        }
        usleep(100000);
    }
    report_reboot(tty, kmsg, "STILL_RUNNING", child, 0);
    report_reboot_stack(tty, kmsg, child, "wchan");
    report_reboot_stack(tty, kmsg, child, "stack");
    return -1;
}

static int relay(void)
{
    int log = open("/dev/kmsg", O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    int tty = open("/dev/ttyGS0", O_WRONLY | O_NOCTTY | O_NONBLOCK | O_CLOEXEC);
    if (log < 0 || tty < 0 || lseek(log, 0, SEEK_END) < 0)
        return -1;
    int ready = open("/dev/tb371fc-relay-ready", O_CREAT | O_WRONLY | O_CLOEXEC, 0600);
    if (ready < 0)
        return -1;
    close(ready);
    int kmsg = open("/dev/kmsg", O_WRONLY | O_NONBLOCK | O_CLOEXEC);
    long deadline = TB371FC_RETURN_AT;
    const char *reason = "deadline";
    if (kmsg >= 0)
        dprintf(kmsg, "<6>TB371FC_ANDROID_RETURN_ARMED uptime=%ld deadline=%ld\n",
                seconds(), deadline);
    struct pollfd fd = {.fd = log, .events = POLLIN};
    while (seconds() < deadline) {
        if (poll(&fd, 1, 200) <= 0)
            continue;
        char record[8192];
        ssize_t n = read(log, record, sizeof(record) - 1);
        if (n < 0 && (errno == EACCES || errno == EPERM)) {
            /* ttyGS0 is the kernel console after handoff. Stop polling the denied fd. */
            close(log);
            fd.fd = -1;
        }
        if (n <= 0)
            continue;
        record[n] = '\0';
        char *message = strchr(record, ';');
        if (!message)
            continue;
        ++message;
        if (strstr(message, "TB371FC-LINUX618-DIAG:") || strstr(message, "TB371FC-LINUX618-DIAG:") || strstr(message, "init:") || strstr(message, "fs_mgr") ||
            strstr(message, "EXT4-fs (loop0)") || strstr(message, "TB371FC_ANDROID_") ||
            strstr(message, "TB371FC_NATIVE_"))
            send_line(tty, message, strlen(message));
        if (            strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_FAIL") ||
            strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_PREPARE_FAIL") ||
            strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_HANDOFF_FAIL")) {
            long early = seconds() + 8;
            if (early < deadline) {
                deadline = early;
                reason = "handoff-failed";
            }
        }
    }
    if (kmsg >= 0)
        dprintf(kmsg, "<4>TB371FC_ANDROID_RETURN reason=%s uptime=%ld deadline=%ld\n",
                reason, seconds(), deadline);
    return reboot_bootloader(tty, kmsg);
}

static int handoff(void)
{
    /* Keep the relay and watchdog in the original mount namespace. */
    if (unshare(CLONE_NEWNS) ||
        mount(NULL, "/", NULL, MS_REC | MS_PRIVATE, NULL) ||
        umount2("/sys", MNT_DETACH) ||
        umount2("/proc", MNT_DETACH))
        return -1;
    execl("/android-init", "init", (char *)NULL);
    return -1;
}

int main(int argc, char *argv[])
{
    if (argc == 2 && (!strcmp(argv[1], "prepare") || !strcmp(argv[1], "prepare-persistent"))) {
        if (lock_ufs(!strcmp(argv[1], "prepare-persistent"))) {
            perror("TB371FC_ANDROID_PREPARE_FAIL");
            return 1;
        }
        return 0;
    }
    if (argc == 2 && !strcmp(argv[1], "handoff")) {
        handoff();
        perror("TB371FC_ANDROID_FIRSTSTAGE_HANDOFF_FAIL");
    }
    if (argc == 2 && !strcmp(argv[1], "relay")) {
        relay();
        perror("TB371FC_ANDROID_RELAY_FAIL");
    }
    return 1;
}
