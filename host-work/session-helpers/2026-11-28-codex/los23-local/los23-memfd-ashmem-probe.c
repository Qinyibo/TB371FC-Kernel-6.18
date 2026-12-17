// SPDX-License-Identifier: GPL-2.0
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#define ASHMEM_GET_NAME _IOR(0x77, 2, char[256])
#define ASHMEM_GET_SIZE _IO(0x77, 4)
#define ASHMEM_SET_PROT_MASK _IOW(0x77, 5, unsigned long)
#define ASHMEM_GET_PROT_MASK _IO(0x77, 6)
#define ASHMEM_GET_FILE_ID _IOR(0x77, 11, unsigned long)

int main(void)
{
    static const char name[] = "tb371fc-memfd-probe";
    unsigned char received[256];
    unsigned long file_id = 0;
    struct stat stat_result;
    bool passed = true;
    long page = sysconf(_SC_PAGESIZE);
    int fd = memfd_create(name, MFD_CLOEXEC | MFD_ALLOW_SEALING);
    if (fd < 0 || page <= 0 || ftruncate(fd, page) == -1) {
        perror("create and size memfd");
        return 1;
    }

    int size = ioctl(fd, ASHMEM_GET_SIZE);
    printf("memfd size=%d expected=%ld\n", size, page);
    passed &= size == page;

    memset(received, 0xa5, sizeof(received));
    int result = ioctl(fd, ASHMEM_GET_NAME, received);
    bool name_ok = result == 0 && !memcmp(name, received, sizeof(name)) &&
                   received[sizeof(name)] == 0xa5;
    printf("memfd name ioctl=%d exact_nul_termination=%d\n", result, name_ok);
    passed &= name_ok;

    result = ioctl(fd, ASHMEM_GET_FILE_ID, &file_id);
    bool id_ok = result == 0 && fstat(fd, &stat_result) == 0 &&
                 file_id == stat_result.st_ino;
    printf("memfd file ID ioctl=%d matches_inode=%d\n", result, id_ok);
    passed &= id_ok;

    int old_prot = ioctl(fd, ASHMEM_GET_PROT_MASK);
    result = ioctl(fd, ASHMEM_SET_PROT_MASK, PROT_READ);
    int new_prot = ioctl(fd, ASHMEM_GET_PROT_MASK);
    int seals = fcntl(fd, F_GET_SEALS);
    bool seal_ok = old_prot >= 0 && (old_prot & PROT_WRITE) &&
                   result == 0 && new_prot >= 0 && !(new_prot & PROT_WRITE) &&
                   seals >= 0 && (seals & F_SEAL_FUTURE_WRITE);
    printf("memfd protection old=%d set=%d new=%d seal=%d\n",
           old_prot, result, new_prot, seal_ok);
    passed &= seal_ok;
    close(fd);

    fd = open("/dev", O_TMPFILE | O_RDWR | O_CLOEXEC, 0600);
    if (fd < 0) {
        perror("anonymous ordinary tmpfs file");
        return 1;
    }
    errno = 0;
    result = ioctl(fd, ASHMEM_GET_SIZE);
    int ioctl_errno = errno;
    close(fd);
    printf("ordinary tmpfs size ioctl=%d errno=%d expected=%d\n",
           result, ioctl_errno, ENOTTY);
    passed &= result == -1 && ioctl_errno == ENOTTY;
    return passed ? 0 : 1;
}
