/*
 * Minimal Android 16 Stable AIDL Bluetooth HCI HAL (btlinux / HCI_CHANNEL_USER)
 * for Lenovo TB371FC (QCA6390 / ACK 6.18.65).
 *
 * Implements:
 *   Service:   android.hardware.bluetooth.IBluetoothHci/default
 *   Interface: android.hardware.bluetooth.IBluetoothHci (VINTF stability, v1)
 *   Hash:      f0eb2eb6d3b970cef8fb1b6e22c4ec39a4da5119
 *
 * Talks directly to Linux kernel hci0 via AF_BLUETOOTH / HCI_CHANNEL_USER.
 */

#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#include <android/binder_ibinder.h>
#include <android/binder_manager.h>
#include <android/binder_parcel.h>
#include <android/binder_process.h>
#include <android/binder_stability.h>
#include <android/binder_status.h>
#include <android/log.h>

#define LOG_TAG "btlinux_aidl_hal"
#define ALOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define ALOGW(...) __android_log_print(ANDROID_LOG_WARN, LOG_TAG, __VA_ARGS__)
#define ALOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

/* AIDL interface descriptors & metadata (android.hardware.bluetooth v1) */
#define BT_HCI_SERVICE_NAME "android.hardware.bluetooth.IBluetoothHci/default"
#define BT_HCI_DESCRIPTOR   "android.hardware.bluetooth.IBluetoothHci"
#define BT_CB_DESCRIPTOR    "android.hardware.bluetooth.IBluetoothHciCallbacks"
#define BT_INTERFACE_VER    1
#define BT_INTERFACE_HASH   "f0eb2eb6d3b970cef8fb1b6e22c4ec39a4da5119"

/* IBluetoothHci transaction codes (alphabetical order in frozen v1 AIDL) */
enum {
    TX_CLOSE            = FIRST_CALL_TRANSACTION + 0, /* 1 */
    TX_INITIALIZE       = FIRST_CALL_TRANSACTION + 1, /* 2 */
    TX_SEND_ACL_DATA    = FIRST_CALL_TRANSACTION + 2, /* 3 */
    TX_SEND_HCI_COMMAND = FIRST_CALL_TRANSACTION + 3, /* 4 */
    TX_SEND_ISO_DATA    = FIRST_CALL_TRANSACTION + 4, /* 5 */
    TX_SEND_SCO_DATA    = FIRST_CALL_TRANSACTION + 5, /* 6 */
    TX_GET_IFACE_HASH   = FIRST_CALL_TRANSACTION + 16777213, /* 16777214 */
    TX_GET_IFACE_VER    = FIRST_CALL_TRANSACTION + 16777214, /* 16777215 */
};

/* IBluetoothHciCallbacks transaction codes (alphabetical order in frozen v1 AIDL) */
enum {
    CB_ACL_DATA_RECEIVED       = FIRST_CALL_TRANSACTION + 0, /* 1 */
    CB_HCI_EVENT_RECEIVED      = FIRST_CALL_TRANSACTION + 1, /* 2 */
    CB_INITIALIZATION_COMPLETE = FIRST_CALL_TRANSACTION + 2, /* 3 */
    CB_ISO_DATA_RECEIVED       = FIRST_CALL_TRANSACTION + 3, /* 4 */
    CB_SCO_DATA_RECEIVED       = FIRST_CALL_TRANSACTION + 4, /* 5 */
};

/* android.hardware.bluetooth.Status */
enum {
    BT_STATUS_SUCCESS                       = 0,
    BT_STATUS_ALREADY_INITIALIZED           = 1,
    BT_STATUS_UNABLE_TO_OPEN_INTERFACE      = 2,
    BT_STATUS_HARDWARE_INITIALIZATION_ERROR = 3,
    BT_STATUS_UNKNOWN                       = 4,
};

/* Linux Bluetooth HCI socket definitions */
#ifndef AF_BLUETOOTH
#define AF_BLUETOOTH 31
#endif
#define BTPROTO_HCI       1
#define HCI_CHANNEL_RAW   0
#define HCI_CHANNEL_USER  1
#define HCIDEVDOWN        _IOW('H', 202, int)

