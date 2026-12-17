// SPDX-License-Identifier: GPL-2.0-only
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <arpa/inet.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#ifndef CDC_IDLE_MS
#define CDC_IDLE_MS 20000
#endif

static int accept_ncm(void)
{
    struct sockaddr_in endpoint = {
        .sin_family = AF_INET,
        .sin_port = htons(3716),
    };
    struct sockaddr_in peer;
    socklen_t peer_size = sizeof(peer);
    int listener = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (listener < 0)
        return -1;
    int reuse = 1;
    int result = -1;
    if (setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse)) ||
        inet_pton(AF_INET, "<LAN-IP>", &endpoint.sin_addr) != 1 ||
        bind(listener, (struct sockaddr *)&endpoint, sizeof(endpoint)) ||
        listen(listener, 1))
        goto out;
    struct pollfd wait = { .fd = listener, .events = POLLIN };
    if (poll(&wait, 1, 60000) <= 0)
        goto out;
    result = accept(listener, (struct sockaddr *)&peer, &peer_size);
    if (result >= 0 && peer.sin_addr.s_addr != inet_addr("<LAN-IP>")) {
        close(result);
        result = -1;
    }
out:
    close(listener);
    return result;
}

int main(int argc, char **argv)
{
    char *end;
    unsigned long long total;
    unsigned long long copied = 0;
#ifdef TB371FC_NCM_TRACE
    const unsigned long long step = 16 * 1024 * 1024;
    unsigned long long next_report = step;
#endif
    unsigned char buffer[16384];
    struct pollfd input = { .fd = STDIN_FILENO, .events = POLLIN };

    if ((argc != 2 && (argc != 3 || strcmp(argv[2], "ncm"))) ||
        argv[1][0] < '0' || argv[1][0] > '9')
        return 2;
    errno = 0;
    total = strtoull(argv[1], &end, 10);
    if (errno || *end || !total || total > 3000000000ULL)
        return 2;
    if (argc == 3) {
        input.fd = accept_ncm();
        if (input.fd < 0) {
            fprintf(stderr, "TB371FC_ANDROID_TRANSFER_NCM_ACCEPT_FAILED\n");
            return 1;
        }
    }

    while (copied < total) {
        unsigned long long remaining = total - copied;
        size_t request = remaining < sizeof(buffer) ? (size_t)remaining : sizeof(buffer);
        int ready = poll(&input, 1, CDC_IDLE_MS);
        if (ready < 0 && errno == EINTR)
            continue;
        if (ready <= 0) {
            fprintf(stderr, "TB371FC_ANDROID_TRANSFER_STALLED bytes=%llu expected=%llu poll=%d\n",
                    copied, total, ready);
            return 1;
        }

        ssize_t count = read(input.fd, buffer, request);
        if (count < 0 && errno == EINTR)
            continue;
        if (count <= 0) {
            fprintf(stderr, "TB371FC_ANDROID_TRANSFER_CLOSED bytes=%llu expected=%llu read=%zd\n",
                    copied, total, count);
            return 1;
        }
        if (fwrite(buffer, 1, (size_t)count, stdout) != (size_t)count)
            return 1;
        copied += (unsigned long long)count;
        if (copied == (unsigned long long)count)
            fprintf(stderr, "TB371FC_ANDROID_TRANSFER_FIRST bytes=%zd\n", count);
#ifdef TB371FC_NCM_TRACE
        if (copied >= next_report || copied == total) {
            fprintf(stderr, "TB371FC_ANDROID_TRANSFER_PROGRESS bytes=%llu expected=%llu\n",
                    copied, total);
            next_report += step;
        }
#endif
    }
    return fflush(stdout) != 0;
}
