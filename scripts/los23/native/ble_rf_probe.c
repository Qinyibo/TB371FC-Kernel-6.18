#include <errno.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

#ifndef AF_BLUETOOTH
#define AF_BLUETOOTH 31
#endif
#define BTPROTO_HCI 1
#define HCI_CHANNEL_USER 1
#define HCIDEVDOWN _IOW('H', 202, int)

struct sockaddr_hci {
    sa_family_t hci_family;
    unsigned short hci_dev;
    unsigned short hci_channel;
};

static int hci_cmd(int fd, uint16_t op, const uint8_t *p, uint8_t plen) {
    uint8_t cmd[260];
    cmd[0] = 0x01;
    cmd[1] = op & 0xFF;
    cmd[2] = (op >> 8) & 0xFF;
    cmd[3] = plen;
    if (plen && p) memcpy(cmd + 4, p, plen);
    if (write(fd, cmd, 4 + plen) != 4 + plen) return -1;
    struct pollfd pfd = {.fd = fd, .events = POLLIN};
    for (int i = 0; i < 20; i++) {
        if (poll(&pfd, 1, 200) <= 0) break;
        uint8_t buf[512];
        ssize_t n = read(fd, buf, sizeof(buf));
        if (n >= 7 && buf[0] == 0x04 && buf[1] == 0x0E &&
            buf[4] == (op & 0xFF) && buf[5] == ((op >> 8) & 0xFF)) {
            return buf[6];
        }
    }
    return -2;
}

int main(void) {
    int ctl = socket(AF_BLUETOOTH, SOCK_RAW, BTPROTO_HCI);
    if (ctl >= 0) { ioctl(ctl, HCIDEVDOWN, 0); close(ctl); }

    int fd = socket(AF_BLUETOOTH, SOCK_RAW, BTPROTO_HCI);
    if (fd < 0) { perror("socket(AF_BLUETOOTH)"); return 1; }
    struct sockaddr_hci a = {.hci_family = AF_BLUETOOTH, .hci_dev = 0, .hci_channel = HCI_CHANNEL_USER};
    if (bind(fd, (struct sockaddr *)&a, sizeof(a)) < 0) { perror("bind(HCI_CHANNEL_USER)"); close(fd); return 2; }

    printf("NETNS_AF_BLUETOOTH_OK=1\n");
    printf("HCI_Reset=%d\n", hci_cmd(fd, 0x0C03, NULL, 0));
    uint8_t le_host[2] = {0x01, 0x00};
    printf("HCI_Write_LE_Host_Support=%d\n", hci_cmd(fd, 0x0C6D, le_host, 2));
    uint8_t evmask[8] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x3F};
    printf("HCI_Set_Event_Mask=%d\n", hci_cmd(fd, 0x0C01, evmask, 8));
    uint8_t le_evmask[8] = {0xFF, 0xFF, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
    printf("HCI_LE_Set_Event_Mask=%d\n", hci_cmd(fd, 0x2001, le_evmask, 8));
    uint8_t sp[7] = {0x00, 0x10, 0x00, 0x10, 0x00, 0x00, 0x00};
    printf("HCI_LE_Set_Scan_Parameters=%d\n", hci_cmd(fd, 0x200B, sp, 7));
    uint8_t se[2] = {0x01, 0x00};
    printf("HCI_LE_Set_Scan_Enable=%d\n", hci_cmd(fd, 0x200C, se, 2));

    uint8_t seen[128][6];
    int unique = 0, total_adv = 0, rssi_min = 127, rssi_max = -128;
    struct timespec t0, now;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    for (;;) {
        clock_gettime(CLOCK_MONOTONIC, &now);
        if ((now.tv_sec - t0.tv_sec) * 1000 + (now.tv_nsec - t0.tv_nsec) / 1000000 >= 5000) break;
        struct pollfd pfd = {.fd = fd, .events = POLLIN};
        if (poll(&pfd, 1, 200) <= 0) continue;
        uint8_t buf[512];
        ssize_t n = read(fd, buf, sizeof(buf));
        if (n >= 14 && buf[0] == 0x04 && buf[1] == 0x3E && (buf[3] == 0x02 || buf[3] == 0x0D)) {
            total_adv++;
            int8_t rssi = (int8_t)buf[n - 1];
            if (rssi < rssi_min) rssi_min = rssi;
            if (rssi > rssi_max) rssi_max = rssi;
            const uint8_t *addr = (buf[3] == 0x02) ? &buf[7] : &buf[8];
            int found = 0;
            for (int i = 0; i < unique; i++) {
                if (memcmp(seen[i], addr, 6) == 0) { found = 1; break; }
            }
            if (!found && unique < 128) {
                memcpy(seen[unique++], addr, 6);
            }
        }
    }
    uint8_t sd[2] = {0x00, 0x00};
    hci_cmd(fd, 0x200C, sd, 2);
    printf("BLE_ADV_PACKETS=%d UNIQUE_DEVICES=%d RSSI_MIN=%d RSSI_MAX=%d\n",
           total_adv, unique, total_adv ? rssi_min : 0, total_adv ? rssi_max : 0);
    close(fd);
    return 0;
}
