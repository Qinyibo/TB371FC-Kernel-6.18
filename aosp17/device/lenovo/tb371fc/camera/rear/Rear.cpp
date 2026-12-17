// SPDX-License-Identifier: Apache-2.0
#include "Rear.h"

#include <fcntl.h>
#include <linux/media.h>
#include <linux/v4l2-subdev.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#include <array>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

namespace tb371fc {
namespace {
constexpr auto kType = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
using Node = media_entity_desc;
using Route = std::array<Node, 5>;

struct Fd {
    int value;
    ~Fd() {
        if (value >= 0) close(value);
    }
};

int openNode(const Node &node) {
    char sys[64], link[512];
    snprintf(sys, sizeof(sys), "/sys/dev/char/%u:%u", node.dev.major, node.dev.minor);
    ssize_t size = readlink(sys, link, sizeof(link));
    if (size < 0) return -errno;
    if (size == sizeof(link)) return -ENAMETOOLONG;
    link[size] = 0;
    const char *base = strrchr(link, '/');
    if (!base) return -ENODEV;
    std::string path = std::string("/dev") + base;
    int fd = open(path.c_str(), O_RDWR | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) return -errno;
    struct stat st{};
    if (fstat(fd, &st) < 0) {
        int err = -errno;
        close(fd);
        return err;
    }
    if (!S_ISCHR(st.st_mode) || st.st_rdev != makedev(node.dev.major, node.dev.minor)) {
        close(fd);
        return -ENODEV;
    }
    return fd;
}

int findRoute(int media, Route &route) {
    constexpr const char *names[] = {"s5k4h7 ", "msm_csiphy0", "msm_csid0", "msm_vfe0_rdi0",
                                     "msm_vfe0_video0"};
    unsigned last = 0;
    for (;;) {
        Node n{};
        n.id = last | MEDIA_ENT_ID_FLAG_NEXT;
        if (ioctl(media, MEDIA_IOC_ENUM_ENTITIES, &n) < 0) {
            if (errno == EINVAL) break;
            return -errno;
        }
        last = n.id;
        for (size_t i = 0; i < route.size(); ++i) {
            bool match =
                i == 0 ? !strncmp(n.name, names[i], strlen(names[i])) : !strcmp(n.name, names[i]);
            if (!match) continue;
            if (route[i].id) return -EEXIST;
            route[i] = n;
        }
    }
    for (const auto &node : route) {
        if (!node.id) return -ENODEV;
    }
    return 0;
}

int enableLink(int media, const Node &from, const Node &to, unsigned pad) {
    std::vector<media_pad_desc> pads(from.pads);
    std::vector<media_link_desc> links(from.links);
    media_links_enum all{};
    all.entity = from.id;
    all.pads = pads.data();
    all.links = links.data();
    if (ioctl(media, MEDIA_IOC_ENUM_LINKS, &all) < 0) return -errno;
    for (auto &l : links) {
        if (l.source.entity != from.id || l.source.index != pad || l.sink.entity != to.id ||
            l.sink.index != 0)
            continue;
        if (l.flags & MEDIA_LNK_FL_ENABLED) return 0;
        l.flags |= MEDIA_LNK_FL_ENABLED;
        return ioctl(media, MEDIA_IOC_SETUP_LINK, &l) < 0 ? -errno : 0;
    }
    return -ENOLINK;
}

int setup(int media, const Route &route, int sensor) {
    v4l2_subdev_format fmt{};
    fmt.which = V4L2_SUBDEV_FORMAT_ACTIVE;
    if (ioctl(sensor, VIDIOC_SUBDEV_G_FMT, &fmt) < 0) return -errno;
    const auto raw = fmt.format;
    if (raw.width != kWidth || raw.height != kHeight || raw.code != MEDIA_BUS_FMT_SGRBG10_1X10)
        return -ENOTSUP;
    for (size_t i = 1; i < route.size(); ++i) {
        int rc = enableLink(media, route[i - 1], route[i], i == 1 ? 0 : 1);
        if (rc < 0) return rc;
        if (i == route.size() - 1) break;
        Fd stage{openNode(route[i])};
        if (stage.value < 0) return stage.value;
        for (unsigned pad : {0u, 1u}) {
            fmt.pad = pad;
            fmt.format = raw;
            if (ioctl(stage.value, VIDIOC_SUBDEV_S_FMT, &fmt) < 0) return -errno;
            if (fmt.format.code != raw.code || fmt.format.width != raw.width ||
                fmt.format.height != raw.height)
                return -EPROTO;
        }
    }
    return 0;
}

struct MPlane {
    v4l2_plane plane{};
    v4l2_buffer buf{};
    MPlane() {
        buf.type = kType;
        buf.memory = V4L2_MEMORY_MMAP;
        buf.length = 1;
        buf.m.planes = &plane;
    }
};
}  // namespace

Rear::~Rear() {
    int err = stop();
    if (err) fprintf(stderr, "CAMSS close: %s\n", strerror(-err));
}

int Rear::start(const char *mediaPath) {
    if (video_ >= 0 || sensor_ >= 0) return -EBUSY;
    Fd media{open(mediaPath, O_RDWR | O_CLOEXEC)};
    if (media.value < 0) return -errno;
    Route route{};
    int rc = findRoute(media.value, route);
    if (rc) return rc;
    sensor_ = openNode(route.front());
    if (sensor_ < 0) return sensor_;
    rc = setup(media.value, route, sensor_);
    if (rc) return rc;
    video_ = openNode(route.back());
    if (video_ < 0) return video_;

    v4l2_format fmt{};
    fmt.type = kType;
    auto &pix = fmt.fmt.pix_mp;
    pix.width = kWidth;
    pix.height = kHeight;
    pix.field = V4L2_FIELD_NONE;
    pix.pixelformat = V4L2_PIX_FMT_SGRBG10P;
    if (ioctl(video_, VIDIOC_S_FMT, &fmt) < 0) return -errno;
    stride_ = pix.plane_fmt[0].bytesperline;
    if (pix.width != kWidth || pix.height != kHeight || pix.num_planes != 1 ||
        pix.pixelformat != V4L2_PIX_FMT_SGRBG10P || stride_ < kPackedRow ||
        pix.plane_fmt[0].sizeimage < size_t(stride_) * kHeight)
        return -EPROTO;

    v4l2_requestbuffers req{};
    req.count = std::size(slots_);
    req.type = kType;
    req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(video_, VIDIOC_REQBUFS, &req) < 0) return -errno;
    if (req.count < 3 || req.count > std::size(slots_)) return -ENOBUFS;
    for (unsigned i = 0; i < req.count; ++i) {
        MPlane q;
        q.buf.index = i;
        if (ioctl(video_, VIDIOC_QUERYBUF, &q.buf) < 0) return -errno;
        if (q.plane.length < pix.plane_fmt[0].sizeimage) return -EMSGSIZE;
        void *addr =
            mmap(nullptr, q.plane.length, PROT_READ, MAP_SHARED, video_, q.plane.m.mem_offset);
        if (addr == MAP_FAILED) return -errno;
        slots_[count_++] = {addr, q.plane.length};
        if (ioctl(video_, VIDIOC_QBUF, &q.buf) < 0) return -errno;
    }
    auto type = kType;
    if (ioctl(video_, VIDIOC_STREAMON, &type) < 0) return -errno;
    running_ = true;
    return 0;
}

