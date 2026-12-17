// SPDX-License-Identifier: Apache-2.0
// Pure open-source 16 KiB-aligned /dev/ion UAPI library for TB371FC QSEECom
// (replaces AOSP 17 stubbed system/memory/libion/ion.c).
#include <errno.h>
#include <fcntl.h>
#include <linux/ioctl.h>
#include <linux/types.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

struct tb_ion_allocation_data {
    __u64 len;
    __u32 heap_id_mask;
    __u32 flags;
    __u32 fd;
    __u32 unused;
};

struct tb_ion_heap_query {
    __u32 cnt;
    __u32 reserved0;
    __u64 heaps;
    __u32 reserved1;
    __u32 reserved2;
};

#define TB_ION_IOC_ALLOC      _IOWR('I', 0, struct tb_ion_allocation_data)
#define TB_ION_IOC_HEAP_QUERY _IOWR('I', 8, struct tb_ion_heap_query)

int ion_open(void) {
    int fd = open("/dev/ion", O_RDONLY | O_CLOEXEC);
    return fd < 0 ? -errno : fd;
}

int ion_close(int fd) {
    if (fd < 0) return -EINVAL;
    return close(fd) < 0 ? -errno : 0;
}

int ion_alloc_fd(int fd, size_t len, size_t align, unsigned int heap_mask,
                 unsigned int flags, int* handle_fd) {
    (void)align;
    if (fd < 0 || !handle_fd || len == 0) return -EINVAL;
    struct tb_ion_allocation_data data;
    memset(&data, 0, sizeof(data));
    data.len = (__u64)len;
    data.heap_id_mask = (__u32)heap_mask;
    data.flags = (__u32)flags;
    if (ioctl(fd, TB_ION_IOC_ALLOC, &data) < 0) return -errno;
    *handle_fd = (int)data.fd;
    return 0;
}

int ion_query_heap_cnt(int fd, int* cnt) {
    if (fd < 0 || !cnt) return -EINVAL;
    struct tb_ion_heap_query query;
    memset(&query, 0, sizeof(query));
    if (ioctl(fd, TB_ION_IOC_HEAP_QUERY, &query) < 0) return -errno;
    *cnt = (int)query.cnt;
    return 0;
}
