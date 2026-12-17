// SPDX-License-Identifier: Apache-2.0
// Device probe only. Build with Android NDK r30, API 36.
#define _GNU_SOURCE
#include <cutils/ashmem.h>
#include <err.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

enum { WORDS = 262144, BYTES = WORDS * sizeof(uint32_t) };

static void check(int ok, const char *what) {
    if (!ok) errx(1, "%s", what);
}

static uint32_t *region(int fd, int flags) {
    void *p = mmap(NULL, BYTES, PROT_READ | PROT_WRITE, flags, fd, 0);
    if (p == MAP_FAILED) err(1, "mmap");
    return p;
}

int main(void) {
    int fd = ashmem_create_region("tb371fc-probe", BYTES);
    if (fd < 0) err(1, "ashmem_create_region");
    char link[64], desc[128];
    snprintf(link, sizeof(link), "/proc/self/fd/%d", fd);
    ssize_t n = readlink(link, desc, sizeof(desc) - 1);
    if (n < 0) err(1, "readlink");
    desc[n] = 0;
    check(strncmp(desc, "/memfd:", 7) == 0, "not memfd");
    check(ashmem_get_size_region(fd) == BYTES, "libcutils size");
    // ACK mm/memfd-ashmem-shim-internal.h
    int size = ioctl(fd, _IO(0x77, 4), NULL);
    if (size < 0) err(1, "ASHMEM_GET_SIZE");
    check(size == BYTES, "ashmem size");
    uint32_t *shared = region(fd, MAP_SHARED);
    uint32_t *anon = region(-1, MAP_PRIVATE | MAP_ANONYMOUS);
    for (size_t i = 0; i < WORDS; i++) shared[i] = anon[i] = i;
    pid_t pid = fork();
    if (pid < 0) err(1, "fork");
    if (pid == 0) {
        if (munmap(shared, BYTES) != 0) err(1, "unmap inherited view");
        shared = region(fd, MAP_SHARED);
        for (size_t i = 0; i < WORDS; i++) {
            check(shared[i] == i && anon[i] == i, "child data");
            shared[i] ^= UINT32_MAX;
            anon[i] ^= UINT32_MAX;
        }
        _exit(0);
    }
    int status;
    if (waitpid(pid, &status, 0) < 0) err(1, "waitpid");
    check(WIFEXITED(status) && WEXITSTATUS(status) == 0, "child failed");
    for (size_t i = 0; i < WORDS; i++) {
        check(shared[i] == ((uint32_t)i ^ UINT32_MAX), "shared data");
        check(anon[i] == i, "private data");
    }
    if (munmap(shared, BYTES) || munmap(anon, BYTES) || close(fd)) err(1, "cleanup");
    printf("%zu-bit %s ASHMEM_GET_SIZE=%d shared-rw=ok anonymous-cow=ok\n",
           8 * sizeof(void *), desc, size);
    return 0;
}
