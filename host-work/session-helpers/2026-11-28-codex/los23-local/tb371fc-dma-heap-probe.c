#include <drm/drm.h>
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

static int check_mapping(int buffer, size_t length)
{
    unsigned char *bytes = mmap(NULL, length, PROT_READ | PROT_WRITE, MAP_SHARED, buffer, 0);
    if (bytes == MAP_FAILED)
        return -1;

    struct dma_buf_sync sync = { .flags = DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE };
    int result = ioctl(buffer, DMA_BUF_IOCTL_SYNC, &sync);
    if (result == 0) {
        memset(bytes, 0x5a, length);
        sync.flags = DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE;
        result = ioctl(buffer, DMA_BUF_IOCTL_SYNC, &sync);
    }
    if (result == 0) {
        sync.flags = DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ;
        result = ioctl(buffer, DMA_BUF_IOCTL_SYNC, &sync);
    }
    if (result == 0) {
        size_t i = 0;
        while (i < length && bytes[i] == 0x5a)
            i++;
        sync.flags = DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ;
        result = ioctl(buffer, DMA_BUF_IOCTL_SYNC, &sync);
        if (result == 0 && i != length) {
            errno = EIO;
            result = -1;
        }
    }
    int saved_errno = errno;
    munmap(bytes, length);
    errno = saved_errno;
    return result;
}

static int check_heap(int heap, int render, size_t length)
{
    struct dma_heap_allocation_data allocation = {
        .len = length,
        .fd_flags = O_RDWR | O_CLOEXEC,
    };
    if (ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &allocation) < 0) {
        perror("DMA_HEAP_IOCTL_ALLOC");
        return 1;
    }

    int result = 0;
    if (check_mapping(allocation.fd, length) < 0) {
        perror("DMA-BUF CPU mapping, sync or readback");
        result = 1;
    } else {
        struct drm_prime_handle prime = { .fd = allocation.fd };
        if (ioctl(render, DRM_IOCTL_PRIME_FD_TO_HANDLE, &prime) < 0) {
            perror("DRM_IOCTL_PRIME_FD_TO_HANDLE");
            result = 1;
        } else {
            struct drm_gem_close gem = { .handle = prime.handle };
            if (ioctl(render, DRM_IOCTL_GEM_CLOSE, &gem) < 0) {
                perror("DRM_IOCTL_GEM_CLOSE");
                result = 1;
            } else {
                printf("%zu bytes: allocated, CPU readback passed, MSM PRIME import passed\n", length);
            }
        }
    }
    close(allocation.fd);
    return result;
}

int main(int argc, char **argv)
{
    if (argc == 2 && strcmp(argv[1], "--as-system") == 0) {
        if (setgroups(0, NULL) < 0 || setgid(1003) < 0 || setuid(1000) < 0) {
            perror("drop to system:graphics");
            return 1;
        }
    } else if (argc != 1) {
        fprintf(stderr, "usage: %s [--as-system]\n", argv[0]);
        return 2;
    }
    printf("uid=%u gid=%u\n", (unsigned int)geteuid(), (unsigned int)getegid());

    const char *heap_node = "/dev/dma_heap/system";
    const char *render_node = "/dev/dri/renderD128";
    int heap = open(heap_node, O_RDONLY | O_CLOEXEC);
    if (heap < 0) {
        perror(heap_node);
        return 1;
    }
    int render = open(render_node, O_RDWR | O_CLOEXEC);
    if (render < 0) {
        perror(render_node);
        close(heap);
        return 1;
    }

    int result = check_heap(heap, render, 128u * 128u * 4u);
    result |= check_heap(heap, render, 2944u * 1840u * 4u);
    close(render);
    close(heap);
    return result;
}
