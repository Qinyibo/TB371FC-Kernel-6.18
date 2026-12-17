#include <cerrno>
#include <cstdint>
#include <cstring>
#include <fcntl.h>
#include <linux/dma-heap.h>
#include <string>
#include <sys/ioctl.h>
#include <unistd.h>

class BufferAllocator {
public:
    __attribute__((visibility("hidden"))) BufferAllocator();
    __attribute__((visibility("hidden"))) int Alloc(const std::string& heap_name, size_t len, unsigned int heap_flags, size_t legacy_align);
};

BufferAllocator::BufferAllocator() {}

int BufferAllocator::Alloc(const std::string& heap_name, size_t len, unsigned int heap_flags, size_t /*legacy_align*/) {
    std::string path = "/dev/dma_heap/" + heap_name;
    int heap_fd = open(path.c_str(), O_RDONLY | O_CLOEXEC);
    if (heap_fd < 0 && heap_name == "system-uncached") {
        heap_fd = open("/dev/dma_heap/system", O_RDONLY | O_CLOEXEC);
    }
    if (heap_fd < 0) {
        return -errno;
    }
    struct dma_heap_allocation_data data;
    memset(&data, 0, sizeof(data));
    data.len = len;
    data.fd_flags = O_RDWR | O_CLOEXEC;
    data.heap_flags = heap_flags;
    int ret = ioctl(heap_fd, DMA_HEAP_IOCTL_ALLOC, &data);
    int saved = errno;
    close(heap_fd);
    if (ret < 0) {
        return -saved;
    }
    return static_cast<int>(data.fd);
}