#define HCI_PKT_CMD 0x01
#define HCI_PKT_ACL 0x02
#define HCI_PKT_SCO 0x03
#define HCI_PKT_EVT 0x04
#define HCI_PKT_ISO 0x05

struct sockaddr_hci {
    sa_family_t    hci_family;
    unsigned short hci_dev;
    unsigned short hci_channel;
};

/* Linux rfkill definitions */
#define RFKILL_TYPE_BLUETOOTH 2
#define RFKILL_OP_ADD         0
#define RFKILL_OP_CHANGE      2

struct rfkill_event {
    uint32_t idx;
    uint8_t  type;
    uint8_t  op;
    uint8_t  soft;
    uint8_t  hard;
} __attribute__((packed));

/* Byte array helper for AParcel_readByteArray */
struct byte_buf {
    uint8_t *data;
    int32_t  len;
};

static bool byte_buf_allocator(void *arrayData, int32_t length, int8_t **outBuffer) {
    struct byte_buf *b = (struct byte_buf *)arrayData;
    b->data = NULL;
    b->len = length;
    if (length < 0) {
        *outBuffer = NULL;
        return true;
    }
    if (length == 0) {
        *outBuffer = NULL;
        return true;
    }
    b->data = (uint8_t *)malloc((size_t)length);
    if (!b->data) {
        *outBuffer = NULL;
        return false;
    }
    *outBuffer = (int8_t *)b->data;
    return true;
}

/* Global HAL state */
static pthread_mutex_t g_lock = PTHREAD_MUTEX_INITIALIZER;
static int             g_hci_fd = -1;
static int             g_stop_efd = -1;
static bool            g_reader_running = false;
static pthread_t       g_reader_thread;
static AIBinder       *g_cb_binder = NULL;
static AIBinder_Class *g_hci_class = NULL;
static AIBinder_Class *g_cb_class = NULL;
static AIBinder_DeathRecipient *g_death_recipient = NULL;

static void unblock_bt_rfkill(void) {
    int fd = open("/dev/rfkill", O_RDWR | O_NONBLOCK);
    if (fd < 0) {
        ALOGW("open(/dev/rfkill) failed: %s (non-fatal)", strerror(errno));
        return;
    }
    struct rfkill_event ev;
    while (read(fd, &ev, sizeof(ev)) == (ssize_t)sizeof(ev)) {
        if (ev.op == RFKILL_OP_ADD && ev.type == RFKILL_TYPE_BLUETOOTH && ev.soft != 0) {
            struct rfkill_event req = {
                .idx  = ev.idx,
                .type = RFKILL_TYPE_BLUETOOTH,
                .op   = RFKILL_OP_CHANGE,
                .soft = 0,
                .hard = 0,
            };
            if (write(fd, &req, sizeof(req)) < 0) {
                ALOGW("rfkill unblock idx=%u failed: %s", ev.idx, strerror(errno));
            } else {
                ALOGI("rfkill unblocked bt idx=%u", ev.idx);
            }
        }
    }
    close(fd);
}

static void ensure_hci_down(int dev_id) {
    int ctl = socket(AF_BLUETOOTH, SOCK_RAW, BTPROTO_HCI);
    if (ctl < 0)
        return;
    (void)ioctl(ctl, HCIDEVDOWN, dev_id);
    close(ctl);
}

static int open_hci_user_channel(int dev_id) {
    unblock_bt_rfkill();
    ensure_hci_down(dev_id);

    for (int attempt = 0; attempt < 20; attempt++) {
        int fd = socket(AF_BLUETOOTH, SOCK_RAW | SOCK_CLOEXEC, BTPROTO_HCI);
        if (fd < 0) {
            ALOGE("socket(AF_BLUETOOTH) failed: %s", strerror(errno));
            return -1;
        }
        struct sockaddr_hci addr;
        memset(&addr, 0, sizeof(addr));
        addr.hci_family = AF_BLUETOOTH;
        addr.hci_dev = (unsigned short)dev_id;
        addr.hci_channel = HCI_CHANNEL_USER;

        if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) == 0) {
            ALOGI("opened hci%d via HCI_CHANNEL_USER (fd=%d, attempt=%d)",
                  dev_id, fd, attempt);
            return fd;
        }
        int err = errno;
        close(fd);
        ALOGW("bind(hci%d, HCI_CHANNEL_USER) attempt %d failed: %s",
              dev_id, attempt, strerror(err));
        if (err == EBUSY) {
            ensure_hci_down(dev_id);
        }
        usleep(100 * 1000);
    }
    return -1;
}