int Rear::next(Consumer consume, void *context, int interruptFd) {
    if (!running_) return -ENODEV;
    pollfd fds[] = {{video_, POLLIN, 0}, {interruptFd, POLLIN, 0}};
    int status = poll(fds, 2, 2500);
    if (status < 0) return -errno;
    if (!status) return -ETIMEDOUT;
    if (fds[1].revents) return -ECANCELED;
    if (!(fds[0].revents & POLLIN)) return -EIO;
    MPlane q;
    if (ioctl(video_, VIDIOC_DQBUF, &q.buf) < 0) return -errno;
    if (q.buf.index >= count_) return -EPROTO;
    auto &slot = slots_[q.buf.index];
    auto &p = q.plane;
    int result = -EIO;
    if (!(q.buf.flags & V4L2_BUF_FLAG_ERROR) && q.buf.length == 1 && p.bytesused <= slot.length &&
        p.data_offset < p.bytesused &&
        (q.buf.flags & V4L2_BUF_FLAG_TIMESTAMP_MASK) == V4L2_BUF_FLAG_TIMESTAMP_MONOTONIC) {
        auto &ts = q.buf.timestamp;
        Frame f{static_cast<const uint8_t *>(slot.address) + p.data_offset,
                p.bytesused - p.data_offset, stride_, q.buf.sequence,
                ts.tv_sec * 1000000000LL + ts.tv_usec * 1000LL};
        result = consume(context, f);
    }
    if (ioctl(video_, VIDIOC_QBUF, &q.buf) < 0) return -errno;
    return result;
}

