// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace tb371fc::camera {

enum class BayerOrder {
    kGRBG,  // S5K4H7 rear
    kGBRG,  // HI1339 front (chart-verified GBRG CFA)
};

struct SensorSpec {
    int id;
    const char* name;
    const char* sensorPrefix;
    const char* csiphyName;
    const char* csidName;
    const char* vfeName;
    const char* videoName;
    const char* afSubdevName;   // nullptr if fixed focus
    const char* torchSysfsPath; // nullptr if no flash
    bool facingBack;
    int orientationDeg;
    uint32_t rawWidth;
    uint32_t rawHeight;
    uint32_t mbusCode;
    uint32_t v4l2PixFmt;
    BayerOrder bayer;
    int blackLevel;
    float focalLengthMm;
    float physicalWidthMm;
    float physicalHeightMm;
};

struct RgbImage {
    uint32_t width = 0;
    uint32_t height = 0;
    std::vector<uint8_t> rgb;  // 3 bytes/pixel (R, G, B)
    int64_t timestampNs = 0;
    uint32_t sequence = 0;
    double meanLuma = 0.0;
};

const SensorSpec& getSensorSpec(int id);
bool probeSensorPresent(const SensorSpec& spec, const char* mediaPath = "/dev/media0");

// Torch control for rear flash LED (/sys/class/leds/white:torch/brightness).
int setTorchBrightness(const char* sysfsPath, int brightness);
int getTorchBrightness(const char* sysfsPath, int* outBrightness);

// Single-owner V4L2 CAMSS capture session for one sensor (rear or front).
class StillLight;
class CamssSensor {
  public:
    explicit CamssSensor(const SensorSpec& spec);
    ~CamssSensor();
    CamssSensor(const CamssSensor&) = delete;
    CamssSensor& operator=(const CamssSensor&) = delete;

    int start(const char* mediaPath = "/dev/media0");
    void stop();
    bool isRunning() const { return running_; }

    // Dequeues one real RAW10 frame. When fullRes is true, runs full-sensor
    // bilinear demosaic (8MP rear / 13MP front); otherwise fast 4x4 preview bin.
    int captureFrame(RgbImage& out, int interruptFd = -1, bool fullRes = false,
                     StillLight* light = nullptr);
    bool needsLight() const { return needsLight_; }

    // Rear GT9772 VCM actuator focus control (140..820). Returns -ENOTSUP if no AF.
    int setFocusPosition(int pos);
    int getFocusPosition() const { return focusPos_; }
    bool hasFocusMotor() const { return afFd_ >= 0; }

    int64_t lastExposureNs() const { return exposureNs_; }
    int32_t lastIso() const { return iso_; }

  private:
    struct MmapBuf {
        void* addr = nullptr;
        size_t len = 0;
    };

    void updateAutoExposure(double meanLuma);

    const SensorSpec& spec_;
    int sensorFd_ = -1;
    int videoFd_ = -1;
    int afFd_ = -1;
    bool running_ = false;
    uint32_t rawStride_ = 0;
    uint32_t bufCount_ = 0;
    MmapBuf bufs_[4]{};

    // AE state
    int expMin_ = 16;
    int expMax_ = 2400;
    int expCur_ = 976;
    int gainMin_ = 32;
    int gainMax_ = 512;
    int gainCur_ = 64;
    bool needsLight_ = false;
    bool hasExpCtrl_ = false;
    bool hasGainCtrl_ = false;
    int64_t exposureNs_ = 16000000;
    int32_t iso_ = 100;
    double digitalGain_ = 1.0;
    double wbGainR_ = 1.65;
    double wbGainB_ = 1.65;
    uint32_t frameCount_ = 0;

    // AF state
    int focusPos_ = 350;
};

// Scaling & encoding utilities (RGB24 -> YCbCr_420_888, RGBX_8888, JPEG BLOB).
void scaleRgbToYuv420(const RgbImage& src, uint8_t* yDst, uint32_t yStride,
                      uint8_t* uDst, uint32_t uStride, uint32_t uPixStride,
                      uint8_t* vDst, uint32_t vStride, uint32_t vPixStride,
                      uint32_t dstW, uint32_t dstH);

void scaleRgbToRgba8888(const RgbImage& src, uint8_t* dst, uint32_t dstStrideBytes,
                        uint32_t dstW, uint32_t dstH);

int encodeRgbToJpeg(const RgbImage& src, uint32_t dstW, uint32_t dstH,
                    int quality, std::vector<uint8_t>& outJpeg);

}  // namespace tb371fc::camera