/* Callback invocation helpers */
static void cb_send_init_complete(AIBinder *cb, int32_t status_val) {
    if (!cb)
        return;
    AParcel *in = NULL;
    AParcel *out = NULL;
    binder_status_t st = AIBinder_prepareTransaction(cb, &in);
    if (st != STATUS_OK) {
        ALOGE("prepareTransaction(initComplete) failed: %d", st);
        return;
    }
    st = AParcel_writeInt32(in, status_val);
    if (st == STATUS_OK) {
        st = AIBinder_transact(cb, CB_INITIALIZATION_COMPLETE, &in, &out, 0);
        if (st != STATUS_OK) {
            ALOGE("transact(initComplete=%d) failed: %d", status_val, st);
        }
    }
    if (out)
        AParcel_delete(out);
}

static void cb_send_packet(AIBinder *cb, transaction_code_t code,
                           const uint8_t *payload, int32_t len) {
    if (!cb || len < 0)
        return;
    AParcel *in = NULL;
    AParcel *out = NULL;
    binder_status_t st = AIBinder_prepareTransaction(cb, &in);
    if (st != STATUS_OK) {
        ALOGE("prepareTransaction(cb=%u) failed: %d", code, st);
        return;
    }
    st = AParcel_writeByteArray(in, (const int8_t *)payload, len);
    if (st == STATUS_OK) {
        st = AIBinder_transact(cb, code, &in, &out, 0);
        if (st != STATUS_OK) {
            ALOGW("transact(cb=%u, len=%d) failed: %d", code, len, st);
        }
    }
    if (out)
        AParcel_delete(out);
}

/*
 * QCA6390 without persisted NV MAC reports default placeholder BD_ADDR
 * <MAC> (little-endian: AD 5A 00 00 00 00) on HCI_Read_BD_ADDR
 * (opcode 0x1009). Rewrite to a deterministic locally-administered unicast
 * address <MAC> if placeholder/zero is seen.
 */
static void sanitize_bd_addr_if_needed(uint8_t *evt, int32_t len) {
    /* Command Complete (0x0E), plen=0x0A, ncmd, opcode=0x1009, status=0x00, 6-byte bdaddr */
    if (len == 12 && evt[0] == 0x0E && evt[1] == 0x0A &&
        evt[3] == 0x09 && evt[4] == 0x10 && evt[5] == 0x00) {
        static const uint8_t qca_placeholder[6] = {0xAD, 0x5A, 0x00, 0x00, 0x00, 0x00};
        static const uint8_t all_zero[6]        = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
        if (memcmp(&evt[6], qca_placeholder, 6) == 0 ||
            memcmp(&evt[6], all_zero, 6) == 0) {
            /* Little-endian for <MAC> */
            evt[6]  = 0x90;
            evt[7]  = 0x63;
            evt[8]  = 0xC0;
            evt[9]  = 0x1F;
            evt[10] = 0x37;
            evt[11] = 0x02;
            ALOGI("patched placeholder QCA BD_ADDR to <MAC>");
        }
    }
}

