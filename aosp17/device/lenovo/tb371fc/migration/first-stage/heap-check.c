// SPDX-License-Identifier: Apache-2.0
// Diagnostic only. Never request a secure heap or submit DMA.
#include <err.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/dma-heap.h>
#include <linux/ion.h>
#include <linux/ion_4.19.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(void) {
    int ion = open("/dev/ion", O_RDWR | O_CLOEXEC);
    if (ion < 0) err(1, "ion open");
    struct ion_heap_query heaps = {0};
    if (ioctl(ion, ION_IOC_HEAP_QUERY, &heaps)) err(1, "ION_IOC_HEAP_QUERY");
    if (heaps.cnt) errx(1, "unexpected generic heap count %u", heaps.cnt);
    struct ion_new_allocation_data req = {.len = 4096, .heap_id_mask = ION_HEAP_SYSTEM};
    if (ioctl(ion, ION_IOC_NEW_ALLOC, &req) != -1)
        errx(1, "unexpected generic ION allocation");
    if (errno != ENODEV) err(1, "expected ENODEV");
    if (close(ion)) err(1, "ion close");
    int heap = open("/dev/dma_heap/system", O_RDONLY | O_CLOEXEC);
    if (heap < 0) err(1, "system heap open");
    struct dma_heap_allocation_data buf = {.len = 4096, .fd_flags = O_RDWR | O_CLOEXEC};
    if (ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &buf)) err(1, "DMA_HEAP_IOCTL_ALLOC");
    if (close(buf.fd) || close(heap)) err(1, "dma heap close");
    puts("generic ION heaps=0, system ION=ENODEV, dma_heap/system=4096 OK");
    return 0;
}
