// SPDX-License-Identifier: Apache-2.0
// Android arm64 diagnostic. Observe the two control pages, never consume events.
#include <err.h>
#include <errno.h>
#include <limits.h>
#include <linux/bpf.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <unistd.h>

static unsigned long position(const void *page) {
    return __atomic_load_n((const unsigned long *)page, __ATOMIC_ACQUIRE);
}

int main(int argc, char **argv) {
    if (argc != 2) errx(2, "expected cpustatsd PID");
    char *end;
    long pid = strtol(argv[1], &end, 10);
    if (*end || pid <= 1 || pid > INT_MAX) errx(2, "invalid PID");
    int pfd = syscall(__NR_pidfd_open, (int)pid, 0);
    if (pfd < 0) err(1, "pidfd_open");
    enum { N = 8 };
    size_t page = getpagesize();
    const char *view[N];
    unsigned long producer[N], consumer[N];
    for (int i = 0; i < N; ++i) {
        char path[128];
        snprintf(path, sizeof(path), "/sys/fs/bpf/cpustats/map_cpustats_cpustats_ringbuf_%d", i);
        // mm/mmap.c clears VM_SHARED on a read-only fd. BPF demands it.
        // Use the default map fd, map only PROT_READ and close immediately.
        union bpf_attr a = {.pathname = (uintptr_t)path};
        int fd = syscall(__NR_bpf, BPF_OBJ_GET, &a, sizeof(a));
        if (fd < 0) err(1, "%s", path);
        struct bpf_map_info info = {0};
        union bpf_attr query = {.info = {.bpf_fd = fd, .info_len = sizeof(info),
                                         .info = (uintptr_t)&info}};
        if (syscall(__NR_bpf, BPF_OBJ_GET_INFO_BY_FD, &query, sizeof(query)) < 0)
            err(1, "map info cpu%d", i);
        if (info.type != BPF_MAP_TYPE_RINGBUF) errx(1, "not a ring buffer: %s", path);
        view[i] = mmap(NULL, page * 2, PROT_READ, MAP_SHARED, fd, 0);
        if (view[i] == MAP_FAILED) err(1, "mmap cpu%d", i);
        if (close(fd)) err(1, "close");
        consumer[i] = position(view[i]);
        producer[i] = position(view[i] + page);
    }
    printf("Observing cpustatsd pid=%ld for 60s\n", pid);
    fflush(stdout);
    struct pollfd watch = {.fd = pfd, .events = POLLIN};
    int ready = poll(&watch, 1, 60000);
    if (ready < 0) err(1, "poll");
    if (ready) errx(1, "cpustatsd exited or pidfd invalid");
    int failed = 0;
    for (int i = 0; i < N; ++i) {
        unsigned long c = position(view[i]), p = position(view[i] + page);
        printf("cpu%d consumer=%lu->%lu producer=%lu->%lu\n", i, consumer[i], c, producer[i], p);
        if (c <= consumer[i] || p <= producer[i]) failed = 1;
    }
    return failed;
}