static void *hci_reader_main(void *arg) {
    (void)arg;
    uint8_t buf[4096];

    ALOGI("HCI reader thread started");
    for (;;) {
        pthread_mutex_lock(&g_lock);
        int hci_fd = g_hci_fd;
        int stop_fd = g_stop_efd;
        pthread_mutex_unlock(&g_lock);

        if (hci_fd < 0 || stop_fd < 0)
            break;

        struct pollfd pfds[2] = {
            {.fd = hci_fd,  .events = POLLIN, .revents = 0},
            {.fd = stop_fd, .events = POLLIN, .revents = 0},
        };
        int ret = poll(pfds, 2, -1);
        if (ret < 0) {
            if (errno == EINTR)
                continue;
            ALOGE("poll error: %s", strerror(errno));
            break;
        }
        if (pfds[1].revents & POLLIN) {
            uint64_t val = 0;
            (void)read(stop_fd, &val, sizeof(val));
            break;
        }
        if (pfds[0].revents & (POLLERR | POLLHUP | POLLNVAL)) {
            ALOGW("HCI fd hangup/error revents=0x%x", pfds[0].revents);
            break;
        }
        if (pfds[0].revents & POLLIN) {
            ssize_t n = read(hci_fd, buf, sizeof(buf));
            if (n <= 1) {
                if (n < 0 && (errno == EINTR || errno == EAGAIN))
                    continue;
                ALOGW("HCI read returned %zd (%s)", n, n < 0 ? strerror(errno) : "eof");
                break;
            }

            pthread_mutex_lock(&g_lock);
            AIBinder *cb = g_cb_binder;
            if (cb)
                AIBinder_incStrong(cb);
            pthread_mutex_unlock(&g_lock);

            if (!cb)
                continue;

            uint8_t pkt_type = buf[0];
            uint8_t *payload = &buf[1];
            int32_t  plen = (int32_t)(n - 1);

            switch (pkt_type) {
            case HCI_PKT_EVT:
                sanitize_bd_addr_if_needed(payload, plen);
                cb_send_packet(cb, CB_HCI_EVENT_RECEIVED, payload, plen);
                break;
            case HCI_PKT_ACL:
                cb_send_packet(cb, CB_ACL_DATA_RECEIVED, payload, plen);
                break;
            case HCI_PKT_SCO:
                cb_send_packet(cb, CB_SCO_DATA_RECEIVED, payload, plen);
                break;
            case HCI_PKT_ISO:
                cb_send_packet(cb, CB_ISO_DATA_RECEIVED, payload, plen);
                break;
            default:
                ALOGW("ignoring unknown HCI pkt_type=0x%02x len=%d", pkt_type, plen);
                break;
            }
            AIBinder_decStrong(cb);
        }
    }
    ALOGI("HCI reader thread exited");
    return NULL;
}

static void hal_close_internal(void) {
    pthread_t th = 0;
    bool join_reader = false;
    AIBinder *old_cb = NULL;

    pthread_mutex_lock(&g_lock);
    if (g_stop_efd >= 0) {
        uint64_t one = 1;
        (void)write(g_stop_efd, &one, sizeof(one));
    }
    if (g_reader_running) {
        th = g_reader_thread;
        g_reader_running = false;
        join_reader = true;
    }
    int old_hci = g_hci_fd;
    g_hci_fd = -1;
    int old_efd = g_stop_efd;
    g_stop_efd = -1;
    old_cb = g_cb_binder;
    g_cb_binder = NULL;
    pthread_mutex_unlock(&g_lock);

    if (join_reader) {
        pthread_join(th, NULL);
    }
    if (old_hci >= 0) {
        close(old_hci);
        ALOGI("closed HCI fd=%d", old_hci);
    }
    if (old_efd >= 0) {
        close(old_efd);
    }
    if (old_cb) {
        if (g_death_recipient) {
            AIBinder_unlinkToDeath(old_cb, g_death_recipient, NULL);
        }
        AIBinder_decStrong(old_cb);
    }
}

static void on_client_died(void *cookie) {
    (void)cookie;
    ALOGW("Bluetooth client died, closing HCI");
    hal_close_internal();
}

static int hal_write_packet(uint8_t pkt_type, const uint8_t *data, int32_t len) {
    if (!data || len <= 0 || len > 4095) {
        ALOGE("invalid HCI write len=%d", len);
        return -EINVAL;
    }
    uint8_t frame[4096];
    frame[0] = pkt_type;
    memcpy(&frame[1], data, (size_t)len);

    pthread_mutex_lock(&g_lock);
    int fd = g_hci_fd;
    pthread_mutex_unlock(&g_lock);

    if (fd < 0) {
        ALOGW("HCI write dropped: fd not open (type=0x%02x len=%d)", pkt_type, len);
        return -EBADF;
    }

    ssize_t w = write(fd, frame, (size_t)(len + 1));
    if (w != (ssize_t)(len + 1)) {
        ALOGE("HCI write(type=0x%02x len=%d) failed: w=%zd err=%s",
              pkt_type, len, w, strerror(errno));
        return -EIO;
    }
    return 0;
}