namespace {
int readControl(int fd, uint32_t id, int &val) {
    v4l2_control ctrl{};
    ctrl.id = id;
    if (ioctl(fd, VIDIOC_G_CTRL, &ctrl) < 0) return -errno;
    val = ctrl.value;
    return 0;
}
int writeControl(int fd, uint32_t id, int val) {
    v4l2_control ctrl{};
    ctrl.id = id;
    ctrl.value = val;
    if (ioctl(fd, VIDIOC_S_CTRL, &ctrl) < 0) return -errno;
    return ctrl.value == val ? 0 : -ERANGE;
}
}  // namespace

int Rear::setFrameLines(int lines) {
    if (!running_) return -ENODEV;
    if (lines < int(kHeight)) return -ERANGE;
    return writeControl(sensor_, V4L2_CID_VBLANK, lines - int(kHeight));
}

int Rear::timing(Timing &t) const {
    if (!running_) return -ENODEV;
    int hBlank, vBlank;
    int rc = readControl(sensor_, V4L2_CID_HBLANK, hBlank);
    if (rc) return rc;
    rc = readControl(sensor_, V4L2_CID_VBLANK, vBlank);
    if (rc) return rc;
    v4l2_ext_control rate{};
    rate.id = V4L2_CID_PIXEL_RATE;
    v4l2_ext_controls query{};
    query.count = 1;
    query.controls = &rate;
    if (ioctl(sensor_, VIDIOC_G_EXT_CTRLS, &query) < 0) return -errno;
    if (hBlank < 0 || vBlank < 0 || rate.value64 <= 0) return -ERANGE;
    t = {int(kWidth) + hBlank, int(kHeight) + vBlank, rate.value64};
    return 0;
}

int Rear::exposure(Exposure &values) const {
    if (!running_) return -ENODEV;
    int rc = readControl(sensor_, V4L2_CID_EXPOSURE, values.lines);
    if (rc) return rc;
    return readControl(sensor_, V4L2_CID_ANALOGUE_GAIN, values.gain);
}

int Rear::setExposure(Exposure requested) {
    Exposure current;
    int rc = exposure(current);
    if (rc) return rc;
    if (requested.lines != current.lines) {
        rc = writeControl(sensor_, V4L2_CID_EXPOSURE, requested.lines);
        if (rc) return rc;
    }
    if (requested.gain != current.gain) {
        rc = writeControl(sensor_, V4L2_CID_ANALOGUE_GAIN, requested.gain);
        if (rc) return rc;
    }
    return 0;
}

int Rear::stop() {
    int rc = 0;
    auto type = kType;
    if (running_ && ioctl(video_, VIDIOC_STREAMOFF, &type) < 0) rc = -errno;
    running_ = false;
    while (count_) {
        auto &s = slots_[--count_];
        if (munmap(s.address, s.length) < 0 && !rc) rc = -errno;
    }
    if (video_ >= 0 && close(video_) < 0 && !rc) rc = -errno;
    video_ = -1;
    if (sensor_ >= 0 && close(sensor_) < 0 && !rc) rc = -errno;
    sensor_ = -1;
    return rc;
}

}  // namespace tb371fc
