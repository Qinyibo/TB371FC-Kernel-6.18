// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "TB371FCCamss"

#include "CamssSensor.h"
#include "StillLight.h"

#include <dirent.h>
#include <fcntl.h>
#include <jpeglib.h>
#include <linux/media.h>
#include <linux/v4l2-subdev.h>
#include <linux/videodev2.h>
#include <log/log.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>

#include <algorithm>
#include <array>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstring>

namespace tb371fc::camera {
namespace {

constexpr auto kBufType = V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
using Node = media_entity_desc;
using Route = std::array<Node, 5>;

const SensorSpec kSpecs[2] = {
    {
        .id = 0,
        .name = "s5k4h7-rear",
        .sensorPrefix = "s5k4h7 ",
        .csiphyName = "msm_csiphy0",
        .csidName = "msm_csid0",
        .vfeName = "msm_vfe0_rdi0",
        .videoName = "msm_vfe0_video0",
        .afSubdevName = "tb371fc-rear-gt9772",
        .torchSysfsPath = "/sys/class/leds/white:torch/brightness",
        .facingBack = true,
        .orientationDeg = 90,
        .rawWidth = 3264,
        .rawHeight = 2448,
        .mbusCode = MEDIA_BUS_FMT_SGRBG10_1X10,
        .v4l2PixFmt = V4L2_PIX_FMT_SGRBG10P,
        .bayer = BayerOrder::kGRBG,
        .blackLevel = 64,
        .focalLengthMm = 3.50f,
        .physicalWidthMm = 4.71f,
        .physicalHeightMm = 3.49f,
    },
    {
        .id = 1,
        .name = "hi1339-front",
        .sensorPrefix = "hi1339 ",
        .csiphyName = "msm_csiphy1",
        .csidName = "msm_csid1",
        .vfeName = "msm_vfe1_rdi0",
        .videoName = "msm_vfe1_video0",
        .afSubdevName = nullptr,
        .torchSysfsPath = nullptr,
        .facingBack = false,
        .orientationDeg = 270,
        .rawWidth = 4208,
        .rawHeight = 3120,
        .mbusCode = MEDIA_BUS_FMT_SRGGB10_1X10,
        .v4l2PixFmt = V4L2_PIX_FMT_SRGGB10P,
        .bayer = BayerOrder::kGBRG,
        .blackLevel = 64,
        .focalLengthMm = 2.65f,
        .physicalWidthMm = 3.67f,
        .physicalHeightMm = 2.76f,
    },
};

struct UniqueFd {
    int fd = -1;
    ~UniqueFd() {
        if (fd >= 0) close(fd);
    }
};

int openCharNode(const Node& node) {
    char sys[64], link[512];
    snprintf(sys, sizeof(sys), "/sys/dev/char/%u:%u", node.dev.major, node.dev.minor);
    ssize_t sz = readlink(sys, link, sizeof(link) - 1);
    if (sz < 0) return -errno;
    link[sz] = '\0';
    const char* base = strrchr(link, '/');
    if (!base) return -ENODEV;
    std::string path = std::string("/dev") + base;
    int fd = open(path.c_str(), O_RDWR | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) return -errno;
    struct stat st {};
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

int openSubdevByName(const char* name) {
    if (!name) return -ENOTSUP;
    DIR* dir = opendir("/sys/class/video4linux");
    if (!dir) return -errno;
    std::string devPath;
    while (struct dirent* ent = readdir(dir)) {
        if (strncmp(ent->d_name, "v4l-subdev", 10) != 0) continue;
        std::string nameFile = std::string("/sys/class/video4linux/") + ent->d_name + "/name";
        int fd = open(nameFile.c_str(), O_RDONLY | O_CLOEXEC);
        if (fd < 0) continue;
        char buf[128]{};
        ssize_t n = read(fd, buf, sizeof(buf) - 1);
        close(fd);
        if (n <= 0) continue;
        while (n > 0 && (buf[n - 1] == '\n' || buf[n - 1] == '\r')) buf[--n] = '\0';
        if (strcmp(buf, name) == 0) {
            devPath = std::string("/dev/") + ent->d_name;
            break;
        }
    }
    closedir(dir);
    if (devPath.empty()) return -ENOENT;
    int fd = open(devPath.c_str(), O_RDWR | O_CLOEXEC);
    return fd < 0 ? -errno : fd;
}

int findRoute(int mediaFd, const SensorSpec& spec, Route& route) {
    const char* names[5] = {
        spec.sensorPrefix, spec.csiphyName, spec.csidName, spec.vfeName, spec.videoName,
    };
    unsigned last = 0;
    for (;;) {
        Node n{};
        n.id = last | MEDIA_ENT_ID_FLAG_NEXT;
        if (ioctl(mediaFd, MEDIA_IOC_ENUM_ENTITIES, &n) < 0) {
            if (errno == EINVAL) break;
            return -errno;
        }
        last = n.id;
        for (size_t i = 0; i < route.size(); ++i) {
            bool match = (i == 0) ? (strncmp(n.name, names[i], strlen(names[i])) == 0)
                                  : (strcmp(n.name, names[i]) == 0);
            if (!match) continue;
            if (route[i].id != 0) return -EEXIST;
            route[i] = n;
        }
    }
    for (const auto& node : route) {
        if (node.id == 0) return -ENODEV;
    }
    return 0;
}

int enableLink(int mediaFd, const Node& from, const Node& to, unsigned srcPad) {
    std::vector<media_pad_desc> pads(from.pads);
    std::vector<media_link_desc> links(from.links);
    media_links_enum all{};
    all.entity = from.id;
    all.pads = pads.data();
    all.links = links.data();
    if (ioctl(mediaFd, MEDIA_IOC_ENUM_LINKS, &all) < 0) return -errno;
    for (auto& l : links) {
        if (l.source.entity != from.id || l.source.index != srcPad ||
            l.sink.entity != to.id || l.sink.index != 0) {
            continue;
        }
        if (l.flags & MEDIA_LNK_FL_ENABLED) return 0;
        l.flags |= MEDIA_LNK_FL_ENABLED;
        return ioctl(mediaFd, MEDIA_IOC_SETUP_LINK, &l) < 0 ? -errno : 0;
    }
    return -ENOLINK;
}

// Each 5-byte MIPI RAW10 packed group holds 4 high bytes + 1 low-bits byte.
inline int sumEven(const uint8_t* p) {
    return 4 * (p[0] + p[2]) + (p[4] & 3) + ((p[4] >> 4) & 3);
}
inline int sumOdd(const uint8_t* p) {
    return 4 * (p[1] + p[3]) + ((p[4] >> 2) & 3) + (p[4] >> 6);
}

const std::array<uint8_t, 1024>& gammaLut() {
    static const auto kLut = [] {
        std::array<uint8_t, 1024> t{};
        constexpr int kBlack = 64;
        for (unsigned i = kBlack + 1; i < t.size(); ++i) {
            double x = double(i - kBlack) / (1023 - kBlack);
            double y = (x < 0.018) ? (4.5 * x) : (1.099 * std::pow(x, 0.45) - 0.099);
            t[i] = static_cast<uint8_t>(std::clamp<long>(std::lround(255.0 * y), 0, 255));
        }
        return t;
    }();
    return kLut;
}

}  // namespace

const SensorSpec& getSensorSpec(int id) {
    return kSpecs[id == 1 ? 1 : 0];
}

bool probeSensorPresent(const SensorSpec& spec, const char* mediaPath) {
    UniqueFd media{open(mediaPath, O_RDWR | O_CLOEXEC)};
    if (media.fd < 0) return false;
    Route route{};
    return findRoute(media.fd, spec, route) == 0;
}

int setTorchBrightness(const char* sysfsPath, int brightness) {
    if (!sysfsPath) return -ENOTSUP;
    int fd = open(sysfsPath, O_WRONLY | O_CLOEXEC);
    if (fd < 0) return -errno;
    char buf[16];
    int len = snprintf(buf, sizeof(buf), "%d\n", std::clamp(brightness, 0, 255));
    ssize_t wr = write(fd, buf, len);
    int err = (wr == len) ? 0 : (wr < 0 ? -errno : -EIO);
    close(fd);
    return err;
}

int getTorchBrightness(const char* sysfsPath, int* outBrightness) {
    if (!sysfsPath || !outBrightness) return -EINVAL;
    int fd = open(sysfsPath, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return -errno;
    char buf[32]{};
    ssize_t n = read(fd, buf, sizeof(buf) - 1);
    int err = (n > 0) ? 0 : (n < 0 ? -errno : -EIO);
    close(fd);
    if (err == 0) *outBrightness = atoi(buf);
    return err;
}

CamssSensor::CamssSensor(const SensorSpec& spec) : spec_(spec) {}

CamssSensor::~CamssSensor() { stop(); }

int CamssSensor::start(const char* mediaPath) {
    stop();
    UniqueFd media{open(mediaPath, O_RDWR | O_CLOEXEC)};
    if (media.fd < 0) return -errno;

    Route route{};
    int rc = findRoute(media.fd, spec_, route);
    if (rc < 0) {
        ALOGE("%s: findRoute failed: %d", spec_.name, rc);
        return rc;
    }

    sensorFd_ = openCharNode(route[0]);
    if (sensorFd_ < 0) {
        rc = sensorFd_;
        sensorFd_ = -1;
        return rc;
    }

    v4l2_subdev_format fmt{};
    fmt.which = V4L2_SUBDEV_FORMAT_ACTIVE;
    fmt.pad = 0;
    fmt.format.width = spec_.rawWidth;
    fmt.format.height = spec_.rawHeight;
    fmt.format.code = spec_.mbusCode;
    if (ioctl(sensorFd_, VIDIOC_SUBDEV_S_FMT, &fmt) < 0) {
        if (ioctl(sensorFd_, VIDIOC_SUBDEV_G_FMT, &fmt) < 0) {
            rc = -errno;
            stop();
            return rc;
        }
    }
    const auto raw = fmt.format;
    if (raw.width != spec_.rawWidth || raw.height != spec_.rawHeight ||
        raw.code != spec_.mbusCode) {
        ALOGE("%s: unexpected sensor fmt %ux%u code=0x%x", spec_.name, raw.width, raw.height,
              raw.code);
        stop();
        return -ENOTSUP;
    }

    for (size_t i = 1; i < route.size(); ++i) {
        rc = enableLink(media.fd, route[i - 1], route[i], i == 1 ? 0u : 1u);
        if (rc < 0) {
            ALOGE("%s: enableLink step %zu failed: %d", spec_.name, i, rc);
            stop();
            return rc;
        }
        if (i == route.size() - 1) break;
        UniqueFd stage{openCharNode(route[i])};
        if (stage.fd < 0) {
            rc = stage.fd;
            stop();
            return rc;
        }
        for (unsigned pad : {0u, 1u}) {
            v4l2_subdev_format sf{};
            sf.which = V4L2_SUBDEV_FORMAT_ACTIVE;
            sf.pad = pad;
            sf.format = raw;
            if (ioctl(stage.fd, VIDIOC_SUBDEV_S_FMT, &sf) < 0) {
                rc = -errno;
                ALOGE("%s: stage %zu pad %u S_FMT failed: %d", spec_.name, i, pad, rc);
                stop();
                return rc;
            }
        }
    }

    videoFd_ = openCharNode(route[4]);
    if (videoFd_ < 0) {
        rc = videoFd_;
        videoFd_ = -1;
        stop();
        return rc;
    }

    v4l2_format vf{};
    vf.type = kBufType;
    vf.fmt.pix_mp.width = spec_.rawWidth;
    vf.fmt.pix_mp.height = spec_.rawHeight;
    vf.fmt.pix_mp.pixelformat = spec_.v4l2PixFmt;
    vf.fmt.pix_mp.num_planes = 1;
    vf.fmt.pix_mp.field = V4L2_FIELD_NONE;
    if (ioctl(videoFd_, VIDIOC_S_FMT, &vf) < 0) {
        rc = -errno;
        ALOGE("%s: video S_FMT failed: %d", spec_.name, rc);
        stop();
        return rc;
    }
    rawStride_ = vf.fmt.pix_mp.plane_fmt[0].bytesperline;

    v4l2_requestbuffers req{};
    req.count = 4;
    req.type = kBufType;
    req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(videoFd_, VIDIOC_REQBUFS, &req) < 0 || req.count == 0) {
        rc = req.count == 0 ? -ENOMEM : -errno;
        stop();
        return rc;
    }
    bufCount_ = std::min<uint32_t>(req.count, 4);

    for (uint32_t i = 0; i < bufCount_; ++i) {
        v4l2_plane plane{};
        v4l2_buffer b{};
        b.type = kBufType;
        b.memory = V4L2_MEMORY_MMAP;
        b.index = i;
        b.m.planes = &plane;
        b.length = 1;
        if (ioctl(videoFd_, VIDIOC_QUERYBUF, &b) < 0) {
            rc = -errno;
            stop();
            return rc;
        }
        void* addr = mmap(nullptr, plane.length, PROT_READ, MAP_SHARED, videoFd_,
                          plane.m.mem_offset);
        if (addr == MAP_FAILED) {
            rc = -errno;
            stop();
            return rc;
        }
        bufs_[i] = {addr, plane.length};
        if (ioctl(videoFd_, VIDIOC_QBUF, &b) < 0) {
            rc = -errno;
            stop();
            return rc;
        }
    }

    // Query optional exposure / gain controls for AE loop.
    v4l2_queryctrl qc{};
    qc.id = V4L2_CID_EXPOSURE;
    if (ioctl(sensorFd_, VIDIOC_QUERYCTRL, &qc) == 0 && !(qc.flags & V4L2_CTRL_FLAG_DISABLED)) {
        hasExpCtrl_ = true;
        expMin_ = qc.minimum;
        expMax_ = qc.maximum;
        v4l2_control c{.id = V4L2_CID_EXPOSURE};
        if (ioctl(sensorFd_, VIDIOC_G_CTRL, &c) == 0) expCur_ = c.value;
    }
    qc = {};
    qc.id = V4L2_CID_ANALOGUE_GAIN;
    if (ioctl(sensorFd_, VIDIOC_QUERYCTRL, &qc) == 0 && !(qc.flags & V4L2_CTRL_FLAG_DISABLED)) {
        hasGainCtrl_ = true;
        gainMin_ = qc.minimum;
        gainMax_ = qc.maximum;
        v4l2_control c{.id = V4L2_CID_ANALOGUE_GAIN};
        if (ioctl(sensorFd_, VIDIOC_G_CTRL, &c) == 0) gainCur_ = c.value;
    }

    int type = kBufType;
    if (ioctl(videoFd_, VIDIOC_STREAMON, &type) < 0) {
        rc = -errno;
        ALOGE("%s: STREAMON failed: %d", spec_.name, rc);
        stop();
        return rc;
    }
    running_ = true;
    // GT9772 shares CCI with the rear sensor. Its open() performs I2C
    // writes, so hold the streaming sensor's power reference first.
    if (spec_.afSubdevName) {
        afFd_ = openSubdevByName(spec_.afSubdevName);
        if (afFd_ < 0) {
            ALOGE("rear focus: motor open after STREAMON failed rc=%d", afFd_);
            afFd_ = -1;
        } else {
            focusPos_ = 350;  // GT9772 parks here on open and on last close.
            ALOGI("rear focus: motor ready after STREAMON");
        }
    }
    ALOGI("%s: streaming %ux%u stride=%u bufs=%u", spec_.name, spec_.rawWidth, spec_.rawHeight,
          rawStride_, bufCount_);
    return 0;
}

void CamssSensor::stop() {
    // Release the motor while its shared bus is still powered.
    if (afFd_ >= 0) {
        close(afFd_);
        afFd_ = -1;
    }
    if (videoFd_ >= 0) {
        if (running_) {
            int type = kBufType;
            ioctl(videoFd_, VIDIOC_STREAMOFF, &type);
        }
        for (uint32_t i = 0; i < bufCount_; ++i) {
            if (bufs_[i].addr && bufs_[i].addr != MAP_FAILED) {
                munmap(bufs_[i].addr, bufs_[i].len);
            }
            bufs_[i] = {};
        }
        v4l2_requestbuffers req{};
        req.count = 0;
        req.type = kBufType;
        req.memory = V4L2_MEMORY_MMAP;
        ioctl(videoFd_, VIDIOC_REQBUFS, &req);
        close(videoFd_);
        videoFd_ = -1;
    }
    if (sensorFd_ >= 0) {
        close(sensorFd_);
        sensorFd_ = -1;
    }
    running_ = false;
    bufCount_ = 0;
    needsLight_ = false;
    rawStride_ = 0;
}

int CamssSensor::setFocusPosition(int pos) {
    if (afFd_ < 0) return -ENOTSUP;
    int clamped = std::clamp(pos, 140, 820);
    v4l2_control c{.id = V4L2_CID_FOCUS_ABSOLUTE, .value = clamped};
    if (ioctl(afFd_, VIDIOC_S_CTRL, &c) < 0) return -errno;
    focusPos_ = clamped;
    return 0;
}

void CamssSensor::updateAutoExposure(double meanLuma) {
    if (!hasExpCtrl_ || meanLuma <= 0.5) return;
    constexpr double kTarget = 110.0;
    double ratio = kTarget / meanLuma;
    if (ratio > 0.88 && ratio < 1.14) return;
    ratio = std::clamp(ratio, 0.65, 1.50);

    int newExp = static_cast<int>(std::lround(expCur_ * ratio));
    int newGain = gainCur_;
    if (newExp > expMax_) {
        if (hasGainCtrl_) {
            double excess = double(newExp) / double(expMax_);
            newGain = std::clamp<int>(static_cast<int>(std::lround(gainCur_ * excess)), gainMin_,
                                      gainMax_);
        }
        newExp = expMax_;
    } else if (newExp < expMin_) {
        if (hasGainCtrl_ && gainCur_ > gainMin_) {
            double under = double(newExp) / double(expMin_);
            newGain = std::clamp<int>(static_cast<int>(std::lround(gainCur_ * under)), gainMin_,
                                      gainMax_);
        }
        newExp = expMin_;
    } else if (hasGainCtrl_ && gainCur_ > gainMin_ && ratio < 1.0) {
        newGain = std::clamp<int>(static_cast<int>(std::lround(gainCur_ * ratio)), gainMin_,
                                  gainMax_);
        newExp = expCur_;
    }

    if (newExp != expCur_) {
        v4l2_control c{.id = V4L2_CID_EXPOSURE, .value = newExp};
        if (ioctl(sensorFd_, VIDIOC_S_CTRL, &c) == 0) {
            expCur_ = newExp;
            exposureNs_ = static_cast<int64_t>(expCur_) * 13000LL;
        }
    }
    if (hasGainCtrl_ && newGain != gainCur_) {
        v4l2_control c{.id = V4L2_CID_ANALOGUE_GAIN, .value = newGain};
        if (ioctl(sensorFd_, VIDIOC_S_CTRL, &c) == 0) {
            gainCur_ = newGain;
            iso_ = std::max(50, (gainCur_ * 100) / std::max(1, gainMin_));
        }
    }
}

int CamssSensor::captureFrame(RgbImage& out, int interruptFd, bool fullRes, StillLight* light) {
    if (!running_) return -EINVAL;
    pollfd fds[2]{};
    fds[0].fd = videoFd_;
    fds[0].events = POLLIN;
    nfds_t nfds = 1;
    if (interruptFd >= 0) {
        fds[1].fd = interruptFd;
        fds[1].events = POLLIN;
        nfds = 2;
    }

    v4l2_plane plane{};
    v4l2_buffer b{};
    for (;;) {
        int wait = light ? light->timeoutMs() : 3000;
        if (!wait) return -ETIMEDOUT;
        int pr = poll(fds, nfds, wait);
        if (pr < 0) return -errno;
        if (pr == 0) return -ETIMEDOUT;
        if (nfds == 2 && (fds[1].revents & POLLIN)) return -ECANCELED;
        if (!(fds[0].revents & POLLIN)) return -EIO;
        b = {};
        plane = {};
        b.type = kBufType;
        b.memory = V4L2_MEMORY_MMAP;
        b.m.planes = &plane;
        b.length = 1;
        if (ioctl(videoFd_, VIDIOC_DQBUF, &b) < 0) return -errno;
        if (b.index >= bufCount_) return -EIO;
        const int64_t stamp = static_cast<int64_t>(b.timestamp.tv_sec) * 1000000000LL +
                              static_cast<int64_t>(b.timestamp.tv_usec) * 1000LL;
        if (light) {
            const bool valid = !(b.flags & V4L2_BUF_FLAG_ERROR) &&
                    (b.flags & V4L2_BUF_FLAG_TIMESTAMP_MASK) == V4L2_BUF_FLAG_TIMESTAMP_MONOTONIC;
            if (!light->accept(stamp, valid)) {
                if (ioctl(videoFd_, VIDIOC_QBUF, &b) < 0) return -errno;
                continue;
            }
            // Turn off before any demosaic, JPEG conversion or Binder callback.
            const int rc = light->finish();
            if (rc != 0) {
                if (ioctl(videoFd_, VIDIOC_QBUF, &b) < 0) return -errno;
                return rc;
            }
        }
        out.timestampNs = stamp;
        out.sequence = b.sequence;
        break;
    }
    const uint8_t* raw = static_cast<const uint8_t*>(bufs_[b.index].addr);

    const auto& lut = gammaLut();
    const int maxLin = 1023 - spec_.blackLevel;
    auto softClip = [maxLin, bl = spec_.blackLevel](int v) -> int {
        if (v <= 0) return bl;
        if (v > (maxLin * 4) / 5) {
            int over = v - (maxLin * 4) / 5;
            int knee = maxLin / 5;
            v = (maxLin * 4) / 5 + (over * knee) / (over + knee);
        }
        return std::clamp(bl + v, 0, 1023);
    };

    if (fullRes) {
        // True full-resolution RAW10 unpack + bilinear Bayer demosaic (8MP rear / 13MP front).
        const uint32_t W = spec_.rawWidth;
        const uint32_t H = spec_.rawHeight;
        std::vector<uint16_t> bayer(static_cast<size_t>(W) * H);
        for (uint32_t y = 0; y < H; ++y) {
            const uint8_t* srcRow = raw + static_cast<size_t>(y) * rawStride_;
            uint16_t* dstRow = bayer.data() + static_cast<size_t>(y) * W;
            for (uint32_t x = 0; x + 3 < W; x += 4) {
                const uint8_t* p = srcRow + (x / 4) * 5;
                uint8_t lsb = p[4];
                dstRow[x + 0] = static_cast<uint16_t>((uint16_t(p[0]) << 2) | ((lsb >> 0) & 3));
                dstRow[x + 1] = static_cast<uint16_t>((uint16_t(p[1]) << 2) | ((lsb >> 2) & 3));
                dstRow[x + 2] = static_cast<uint16_t>((uint16_t(p[2]) << 2) | ((lsb >> 4) & 3));
                dstRow[x + 3] = static_cast<uint16_t>((uint16_t(p[3]) << 2) | ((lsb >> 6) & 3));
            }
        }
        // Requeue V4L2 buffer immediately after copying raw bytes.
        if (ioctl(videoFd_, VIDIOC_QBUF, &b) < 0) return -errno;

        out.width = W;
        out.height = H;
        out.rgb.resize(static_cast<size_t>(W) * H * 3);

        const int liftQ8 = static_cast<int>(std::lround(digitalGain_ * 256.0));
        const int gR = static_cast<int>(std::lround(wbGainR_ * digitalGain_ * 256.0));
        const int gB = static_cast<int>(std::lround(wbGainB_ * digitalGain_ * 256.0));
        const bool isGRBG = (spec_.bayer == BayerOrder::kGRBG);

        uint64_t lumaSum = 0;
        for (uint32_t y = 0; y < H; ++y) {
            const uint32_t ym = (y > 0) ? (y - 1) : 1;
            const uint32_t yp = (y + 1 < H) ? (y + 1) : (H - 2);
            const uint16_t* rm = bayer.data() + static_cast<size_t>(ym) * W;
            const uint16_t* r0 = bayer.data() + static_cast<size_t>(y) * W;
            const uint16_t* rp = bayer.data() + static_cast<size_t>(yp) * W;
            uint8_t* dst = out.rgb.data() + static_cast<size_t>(y) * W * 3;
            const bool oddY = (y & 1) != 0;
            for (uint32_t x = 0; x < W; ++x) {
                const uint32_t xm = (x > 0) ? (x - 1) : 1;
                const uint32_t xp = (x + 1 < W) ? (x + 1) : (W - 2);
                const bool oddX = (x & 1) != 0;
                int r, g, bl;
                // kGRBG: (0,0)=G, (0,1)=R, (1,0)=B, (1,1)=G
                // kGBRG: (0,0)=G, (0,1)=B, (1,0)=R, (1,1)=G
                if (!oddY && !oddX) {
                    // G pixel on row 0: horizontal neighbors are R(GRBG)/B(GBRG), vertical are B(GRBG)/R(GBRG)
                    g = r0[x];
                    int hAvg = (r0[xm] + r0[xp] + 1) >> 1;
                    int vAvg = (rm[x] + rp[x] + 1) >> 1;
                    r = isGRBG ? hAvg : vAvg;
                    bl = isGRBG ? vAvg : hAvg;
                } else if (oddY && oddX) {
                    // G pixel on row 1: horizontal neighbors are B(GRBG)/R(GBRG), vertical are R(GRBG)/B(GBRG)
                    g = r0[x];
                    int hAvg = (r0[xm] + r0[xp] + 1) >> 1;
                    int vAvg = (rm[x] + rp[x] + 1) >> 1;
                    r = isGRBG ? vAvg : hAvg;
                    bl = isGRBG ? hAvg : vAvg;
                } else {
                    // R or B pixel: cross neighbors are G, diagonal neighbors are opposite chroma
                    g = (r0[xm] + r0[xp] + rm[x] + rp[x] + 2) >> 2;
                    int diag = (rm[xm] + rm[xp] + rp[xm] + rp[xp] + 2) >> 2;
                    bool isR = isGRBG ? (!oddY && oddX) : (oddY && !oddX);
                    r = isR ? r0[x] : diag;
                    bl = isR ? diag : r0[x];
                }

                int lr = (std::max(0, r - spec_.blackLevel) * gR) >> 8;
                int lg = (std::max(0, g - spec_.blackLevel) * liftQ8) >> 8;
                int lb = (std::max(0, bl - spec_.blackLevel) * gB) >> 8;
                int cr = (338 * lr - 56 * lg - 26 * lb) >> 8;
                int cg = (-36 * lr + 328 * lg - 36 * lb) >> 8;
                int cb = (-20 * lr - 61 * lg + 337 * lb) >> 8;
                uint8_t rv = lut[softClip(cr)];
                uint8_t gv = lut[softClip(cg)];
                uint8_t bv = lut[softClip(cb)];
                dst[0] = rv;
                dst[1] = gv;
                dst[2] = bv;
                dst += 3;
                lumaSum += (77 * rv + 150 * gv + 29 * bv) >> 8;
            }
        }
        out.meanLuma = double(lumaSum) / double(static_cast<size_t>(W) * H);
        ALOGI("%s: full-res capture %ux%u (wb=%.2f/%.2f lift=%.2f luma=%.1f)",
              spec_.name, W, H, wbGainR_, wbGainB_, digitalGain_, out.meanLuma);
        frameCount_++;
        return 0;
    }

    const uint32_t outW = spec_.rawWidth / 4;
    const uint32_t outH = spec_.rawHeight / 4;
    out.width = outW;
    out.height = outH;
    out.rgb.resize(static_cast<size_t>(outW) * outH * 3);

    uint64_t sumR = 0, sumG = 0, sumB = 0, allSumG = 0;

    // Pass 1: 4x4 Bayer bin to linear 10-bit R/G/B and accumulate AWB stats.
    std::vector<uint16_t> lin(static_cast<size_t>(outW) * outH * 3);
    for (uint32_t row = 0; row < outH; ++row) {
        const uint8_t* r0 = raw + (4 * row + 0) * rawStride_;
        const uint8_t* r1 = r0 + rawStride_;
        const uint8_t* r2 = r1 + rawStride_;
        const uint8_t* r3 = r2 + rawStride_;
        uint16_t* dst = lin.data() + static_cast<size_t>(row) * outW * 3;
        for (uint32_t col = 0; col < outW; ++col) {
            const uint8_t* p0 = r0 + 5 * col;
            const uint8_t* p1 = r1 + 5 * col;
            const uint8_t* p2 = r2 + 5 * col;
            const uint8_t* p3 = r3 + 5 * col;
            int r, g, bl;
            if (spec_.bayer == BayerOrder::kGRBG) {
                // Row 0/2: G R G R ; Row 1/3: B G B G
                r = (sumOdd(p0) + sumOdd(p2) + 2) / 4;
                g = (sumEven(p0) + sumEven(p2) + sumOdd(p1) + sumOdd(p3) + 4) / 8;
                bl = (sumEven(p1) + sumEven(p3) + 2) / 4;
            } else {
                // kGBRG (HI1339 chart-verified): Row 0/2: G B G B ; Row 1/3: R G R G
                bl = (sumOdd(p0) + sumOdd(p2) + 2) / 4;
                g = (sumEven(p0) + sumEven(p2) + sumOdd(p1) + sumOdd(p3) + 4) / 8;
                r = (sumEven(p1) + sumEven(p3) + 2) / 4;
            }
            dst[0] = static_cast<uint16_t>(std::clamp(r, 0, 1023));
            dst[1] = static_cast<uint16_t>(std::clamp(g, 0, 1023));
            dst[2] = static_cast<uint16_t>(std::clamp(bl, 0, 1023));
            int lr = std::max(0, r - spec_.blackLevel);
            int lg = std::max(0, g - spec_.blackLevel);
            int lb = std::max(0, bl - spec_.blackLevel);
            allSumG += lg;
            // Exclude clipped highlights and near-black floor from AWB statistics.
            if (lg >= 24 && lg <= 880 && lr <= 880 && lb <= 880) {
                sumR += lr;
                sumG += lg;
                sumB += lb;
            }
            dst += 3;
        }
    }

    // Requeue V4L2 buffer immediately before AWB/gamma pass.
    if (ioctl(videoFd_, VIDIOC_QBUF, &b) < 0) return -errno;

    double targetR = spec_.facingBack ? 1.65 : 2.1064;
    double targetB = spec_.facingBack ? 1.65 : 1.8154;
    if (sumR > 2000 && sumG > 2000 && sumB > 2000) {
        // Blend 70% Gray-World + 30% neutral daylight anchor to prevent harsh over-correction.
        double gwR = std::clamp(double(sumG) / double(sumR), 0.85, spec_.facingBack ? 2.50 : 2.80);
        double gwB = std::clamp(double(sumG) / double(sumB), 0.85, spec_.facingBack ? 2.50 : 2.60);
        targetR = gwR * 0.70 + targetR * 0.30;
        targetB = gwB * 0.70 + targetB * 0.30;
    }
    if (frameCount_ == 0) {
        wbGainR_ = targetR;
        wbGainB_ = targetB;
    } else {
        wbGainR_ = wbGainR_ * 0.85 + targetR * 0.15;
        wbGainB_ = wbGainB_ * 0.85 + targetB * 0.15;
    }
    const double gainR = wbGainR_;
    const double gainB = wbGainB_;

    // When hardware exposure is at maximum without a hardware analog gain
    // control (front HI1339), apply smooth digital exposure lift targeting
    // realistic indoor luma (~180 linear) on non-zero signal frames.
    const size_t pixels = static_cast<size_t>(outW) * outH;
    double meanLinG = pixels ? double(allSumG) / double(pixels) : 0.0;
    const bool needDigitalLift = !hasGainCtrl_ && (!hasExpCtrl_ || expCur_ >= expMax_);
    if (needDigitalLift && meanLinG > 0.1) {
        double targetGain = std::clamp(180.0 / meanLinG, 1.0, 12.0);
        digitalGain_ = (frameCount_ == 0) ? targetGain : (digitalGain_ * 0.75 + targetGain * 0.25);
    } else if (!needDigitalLift) {
        digitalGain_ = 1.0;
    }
    // Pass 2: libcamera-style AWB + 3x3 Color Correction Matrix (CCM) + soft highlight roll-off + sRGB LUT.
    // Mild cross-talk cancellation CCM (row sums = 1.0, Q8 fixed point):
    //   R' =  1.32*R - 0.22*G - 0.10*B
    //   G' = -0.14*R + 1.28*G - 0.14*B
    //   B' = -0.08*R - 0.24*G + 1.32*B
    const int liftQ8 = static_cast<int>(std::lround(digitalGain_ * 256.0));
    const int gR = static_cast<int>(std::lround(gainR * digitalGain_ * 256.0));
    const int gB = static_cast<int>(std::lround(gainB * digitalGain_ * 256.0));

    uint64_t lumaSum = 0;
    for (size_t i = 0; i < pixels; ++i) {
        int lr = ((std::max(0, int(lin[3 * i + 0]) - spec_.blackLevel)) * gR) >> 8;
        int lg = ((std::max(0, int(lin[3 * i + 1]) - spec_.blackLevel)) * liftQ8) >> 8;
        int lb = ((std::max(0, int(lin[3 * i + 2]) - spec_.blackLevel)) * gB) >> 8;

        int cr = (338 * lr - 56 * lg - 26 * lb) >> 8;
        int cg = (-36 * lr + 328 * lg - 36 * lb) >> 8;
        int cb = (-20 * lr - 61 * lg + 337 * lb) >> 8;

        uint8_t rv = lut[softClip(cr)];
        uint8_t gv = lut[softClip(cg)];
        uint8_t bv = lut[softClip(cb)];
        out.rgb[3 * i + 0] = rv;
        out.rgb[3 * i + 1] = gv;
        out.rgb[3 * i + 2] = bv;
        lumaSum += (77 * rv + 150 * gv + 29 * bv) >> 8;
    }
    out.meanLuma = pixels ? double(lumaSum) / double(pixels) : 0.0;
    if (frameCount_ == 0 || frameCount_ == 5) {
        ALOGI("%s: frame#%u meanLinG=%.2f digitalGain=%.2f meanLuma=%.1f",
              spec_.name, frameCount_, meanLinG, digitalGain_, out.meanLuma);
    }
    frameCount_++;
    // Use the existing metering target and exposure ceiling. No image data
    // leaves this worker. Ignore flash-lit frames when metering AUTO.
    if (!light && spec_.torchSysfsPath) {
        const bool atLimit = hasExpCtrl_ && expMax_ > 0 && expCur_ >= expMax_ - expMax_ / 20;
        needsLight_ = out.meanLuma < 110.0 * 0.88 ||
                      (atLimit && (digitalGain_ > 1.0 || gainCur_ > gainMin_));
    }
    updateAutoExposure(out.meanLuma);
    return 0;
}

static void computeAspectCrop(uint32_t sw, uint32_t sh, uint32_t dw, uint32_t dh,
                              uint32_t& cx, uint32_t& cy, uint32_t& cw, uint32_t& ch) {
    // Preserve aspect ratio via center-crop when source (4:3) and destination (e.g. 16:9) differ.
    const uint64_t lhs = static_cast<uint64_t>(sw) * dh;
    const uint64_t rhs = static_cast<uint64_t>(dw) * sh;
    if (lhs > rhs) {
        // Source is wider than destination -> crop width.
        cw = static_cast<uint32_t>((static_cast<uint64_t>(sh) * dw) / dh);
        if (cw == 0 || cw > sw) cw = sw;
        ch = sh;
        cx = (sw - cw) / 2;
        cy = 0;
    } else if (lhs < rhs) {
        // Source is taller than destination -> crop height.
        cw = sw;
        ch = static_cast<uint32_t>((static_cast<uint64_t>(sw) * dh) / dw);
        if (ch == 0 || ch > sh) ch = sh;
        cx = 0;
        cy = (sh - ch) / 2;
    } else {
        cx = 0;
        cy = 0;
        cw = sw;
        ch = sh;
    }
}

void scaleRgbToYuv420(const RgbImage& src, uint8_t* yDst, uint32_t yStride,
                      uint8_t* uDst, uint32_t uStride, uint32_t uPixStride,
                      uint8_t* vDst, uint32_t vStride, uint32_t vPixStride,
                      uint32_t dstW, uint32_t dstH) {
    uint32_t cx, cy, cw, ch;
    computeAspectCrop(src.width, src.height, dstW, dstH, cx, cy, cw, ch);
    for (uint32_t y = 0; y < dstH; ++y) {
        uint32_t sy = cy + (y * ch) / dstH;
        const uint8_t* srow = src.rgb.data() + static_cast<size_t>(sy) * src.width * 3;
        uint8_t* yrow = yDst + static_cast<size_t>(y) * yStride;
        uint8_t* urow = uDst + static_cast<size_t>(y / 2) * uStride;
        uint8_t* vrow = vDst + static_cast<size_t>(y / 2) * vStride;
        for (uint32_t x = 0; x < dstW; ++x) {
            uint32_t sx = cx + (x * cw) / dstW;
            const uint8_t* p = srow + sx * 3;
            int r = p[0], g = p[1], b = p[2];
            yrow[x] = static_cast<uint8_t>(std::clamp(16 + ((66 * r + 129 * g + 25 * b + 128) >> 8),
                                                      16, 235));
            if ((y & 1) == 0 && (x & 1) == 0) {
                urow[(x / 2) * uPixStride] = static_cast<uint8_t>(
                    std::clamp(128 + ((-38 * r - 74 * g + 112 * b + 128) >> 8), 16, 240));
                vrow[(x / 2) * vPixStride] = static_cast<uint8_t>(
                    std::clamp(128 + ((112 * r - 94 * g - 18 * b + 128) >> 8), 16, 240));
            }
        }
    }
}

void scaleRgbToRgba8888(const RgbImage& src, uint8_t* dst, uint32_t dstStrideBytes,
                        uint32_t dstW, uint32_t dstH) {
    uint32_t cx, cy, cw, ch;
    computeAspectCrop(src.width, src.height, dstW, dstH, cx, cy, cw, ch);
    for (uint32_t y = 0; y < dstH; ++y) {
        uint32_t sy = cy + (y * ch) / dstH;
        const uint8_t* srow = src.rgb.data() + static_cast<size_t>(sy) * src.width * 3;
        uint8_t* drow = dst + static_cast<size_t>(y) * dstStrideBytes;
        for (uint32_t x = 0; x < dstW; ++x) {
            uint32_t sx = cx + (x * cw) / dstW;
            const uint8_t* p = srow + sx * 3;
            drow[4 * x + 0] = p[0];
            drow[4 * x + 1] = p[1];
            drow[4 * x + 2] = p[2];
            drow[4 * x + 3] = 0xFF;
        }
    }
}

int encodeRgbToJpeg(const RgbImage& src, uint32_t dstW, uint32_t dstH,
                    int quality, std::vector<uint8_t>& outJpeg) {
    std::vector<uint8_t> scaled;
    const uint8_t* rgbPtr = src.rgb.data();
    if (dstW != src.width || dstH != src.height) {
        uint32_t cx, cy, cw, ch;
        computeAspectCrop(src.width, src.height, dstW, dstH, cx, cy, cw, ch);
        scaled.resize(static_cast<size_t>(dstW) * dstH * 3);
        for (uint32_t y = 0; y < dstH; ++y) {
            uint32_t sy = cy + (y * ch) / dstH;
            const uint8_t* srow = src.rgb.data() + static_cast<size_t>(sy) * src.width * 3;
            uint8_t* drow = scaled.data() + static_cast<size_t>(y) * dstW * 3;
            for (uint32_t x = 0; x < dstW; ++x) {
                uint32_t sx = cx + (x * cw) / dstW;
                memcpy(drow + x * 3, srow + sx * 3, 3);
            }
        }
        rgbPtr = scaled.data();
    }

    jpeg_compress_struct cinfo{};
    jpeg_error_mgr jerr{};
    cinfo.err = jpeg_std_error(&jerr);
    jpeg_create_compress(&cinfo);

    unsigned char* memBuf = nullptr;
    unsigned long memSize = 0;
    jpeg_mem_dest(&cinfo, &memBuf, &memSize);

    cinfo.image_width = dstW;
    cinfo.image_height = dstH;
    cinfo.input_components = 3;
    cinfo.in_color_space = JCS_RGB;
    jpeg_set_defaults(&cinfo);
    jpeg_set_quality(&cinfo, std::clamp(quality, 50, 100), TRUE);
    jpeg_start_compress(&cinfo, TRUE);

    while (cinfo.next_scanline < cinfo.image_height) {
        JSAMPROW row = const_cast<JSAMPROW>(rgbPtr + static_cast<size_t>(cinfo.next_scanline) * dstW * 3);
        jpeg_write_scanlines(&cinfo, &row, 1);
    }
    jpeg_finish_compress(&cinfo);
    jpeg_destroy_compress(&cinfo);

    if (!memBuf || memSize == 0) {
        free(memBuf);
        return -EIO;
    }
    outJpeg.assign(memBuf, memBuf + memSize);
    free(memBuf);
    return 0;
}

}  // namespace tb371fc::camera