/*
 * Optionally program locally-administered BD_ADDR via QCA vendor-specific
 * EDL_WRITE_BDADDR_OPCODE (0xFC14) before handing control to Android stack.
 */
static void try_program_qca_bd_addr(int fd) {
    /* H4 CMD: 0x01, opcode 0xFC14 (LE: 0x14 0xFC), plen=6, BD_ADDR (LE) */
    uint8_t cmd[10] = {0x01, 0x14, 0xFC, 0x06, 0x90, 0x63, 0xC0, 0x1F, 0x37, 0x02};
    if (write(fd, cmd, sizeof(cmd)) != (ssize_t)sizeof(cmd)) {
        ALOGW("QCA write BD_ADDR send failed: %s", strerror(errno));
        return;
    }
    struct pollfd pfd = {.fd = fd, .events = POLLIN, .revents = 0};
    if (poll(&pfd, 1, 500) > 0 && (pfd.revents & POLLIN)) {
        uint8_t resp[64];
        ssize_t n = read(fd, resp, sizeof(resp));
        if (n >= 7 && resp[0] == 0x04 && resp[1] == 0x0E &&
            resp[4] == 0x14 && resp[5] == 0xFC) {
            ALOGI("QCA EDL_WRITE_BDADDR status=0x%02x", resp[6]);
        }
    }
}

static binder_status_t handle_initialize(const AParcel *in, AParcel *out) {
    AIBinder *cb = NULL;
    binder_status_t st = AParcel_readStrongBinder(in, &cb);
    if (st != STATUS_OK || !cb) {
        ALOGE("initialize: readStrongBinder failed: %d", st);
        return STATUS_BAD_VALUE;
    }

    if (!AIBinder_associateClass(cb, g_cb_class)) {
        ALOGW("initialize: associateClass failed (continuing)");
    }

    /* Clean up any previous stale session */
    hal_close_internal();

    int hci_fd = open_hci_user_channel(0);
    if (hci_fd < 0) {
        ALOGE("initialize: failed to open hci0");
        AParcel_writeInt32(out, EX_NONE);
        cb_send_init_complete(cb, BT_STATUS_UNABLE_TO_OPEN_INTERFACE);
        AIBinder_decStrong(cb);
        return STATUS_OK;
    }

    try_program_qca_bd_addr(hci_fd);

    int stop_efd = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);
    if (stop_efd < 0) {
        ALOGE("eventfd failed: %s", strerror(errno));
        close(hci_fd);
        AParcel_writeInt32(out, EX_NONE);
        cb_send_init_complete(cb, BT_STATUS_HARDWARE_INITIALIZATION_ERROR);
        AIBinder_decStrong(cb);
        return STATUS_OK;
    }

    pthread_mutex_lock(&g_lock);
    g_hci_fd = hci_fd;
    g_stop_efd = stop_efd;
    g_cb_binder = cb; /* takes ownership of ref from readStrongBinder */
    if (g_death_recipient) {
        AIBinder_linkToDeath(cb, g_death_recipient, NULL);
    }
    int rc = pthread_create(&g_reader_thread, NULL, hci_reader_main, NULL);
    if (rc == 0) {
        g_reader_running = true;
    }
    pthread_mutex_unlock(&g_lock);

    if (rc != 0) {
        ALOGE("pthread_create failed: %d", rc);
        hal_close_internal();
        AParcel_writeInt32(out, EX_NONE);
        return STATUS_OK;
    }

    ALOGI("initialize: hci0 ready, notifying Android stack");
    AParcel_writeInt32(out, EX_NONE);

    /* Keep local ref while invoking initializationComplete */
    AIBinder_incStrong(cb);
    cb_send_init_complete(cb, BT_STATUS_SUCCESS);
    AIBinder_decStrong(cb);
    return STATUS_OK;
}

