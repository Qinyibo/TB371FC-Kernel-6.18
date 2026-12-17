/* Attach a verified host image on the dedicated USB NCM link. */
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/nbd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#define HOST "<LAN-IP>"
#define TABLET "<LAN-IP>"
#define BLOCK_SIZE 4096

int main(int argc, char **argv)
{
    if (argc == 3 && !strcmp(argv[1], "--disconnect")) {
        int fd = open(argv[2], O_RDONLY | O_CLOEXEC);
        if (fd < 0 || ioctl(fd, NBD_DISCONNECT) < 0) {
            perror("NBD disconnect");
            return 1;
        }
        close(fd);
        return 0;
    }
    char *end;
    if (argc != 4) {
        fprintf(stderr, "usage: nbd-attach device port bytes | --disconnect device\n");
        return 2;
    }
    unsigned long port = strtoul(argv[2], &end, 10);
    if (!port || port > 65535 || *end)
        return 2;
    errno = 0;
    unsigned long bytes = strtoul(argv[3], &end, 10);
    if (errno || !bytes || *end || bytes % BLOCK_SIZE)
        return 2;

    struct sockaddr_in host = {.sin_family = AF_INET, .sin_port = htons(port)};
    struct sockaddr_in tablet = {.sin_family = AF_INET};
    inet_pton(AF_INET, HOST, &host.sin_addr);
    inet_pton(AF_INET, TABLET, &tablet.sin_addr);
    int fd = open(argv[1], O_RDWR | O_CLOEXEC);
    int sock = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0 || sock < 0 || bind(sock, (void *)&tablet, sizeof(tablet)) < 0) {
        perror("NBD open or bind");
        return 1;
    }
    if (connect(sock, (void *)&host, sizeof(host)) < 0) {
        perror("NBD connect");
        return 1;
    }
    if (ioctl(fd, NBD_SET_SOCK, sock) < 0 ||
        ioctl(fd, NBD_SET_BLKSIZE, BLOCK_SIZE) < 0 ||
        ioctl(fd, NBD_SET_SIZE_BLOCKS, bytes / BLOCK_SIZE) < 0 ||
        ioctl(fd, NBD_SET_FLAGS, NBD_FLAG_HAS_FLAGS | NBD_FLAG_READ_ONLY) < 0 ||
        ioctl(fd, NBD_SET_TIMEOUT, 20UL) < 0) {
        perror("NBD configure");
        ioctl(fd, NBD_CLEAR_SOCK);
        return 1;
    }
    int status = ioctl(fd, NBD_DO_IT);
    if (status < 0)
        perror("NBD session ended");
    ioctl(fd, NBD_CLEAR_SOCK);
    return status < 0;
}