static binder_status_t handle_send_packet(uint8_t pkt_type, const AParcel *in, AParcel *out) {
    struct byte_buf b = {NULL, 0};
    binder_status_t st = AParcel_readByteArray(in, &b, byte_buf_allocator);
    if (st != STATUS_OK) {
        free(b.data);
        return st;
    }
    if (b.len > 0 && b.data) {
        (void)hal_write_packet(pkt_type, b.data, b.len);
    }
    free(b.data);
    return AParcel_writeInt32(out, EX_NONE);
}

static void *hci_on_create(void *args) {
    return args;
}

static void hci_on_destroy(void *userData) {
    (void)userData;
}

static binder_status_t hci_on_transact(AIBinder *binder, transaction_code_t code,
                                       const AParcel *in, AParcel *out) {
    (void)binder;
    switch (code) {
    case TX_CLOSE:
        ALOGI("onTransact: close()");
        hal_close_internal();
        return AParcel_writeInt32(out, EX_NONE);

    case TX_INITIALIZE:
        ALOGI("onTransact: initialize()");
        return handle_initialize(in, out);

    case TX_SEND_ACL_DATA:
        return handle_send_packet(HCI_PKT_ACL, in, out);

    case TX_SEND_HCI_COMMAND:
        return handle_send_packet(HCI_PKT_CMD, in, out);

    case TX_SEND_ISO_DATA:
        return handle_send_packet(HCI_PKT_ISO, in, out);

    case TX_SEND_SCO_DATA:
        return handle_send_packet(HCI_PKT_SCO, in, out);

    case TX_GET_IFACE_VER:
        if (AParcel_writeInt32(out, EX_NONE) != STATUS_OK)
            return STATUS_UNKNOWN_ERROR;
        return AParcel_writeInt32(out, BT_INTERFACE_VER);

    case TX_GET_IFACE_HASH:
        if (AParcel_writeInt32(out, EX_NONE) != STATUS_OK)
            return STATUS_UNKNOWN_ERROR;
        return AParcel_writeString(out, BT_INTERFACE_HASH, (int32_t)strlen(BT_INTERFACE_HASH));

    default:
        ALOGW("unknown transaction code: %u", code);
        return STATUS_UNKNOWN_TRANSACTION;
    }
}

static binder_status_t cb_on_transact(AIBinder *binder, transaction_code_t code,
                                      const AParcel *in, AParcel *out) {
    (void)binder;
    (void)code;
    (void)in;
    (void)out;
    return STATUS_UNKNOWN_TRANSACTION;
}

int main(void) {
    signal(SIGPIPE, SIG_IGN);
    ALOGI("starting %s (btlinux HCI_CHANNEL_USER)", BT_HCI_SERVICE_NAME);

    ABinderProcess_setThreadPoolMaxThreadCount(2);

    g_hci_class = AIBinder_Class_define(BT_HCI_DESCRIPTOR,
                                        hci_on_create,
                                        hci_on_destroy,
                                        hci_on_transact);
    g_cb_class = AIBinder_Class_define(BT_CB_DESCRIPTOR,
                                       hci_on_create,
                                       hci_on_destroy,
                                       cb_on_transact);
    if (!g_hci_class || !g_cb_class) {
        ALOGE("AIBinder_Class_define failed");
        return 1;
    }

    g_death_recipient = AIBinder_DeathRecipient_new(on_client_died);

    AIBinder *service = AIBinder_new(g_hci_class, NULL);
    if (!service) {
        ALOGE("AIBinder_new failed");
        return 1;
    }
    AIBinder_markVintfStability(service);

    binder_status_t st = AServiceManager_addService(service, BT_HCI_SERVICE_NAME);
    if (st != STATUS_OK) {
        ALOGE("AServiceManager_addService(%s) failed: %d", BT_HCI_SERVICE_NAME, st);
        AIBinder_decStrong(service);
        return 1;
    }

    ALOGI("registered %s successfully, joining thread pool", BT_HCI_SERVICE_NAME);
    ABinderProcess_joinThreadPool();

    hal_close_internal();
    AIBinder_decStrong(service);
    return 0;
}
