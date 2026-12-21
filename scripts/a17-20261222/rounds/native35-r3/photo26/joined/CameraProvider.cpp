// SPDX-License-Identifier: Apache-2.0
#define LOG_TAG "TB371FCCamProvider"

#include "CameraProvider.h"
#include "StillLight.h"

#include <aidl/android/hardware/camera/common/Status.h>
#include <aidl/android/hardware/camera/common/TorchModeStatus.h>
#include <aidl/android/hardware/camera/device/BufferStatus.h>
#include <aidl/android/hardware/camera/device/CaptureResult.h>
#include <aidl/android/hardware/camera/device/ErrorCode.h>
#include <aidl/android/hardware/camera/device/NotifyMsg.h>
#include <aidl/android/hardware/camera/device/ShutterMsg.h>
#include <aidl/android/hardware/camera/device/StreamBuffer.h>
#include <aidl/android/hardware/camera/device/StreamType.h>
#include <aidl/android/hardware/graphics/common/BufferUsage.h>
#include <aidl/android/hardware/graphics/common/PixelFormat.h>
#include <aidlcommonsupport/NativeHandle.h>
#include <log/log.h>
#include <sync/sync.h>
#include <sys/eventfd.h>
#include <system/camera_metadata.h>
#include <system/graphics.h>
#include <unistd.h>

#include <algorithm>
#include <cstring>

namespace tb371fc::camera {
namespace {

using ::aidl::android::hardware::camera::common::Status;
using ::aidl::android::hardware::camera::device::BufferStatus;
using ::aidl::android::hardware::camera::device::CaptureResult;
using ::aidl::android::hardware::camera::device::ErrorCode;
using ::aidl::android::hardware::camera::device::ErrorMsg;
using ::aidl::android::hardware::camera::device::NotifyMsg;
using ::aidl::android::hardware::camera::device::ShutterMsg;
using ::aidl::android::hardware::camera::device::StreamBuffer;
using ::aidl::android::hardware::camera::device::StreamType;
using ::aidl::android::hardware::graphics::common::BufferUsage;
using ::aidl::android::hardware::graphics::common::PixelFormat;
using ::android::GraphicBufferMapper;
using ::android::Rect;

constexpr int32_t kMaxJpegSize = 8 * 1024 * 1024;
constexpr uint16_t kCamera3JpegBlobId = 0x00FF;

struct Camera3JpegBlob {
    uint16_t jpeg_blob_id;
    uint32_t jpeg_size;
};

ScopedAStatus statusErr(Status s) {
    return ScopedAStatus::fromServiceSpecificError(static_cast<int32_t>(s));
}

void addEntry(camera_metadata_t** meta, uint32_t tag, const void* data, size_t count) {
    if (!*meta) return;
    if (add_camera_metadata_entry(*meta, tag, data, count) != 0) {
        size_t newEntries = get_camera_metadata_entry_capacity(*meta) * 2 + 16;
        size_t newData = get_camera_metadata_data_capacity(*meta) * 2 + 1024;
        camera_metadata_t* grown = allocate_camera_metadata(newEntries, newData);
        append_camera_metadata(grown, *meta);
        free_camera_metadata(*meta);
        *meta = grown;
        add_camera_metadata_entry(*meta, tag, data, count);
    }
}

CameraMetadata packMetadata(camera_metadata_t* raw) {
    CameraMetadata out;
    if (!raw) return out;
    sort_camera_metadata(raw);
    size_t sz = get_camera_metadata_size(raw);
    out.metadata.resize(sz);
    memcpy(out.metadata.data(), raw, sz);
    free_camera_metadata(raw);
    return out;
}

CameraMetadata buildStaticCharacteristics(const SensorSpec& spec) {
    camera_metadata_t* m = allocate_camera_metadata(128, 4096);

    const uint8_t hwLevel = ANDROID_INFO_SUPPORTED_HARDWARE_LEVEL_LIMITED;
    addEntry(&m, ANDROID_INFO_SUPPORTED_HARDWARE_LEVEL, &hwLevel, 1);

    const uint8_t facing = spec.facingBack ? ANDROID_LENS_FACING_BACK : ANDROID_LENS_FACING_FRONT;
    addEntry(&m, ANDROID_LENS_FACING, &facing, 1);

    const int32_t orient = spec.orientationDeg;
    addEntry(&m, ANDROID_SENSOR_ORIENTATION, &orient, 1);

    const uint8_t tsSrc = ANDROID_SENSOR_INFO_TIMESTAMP_SOURCE_UNKNOWN;
    addEntry(&m, ANDROID_SENSOR_INFO_TIMESTAMP_SOURCE, &tsSrc, 1);

    const int32_t activeArr[4] = {0, 0, int32_t(spec.rawWidth), int32_t(spec.rawHeight)};
    addEntry(&m, ANDROID_SENSOR_INFO_ACTIVE_ARRAY_SIZE, activeArr, 4);
    addEntry(&m, ANDROID_SENSOR_INFO_PRE_CORRECTION_ACTIVE_ARRAY_SIZE, activeArr, 4);

    const int32_t pixelArr[2] = {int32_t(spec.rawWidth), int32_t(spec.rawHeight)};
    addEntry(&m, ANDROID_SENSOR_INFO_PIXEL_ARRAY_SIZE, pixelArr, 2);

    const float physSize[2] = {spec.physicalWidthMm, spec.physicalHeightMm};
    addEntry(&m, ANDROID_SENSOR_INFO_PHYSICAL_SIZE, physSize, 2);

    const int32_t sensRange[2] = {100, 1600};
    addEntry(&m, ANDROID_SENSOR_INFO_SENSITIVITY_RANGE, sensRange, 2);

    const int64_t expRange[2] = {100000LL, 100000000LL};
    addEntry(&m, ANDROID_SENSOR_INFO_EXPOSURE_TIME_RANGE, expRange, 2);

    const int64_t maxFrameDur = 100000000LL;
    addEntry(&m, ANDROID_SENSOR_INFO_MAX_FRAME_DURATION, &maxFrameDur, 1);

    const float focal = spec.focalLengthMm;
    addEntry(&m, ANDROID_LENS_INFO_AVAILABLE_FOCAL_LENGTHS, &focal, 1);
    const float aperture = 2.0f;
    addEntry(&m, ANDROID_LENS_INFO_AVAILABLE_APERTURES, &aperture, 1);
    const float minFocus = spec.afSubdevName ? 10.0f : 0.0f;
    addEntry(&m, ANDROID_LENS_INFO_MINIMUM_FOCUS_DISTANCE, &minFocus, 1);
    const float hyperfocal = spec.afSubdevName ? 0.5f : 0.0f;
    addEntry(&m, ANDROID_LENS_INFO_HYPERFOCAL_DISTANCE, &hyperfocal, 1);
    const uint8_t focusCal = ANDROID_LENS_INFO_FOCUS_DISTANCE_CALIBRATION_UNCALIBRATED;
    addEntry(&m, ANDROID_LENS_INFO_FOCUS_DISTANCE_CALIBRATION, &focusCal, 1);

    const uint8_t flashAvail = spec.torchSysfsPath ? ANDROID_FLASH_INFO_AVAILABLE_TRUE
                                                   : ANDROID_FLASH_INFO_AVAILABLE_FALSE;
    addEntry(&m, ANDROID_FLASH_INFO_AVAILABLE, &flashAvail, 1);
    if (spec.torchSysfsPath) {
        const int32_t maxTorch = TorchController::kMaximum;
        const int32_t defTorch = TorchController::kDefault;
        addEntry(&m, ANDROID_FLASH_INFO_STRENGTH_MAXIMUM_LEVEL, &maxTorch, 1);
        addEntry(&m, ANDROID_FLASH_INFO_STRENGTH_DEFAULT_LEVEL, &defTorch, 1);
    }

    const uint8_t caps[] = {ANDROID_REQUEST_AVAILABLE_CAPABILITIES_BACKWARD_COMPATIBLE};
    addEntry(&m, ANDROID_REQUEST_AVAILABLE_CAPABILITIES, caps, 1);

    const int32_t maxOut[3] = {0, 2, 1};
    addEntry(&m, ANDROID_REQUEST_MAX_NUM_OUTPUT_STREAMS, maxOut, 3);
    const int32_t maxIn = 0;
    addEntry(&m, ANDROID_REQUEST_MAX_NUM_INPUT_STREAMS, &maxIn, 1);
    const uint8_t pipeDepth = 4;
    addEntry(&m, ANDROID_REQUEST_PIPELINE_MAX_DEPTH, &pipeDepth, 1);
    const int32_t partialCount = 1;
    addEntry(&m, ANDROID_REQUEST_PARTIAL_RESULT_COUNT, &partialCount, 1);

    const int32_t syncLat = ANDROID_SYNC_MAX_LATENCY_UNKNOWN;
    addEntry(&m, ANDROID_SYNC_MAX_LATENCY, &syncLat, 1);

    const float maxZoom = 1.0f;
    addEntry(&m, ANDROID_SCALER_AVAILABLE_MAX_DIGITAL_ZOOM, &maxZoom, 1);
    const uint8_t cropType = ANDROID_SCALER_CROPPING_TYPE_CENTER_ONLY;
    addEntry(&m, ANDROID_SCALER_CROPPING_TYPE, &cropType, 1);

    // Supported stream sizes (all 4:3 or 16:9 matching sensor aspect).
    const int32_t natW = int32_t(spec.rawWidth / 4);
    const int32_t natH = int32_t(spec.rawHeight / 4);
    const std::vector<std::pair<int32_t, int32_t>> sizes = {
        {1600, 1200},
        {1280, 960},
        {1280, 720},
        {natW, natH},
        {640, 480},
    };
    const int32_t formats[] = {
        HAL_PIXEL_FORMAT_IMPLEMENTATION_DEFINED,
        HAL_PIXEL_FORMAT_YCbCr_420_888,
        HAL_PIXEL_FORMAT_BLOB,
    };
    std::vector<int32_t> streamCfgs;
    std::vector<int64_t> minDurs;
    std::vector<int64_t> stallDurs;
    for (int32_t fmt : formats) {
        if (fmt == HAL_PIXEL_FORMAT_BLOB || fmt == HAL_PIXEL_FORMAT_YCbCr_420_888) {
            const int32_t fw = int32_t(spec.rawWidth);
            const int32_t fh = int32_t(spec.rawHeight);
            streamCfgs.insert(streamCfgs.end(),
                              {fmt, fw, fh, ANDROID_SCALER_AVAILABLE_STREAM_CONFIGURATIONS_OUTPUT});
            minDurs.insert(minDurs.end(), {fmt, fw, fh, 33333333LL});
            stallDurs.insert(stallDurs.end(),
                             {fmt, fw, fh, fmt == HAL_PIXEL_FORMAT_BLOB ? 100000000LL : 0LL});
        }
        for (auto [w, h] : sizes) {
            streamCfgs.insert(streamCfgs.end(),
                              {fmt, w, h, ANDROID_SCALER_AVAILABLE_STREAM_CONFIGURATIONS_OUTPUT});
            minDurs.insert(minDurs.end(), {fmt, w, h, 33333333LL});
            stallDurs.insert(stallDurs.end(),
                             {fmt, w, h, fmt == HAL_PIXEL_FORMAT_BLOB ? 100000000LL : 0LL});
        }
    }
    addEntry(&m, ANDROID_SCALER_AVAILABLE_STREAM_CONFIGURATIONS, streamCfgs.data(),
             streamCfgs.size());
    addEntry(&m, ANDROID_SCALER_AVAILABLE_MIN_FRAME_DURATIONS, minDurs.data(), minDurs.size());
    addEntry(&m, ANDROID_SCALER_AVAILABLE_STALL_DURATIONS, stallDurs.data(), stallDurs.size());

    addEntry(&m, ANDROID_JPEG_MAX_SIZE, &kMaxJpegSize, 1);
    const int32_t thumbSizes[] = {0, 0, 320, 240};
    addEntry(&m, ANDROID_JPEG_AVAILABLE_THUMBNAIL_SIZES, thumbSizes, 4);

    // Control modes
    const int32_t maxRegions[3] = {1, 0, spec.afSubdevName ? 1 : 0};
    addEntry(&m, ANDROID_CONTROL_MAX_REGIONS, maxRegions, 3);
    const uint8_t aeModes[] = {ANDROID_CONTROL_AE_MODE_ON,
                               ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH,
                               ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH};
    addEntry(&m, ANDROID_CONTROL_AE_AVAILABLE_MODES, aeModes,
             spec.torchSysfsPath ? std::size(aeModes) : 1);
    const int32_t fpsRanges[] = {15, 30, 30, 30};
    addEntry(&m, ANDROID_CONTROL_AE_AVAILABLE_TARGET_FPS_RANGES, fpsRanges, 4);
    const int32_t aeCompRange[] = {0, 0};
    addEntry(&m, ANDROID_CONTROL_AE_COMPENSATION_RANGE, aeCompRange, 2);
    const camera_metadata_rational_t aeStep = {1, 1};
    addEntry(&m, ANDROID_CONTROL_AE_COMPENSATION_STEP, &aeStep, 1);
    const uint8_t aeLock = ANDROID_CONTROL_AE_LOCK_AVAILABLE_FALSE;
    addEntry(&m, ANDROID_CONTROL_AE_LOCK_AVAILABLE, &aeLock, 1);

    const uint8_t awbModes[] = {ANDROID_CONTROL_AWB_MODE_AUTO};
    addEntry(&m, ANDROID_CONTROL_AWB_AVAILABLE_MODES, awbModes, 1);
    const uint8_t awbLock = ANDROID_CONTROL_AWB_LOCK_AVAILABLE_FALSE;
    addEntry(&m, ANDROID_CONTROL_AWB_LOCK_AVAILABLE, &awbLock, 1);

    if (spec.afSubdevName) {
        const uint8_t afModes[] = {
            ANDROID_CONTROL_AF_MODE_OFF,
            ANDROID_CONTROL_AF_MODE_AUTO,
            ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE,
            ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO,
        };
        addEntry(&m, ANDROID_CONTROL_AF_AVAILABLE_MODES, afModes, sizeof(afModes));
    } else {
        const uint8_t afModes[] = {ANDROID_CONTROL_AF_MODE_OFF};
        addEntry(&m, ANDROID_CONTROL_AF_AVAILABLE_MODES, afModes, 1);
    }

    const uint8_t abModes[] = {ANDROID_CONTROL_AE_ANTIBANDING_MODE_AUTO};
    addEntry(&m, ANDROID_CONTROL_AE_AVAILABLE_ANTIBANDING_MODES, abModes, 1);
    const uint8_t ctrlModes[] = {ANDROID_CONTROL_MODE_AUTO};
    addEntry(&m, ANDROID_CONTROL_AVAILABLE_MODES, ctrlModes, 1);
    const uint8_t sceneModes[] = {ANDROID_CONTROL_SCENE_MODE_DISABLED};
    addEntry(&m, ANDROID_CONTROL_AVAILABLE_SCENE_MODES, sceneModes, 1);
    const uint8_t effects[] = {ANDROID_CONTROL_EFFECT_MODE_OFF};
    addEntry(&m, ANDROID_CONTROL_AVAILABLE_EFFECTS, effects, 1);
    const uint8_t stab[] = {ANDROID_CONTROL_VIDEO_STABILIZATION_MODE_OFF};
    addEntry(&m, ANDROID_CONTROL_AVAILABLE_VIDEO_STABILIZATION_MODES, stab, 1);

    const uint8_t faceModes[] = {ANDROID_STATISTICS_FACE_DETECT_MODE_OFF};
    addEntry(&m, ANDROID_STATISTICS_INFO_AVAILABLE_FACE_DETECT_MODES, faceModes, 1);
    const int32_t maxFaces = 0;
    addEntry(&m, ANDROID_STATISTICS_INFO_MAX_FACE_COUNT, &maxFaces, 1);

    const uint8_t nrModes[] = {ANDROID_NOISE_REDUCTION_MODE_OFF};
    addEntry(&m, ANDROID_NOISE_REDUCTION_AVAILABLE_NOISE_REDUCTION_MODES, nrModes, 1);
    const uint8_t lensShading[] = {ANDROID_SHADING_MODE_OFF};
    addEntry(&m, ANDROID_SHADING_AVAILABLE_MODES, lensShading, 1);
    const uint8_t abCorr[] = {ANDROID_COLOR_CORRECTION_ABERRATION_MODE_OFF};
    addEntry(&m, ANDROID_COLOR_CORRECTION_AVAILABLE_ABERRATION_MODES, abCorr, 1);
    const uint8_t ois[] = {ANDROID_LENS_OPTICAL_STABILIZATION_MODE_OFF};
    addEntry(&m, ANDROID_LENS_INFO_AVAILABLE_OPTICAL_STABILIZATION, ois, 1);

    const int32_t reqKeys[] = {
        ANDROID_CONTROL_MODE,          ANDROID_CONTROL_AE_MODE,
        ANDROID_CONTROL_AF_MODE,       ANDROID_CONTROL_AF_TRIGGER,
        ANDROID_CONTROL_AWB_MODE,      ANDROID_CONTROL_AE_TARGET_FPS_RANGE,
        ANDROID_CONTROL_CAPTURE_INTENT, ANDROID_FLASH_MODE,
        ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER,
        ANDROID_JPEG_QUALITY,          ANDROID_JPEG_ORIENTATION,
        ANDROID_SCALER_CROP_REGION,
    };
    addEntry(&m, ANDROID_REQUEST_AVAILABLE_REQUEST_KEYS, reqKeys, std::size(reqKeys));
    int32_t resultKeys[std::size(reqKeys) + 2]{};
    std::copy(std::begin(reqKeys), std::end(reqKeys), resultKeys);
    resultKeys[std::size(reqKeys)] = ANDROID_FLASH_STATE;
    resultKeys[std::size(reqKeys) + 1] = ANDROID_CONTROL_AE_STATE;
    addEntry(&m, ANDROID_REQUEST_AVAILABLE_RESULT_KEYS, resultKeys, std::size(resultKeys));

    return packMetadata(m);
}

CameraMetadata buildDefaultRequest(const SensorSpec& spec, RequestTemplate type) {
    camera_metadata_t* m = allocate_camera_metadata(32, 1024);

    const uint8_t ctrlMode = ANDROID_CONTROL_MODE_AUTO;
    addEntry(&m, ANDROID_CONTROL_MODE, &ctrlMode, 1);
    const uint8_t aeMode = ANDROID_CONTROL_AE_MODE_ON;
    addEntry(&m, ANDROID_CONTROL_AE_MODE, &aeMode, 1);
    const uint8_t awbMode = ANDROID_CONTROL_AWB_MODE_AUTO;
    addEntry(&m, ANDROID_CONTROL_AWB_MODE, &awbMode, 1);
    const uint8_t afMode = spec.afSubdevName ? ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE
                                             : ANDROID_CONTROL_AF_MODE_OFF;
    addEntry(&m, ANDROID_CONTROL_AF_MODE, &afMode, 1);
    const uint8_t afTrig = ANDROID_CONTROL_AF_TRIGGER_IDLE;
    addEntry(&m, ANDROID_CONTROL_AF_TRIGGER, &afTrig, 1);
    const uint8_t flashMode = ANDROID_FLASH_MODE_OFF;
    addEntry(&m, ANDROID_FLASH_MODE, &flashMode, 1);
    const uint8_t aeTrigger = ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_IDLE;
    addEntry(&m, ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER, &aeTrigger, 1);
    const int32_t fps[2] = {15, 30};
    addEntry(&m, ANDROID_CONTROL_AE_TARGET_FPS_RANGE, fps, 2);
    const uint8_t quality = 90;
    addEntry(&m, ANDROID_JPEG_QUALITY, &quality, 1);
    const int32_t jpegOrient = 0;
    addEntry(&m, ANDROID_JPEG_ORIENTATION, &jpegOrient, 1);
    const int32_t crop[4] = {0, 0, int32_t(spec.rawWidth), int32_t(spec.rawHeight)};
    addEntry(&m, ANDROID_SCALER_CROP_REGION, crop, 4);

    uint8_t intent = ANDROID_CONTROL_CAPTURE_INTENT_PREVIEW;
    if (type == RequestTemplate::STILL_CAPTURE) {
        intent = ANDROID_CONTROL_CAPTURE_INTENT_STILL_CAPTURE;
    } else if (type == RequestTemplate::VIDEO_RECORD) {
        intent = ANDROID_CONTROL_CAPTURE_INTENT_VIDEO_RECORD;
    } else if (type == RequestTemplate::VIDEO_SNAPSHOT) {
        intent = ANDROID_CONTROL_CAPTURE_INTENT_VIDEO_SNAPSHOT;
    }
    addEntry(&m, ANDROID_CONTROL_CAPTURE_INTENT, &intent, 1);
    return packMetadata(m);
}

}  // namespace

// ======================== Tb371fcCameraSession ========================

Tb371fcCameraSession::Tb371fcCameraSession(int camId,
                                           std::shared_ptr<ICameraDeviceCallback> callback,
                                           std::shared_ptr<TorchController> torch)
    : spec_(getSensorSpec(camId)), callback_(std::move(callback)),
      torch_(std::move(torch)), sensor_(spec_) {
    reqQueue_ = std::make_unique<AidlMessageQueue<int8_t, SynchronizedReadWrite>>(1024 * 1024);
    resQueue_ = std::make_unique<AidlMessageQueue<int8_t, SynchronizedReadWrite>>(1024 * 1024);
    interruptFd_ = eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC);
}

Tb371fcCameraSession::~Tb371fcCameraSession() {
    close();
    if (interruptFd_ >= 0) ::close(interruptFd_);
}

void Tb371fcCameraSession::stopWorkerLocked() {
    flushing_ = true;
    if (interruptFd_ >= 0) {
        uint64_t one = 1;
        (void)write(interruptFd_, &one, sizeof(one));
    }
    cv_.notify_all();
}

void Tb371fcCameraSession::freeBufferCacheLocked() {
    auto& mapper = GraphicBufferMapper::get();
    for (auto& [key, handle] : bufferCache_) {
        if (handle) mapper.freeBuffer(handle);
    }
    bufferCache_.clear();
}

ScopedAStatus Tb371fcCameraSession::close() {
    std::thread toJoin;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_) return ScopedAStatus::ok();
        closed_ = true;
        stopWorkerLocked();
        toJoin = std::move(worker_);
    }
    if (toJoin.joinable()) toJoin.join();

    std::lock_guard<std::mutex> g(lock_);
    for (auto& req : queue_) {
        for (auto& b : req.buffers) {
            if (b.acquireFenceFd >= 0) ::close(b.acquireFenceFd);
        }
    }
    queue_.clear();
    sensor_.stop();
    freeBufferCacheLocked();
    streams_.clear();
    if (torch_) torch_->endCamera();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::configureStreams(
    const StreamConfiguration& requestedConfiguration, std::vector<HalStream>* _aidl_return) {
    if (requestedConfiguration.streams.empty()) return statusErr(Status::ILLEGAL_ARGUMENT);

    std::thread toJoin;
    {
        std::lock_guard<std::mutex> g(lock_);
        if (closed_) return statusErr(Status::INTERNAL_ERROR);
        stopWorkerLocked();
        toJoin = std::move(worker_);
    }
    if (toJoin.joinable()) toJoin.join();

    std::lock_guard<std::mutex> g(lock_);
    if (interruptFd_ >= 0) {
        uint64_t drain = 0;
        (void)read(interruptFd_, &drain, sizeof(drain));
    }
    flushing_ = false;
    sensor_.stop();
    freeBufferCacheLocked();
    streams_.clear();
    _aidl_return->clear();

    for (const Stream& s : requestedConfiguration.streams) {
        if (s.streamType != StreamType::OUTPUT || s.width <= 0 || s.height <= 0) {
            return statusErr(Status::ILLEGAL_ARGUMENT);
        }
        StreamInfo info;
        info.id = s.id;
        info.width = static_cast<uint32_t>(s.width);
        info.height = static_cast<uint32_t>(s.height);
        info.format = static_cast<int32_t>(s.format);

        HalStream hs{};
        hs.id = s.id;
        hs.overrideDataSpace = s.dataSpace;
        hs.maxBuffers = 4;
        hs.physicalCameraId = "";
        hs.supportOffline = false;

        if (s.format == PixelFormat::BLOB) {
            hs.overrideFormat = PixelFormat::BLOB;
            hs.producerUsage = static_cast<BufferUsage>(
                static_cast<uint64_t>(BufferUsage::CPU_WRITE_OFTEN));
        } else if (s.format == PixelFormat::IMPLEMENTATION_DEFINED) {
            // SurfaceFlinger preview prefers linear RGBA_8888/RGBX_8888 or NV12;
            // using RGBA_8888 avoids GaneshBackendTexture format-34 issues.
            hs.overrideFormat = PixelFormat::RGBA_8888;
            hs.producerUsage = static_cast<BufferUsage>(
                static_cast<uint64_t>(BufferUsage::CPU_WRITE_OFTEN));
            info.format = HAL_PIXEL_FORMAT_RGBA_8888;
        } else {
            hs.overrideFormat = PixelFormat::YCBCR_420_888;
            hs.producerUsage = static_cast<BufferUsage>(
                static_cast<uint64_t>(BufferUsage::CPU_WRITE_OFTEN));
            info.format = HAL_PIXEL_FORMAT_YCbCr_420_888;
        }
        info.usage = static_cast<uint64_t>(hs.producerUsage);
        streams_[s.id] = info;
        _aidl_return->push_back(hs);
    }

    int rc = sensor_.start();
    if (rc < 0) {
        ALOGE("%s: sensor start failed: %d", spec_.name, rc);
        return statusErr(Status::INTERNAL_ERROR);
    }

    // Trigger an automatic 2-phase CDAF sweep after AE settles (~330ms) on rear camera open.
    afPhase_ = AfPhase::kIdle;
    afInitialCountdown_ = sensor_.hasFocusMotor() ? 10 : -1;
    afMoveNs_ = 0;
    afWaitSettle_ = false;
    afState_ = ANDROID_CONTROL_AF_STATE_INACTIVE;
    lastAfMode_ = spec_.afSubdevName ? ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE
                                     : ANDROID_CONTROL_AF_MODE_OFF;
    afRoiNorm_[0] = 0.25f;
    afRoiNorm_[1] = 0.25f;
    afRoiNorm_[2] = 0.75f;
    afRoiNorm_[3] = 0.75f;

    lastLight_ = {};
    worker_ = std::thread(&Tb371fcCameraSession::workerLoop, this);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::configureStreamsV2(
    const StreamConfiguration& requestedConfiguration, ConfigureStreamsRet* _aidl_return) {
    _aidl_return->halStreams.clear();
    return configureStreams(requestedConfiguration, &_aidl_return->halStreams);
}

ScopedAStatus Tb371fcCameraSession::constructDefaultRequestSettings(RequestTemplate type,
                                                                    CameraMetadata* _aidl_return) {
    *_aidl_return = buildDefaultRequest(spec_, type);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::flush() {
    std::deque<PendingRequest> dropped;
    {
        std::unique_lock<std::mutex> lk(lock_);
        flushing_ = true;
        if (interruptFd_ >= 0) {
            uint64_t one = 1;
            (void)write(interruptFd_, &one, sizeof(one));
        }
        dropped.swap(queue_);
        cv_.notify_all();
        // Wait for any in-flight processOne() to finish before returning
        // queued error results so CameraService never sees overlapped callbacks.
        idleCv_.wait(lk, [&] { return !processing_; });
    }

    {
        std::lock_guard<std::mutex> cg(cbLock_);
        for (auto& req : dropped) {
            NotifyMsg em{};
            em.set<NotifyMsg::Tag::error>(ErrorMsg{req.frameNumber, -1, ErrorCode::ERROR_REQUEST});
            callback_->notify({em});
            CaptureResult res{};
            res.frameNumber = req.frameNumber;
            res.partialResult = 0;
            res.inputBuffer.streamId = -1;
            for (auto& b : req.buffers) {
                StreamBuffer sb{};
                sb.streamId = b.streamId;
                sb.bufferId = b.bufferId;
                sb.status = BufferStatus::ERROR;
                if (b.acquireFenceFd >= 0) ::close(b.acquireFenceFd);
                res.outputBuffers.push_back(std::move(sb));
            }
            std::vector<CaptureResult> results;
            results.push_back(std::move(res));
            callback_->processCaptureResult(results);
        }
    }

    std::lock_guard<std::mutex> g(lock_);
    if (interruptFd_ >= 0) {
        uint64_t drain = 0;
        (void)read(interruptFd_, &drain, sizeof(drain));
    }
    flushing_ = false;
    cv_.notify_all();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::getCaptureRequestMetadataQueue(
    MQDescriptor<int8_t, SynchronizedReadWrite>* _aidl_return) {
    *_aidl_return = reqQueue_->dupeDesc();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::getCaptureResultMetadataQueue(
    MQDescriptor<int8_t, SynchronizedReadWrite>* _aidl_return) {
    *_aidl_return = resQueue_->dupeDesc();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::isReconfigurationRequired(const CameraMetadata&,
                                                              const CameraMetadata&,
                                                              bool* _aidl_return) {
    *_aidl_return = false;
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::processCaptureRequest(
    const std::vector<CaptureRequest>& requests, const std::vector<BufferCache>& cachesToRemove,
    int32_t* _aidl_return) {
    std::lock_guard<std::mutex> g(lock_);
    if (closed_) return statusErr(Status::INTERNAL_ERROR);

    auto& mapper = GraphicBufferMapper::get();
    for (const auto& rem : cachesToRemove) {
        auto it = bufferCache_.find({rem.streamId, rem.bufferId});
        if (it != bufferCache_.end()) {
            mapper.freeBuffer(it->second);
            bufferCache_.erase(it);
        }
    }

    int32_t processed = 0;
    for (const auto& r : requests) {
        PendingRequest pr;
        pr.frameNumber = r.frameNumber;

        // Drain request metadata from FMQ if present.
        std::vector<uint8_t> settingsBytes;
        if (r.fmqSettingsSize > 0) {
            settingsBytes.resize(static_cast<size_t>(r.fmqSettingsSize));
            if (!reqQueue_->read(reinterpret_cast<int8_t*>(settingsBytes.data()), settingsBytes.size()))
                return statusErr(Status::ILLEGAL_ARGUMENT);
        } else if (!r.settings.metadata.empty()) {
            settingsBytes = r.settings.metadata;
        }
        if (settingsBytes.empty()) {
            pr.light = lastLight_;
            pr.afMode = lastAfMode_;
        } else {
            const camera_metadata_t* meta =
                reinterpret_cast<const camera_metadata_t*>(settingsBytes.data());
            camera_metadata_ro_entry_t e{};
            auto getByte = [&](uint32_t key, uint8_t& value) {
                camera_metadata_ro_entry_t field{};
                if (find_camera_metadata_ro_entry(meta, key, &field) == 0 &&
                    field.type == TYPE_BYTE && field.count == 1)
                    value = field.data.u8[0];
            };
            getByte(ANDROID_CONTROL_CAPTURE_INTENT, pr.light.intent);
            getByte(ANDROID_CONTROL_AF_MODE, pr.afMode);
            getByte(ANDROID_CONTROL_AE_MODE, pr.light.aeMode);
            getByte(ANDROID_FLASH_MODE, pr.light.flashMode);
            getByte(ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER, pr.aeTrigger);
            if (find_camera_metadata_ro_entry(meta, ANDROID_JPEG_QUALITY, &e) == 0 &&
                e.count > 0) {
                pr.jpegQuality = e.data.u8[0];
            }
            if (find_camera_metadata_ro_entry(meta, ANDROID_CONTROL_AF_REGIONS, &e) == 0 &&
                e.count >= 5 && e.data.i32[4] > 0) {
                pr.hasAfRegion = true;
                pr.afRegion[0] = e.data.i32[0];
                pr.afRegion[1] = e.data.i32[1];
                pr.afRegion[2] = e.data.i32[2];
                pr.afRegion[3] = e.data.i32[3];
            }
            if (find_camera_metadata_ro_entry(meta, ANDROID_CONTROL_AF_TRIGGER, &e) == 0 &&
                e.count > 0) {
                if (e.data.u8[0] == ANDROID_CONTROL_AF_TRIGGER_START) {
                    pr.triggerAf = true;
                } else if (e.data.u8[0] == ANDROID_CONTROL_AF_TRIGGER_CANCEL) {
                    pr.cancelAf = true;
                }
            }
            if (find_camera_metadata_ro_entry(meta, ANDROID_CONTROL_AF_MODE, &e) == 0 &&
                e.count > 0 && e.data.u8[0] == ANDROID_CONTROL_AF_MODE_OFF) {
                camera_metadata_ro_entry_t fd{};
                if (find_camera_metadata_ro_entry(meta, ANDROID_LENS_FOCUS_DISTANCE, &fd) == 0 &&
                    fd.count > 0) {
                    pr.hasFocusDist = true;
                    pr.focusDist = fd.data.f[0];
                }
            }
        }

        for (const auto& ob : r.outputBuffers) {
            auto sit = streams_.find(ob.streamId);
            if (sit == streams_.end()) return statusErr(Status::ILLEGAL_ARGUMENT);

            buffer_handle_t imported = nullptr;
            auto key = std::make_pair(ob.streamId, ob.bufferId);
            auto cit = bufferCache_.find(key);
            if (cit != bufferCache_.end()) {
                imported = cit->second;
            } else {
                native_handle_t* rawHandle = ::android::makeFromAidl(ob.buffer);
                if (!rawHandle) return statusErr(Status::ILLEGAL_ARGUMENT);
                auto err = mapper.importBufferNoValidate(rawHandle, &imported);
                // makeFromAidl() borrows FDs owned by ob.buffer; only delete the struct.
                native_handle_delete(rawHandle);
                if (err != ::android::OK || !imported) {
                    ALOGE("importBuffer failed: %d", err);
                    return statusErr(Status::INTERNAL_ERROR);
                }
                bufferCache_[key] = imported;
            }

            int fenceFd = -1;
            if (!ob.acquireFence.fds.empty() && ob.acquireFence.fds[0].get() >= 0) {
                fenceFd = dup(ob.acquireFence.fds[0].get());
            }
            pr.buffers.push_back({ob.streamId, ob.bufferId, imported, fenceFd});
        }
        if (!spec_.afSubdevName) pr.afMode = ANDROID_CONTROL_AF_MODE_OFF;
        lastAfMode_ = pr.afMode;
        lastLight_ = pr.light;
        queue_.push_back(std::move(pr));
        processed++;
    }
    cv_.notify_one();
    *_aidl_return = processed;
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::signalStreamFlush(const std::vector<int32_t>&, int32_t) {
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraSession::switchToOffline(const std::vector<int32_t>&,
                                                    CameraOfflineSessionInfo*,
                                                    std::shared_ptr<ICameraOfflineSession>*) {
    return statusErr(Status::OPERATION_NOT_SUPPORTED);
}

ScopedAStatus Tb371fcCameraSession::repeatingRequestEnd(int32_t, const std::vector<int32_t>&) {
    return ScopedAStatus::ok();
}

void Tb371fcCameraSession::workerLoop() {
    for (;;) {
        PendingRequest req;
        {
            std::unique_lock<std::mutex> lk(lock_);
            cv_.wait(lk, [&] { return closed_ || (!flushing_ && !queue_.empty()); });
            if (closed_) break;
            if (flushing_ || queue_.empty()) continue;
            req = std::move(queue_.front());
            queue_.pop_front();
            processing_ = true;
        }
        processOne(req);
        {
            std::lock_guard<std::mutex> g(lock_);
            processing_ = false;
        }
        idleCv_.notify_all();
    }
}

// Tenengrad (Sobel-like) sharpness metric over normalized ROI [x0,y0,x1,y1].
static double computeRoiSharpness(const RgbImage& img, const float roi[4]) {
    if (img.width < 16 || img.height < 16 || img.rgb.empty()) return 0.0;
    uint32_t x0 = static_cast<uint32_t>(std::clamp(roi[0], 0.05f, 0.90f) * img.width);
    uint32_t y0 = static_cast<uint32_t>(std::clamp(roi[1], 0.05f, 0.90f) * img.height);
    uint32_t x1 = static_cast<uint32_t>(std::clamp(roi[2], 0.10f, 0.95f) * img.width);
    uint32_t y1 = static_cast<uint32_t>(std::clamp(roi[3], 0.10f, 0.95f) * img.height);
    if (x1 <= x0 + 8) { x0 = img.width / 4; x1 = (img.width * 3) / 4; }
    if (y1 <= y0 + 8) { y0 = img.height / 4; y1 = (img.height * 3) / 4; }
    double acc = 0.0;
    uint64_t cnt = 0;
    for (uint32_t y = y0 + 1; y + 1 < y1; y += 2) {
        const uint8_t* rm = img.rgb.data() + static_cast<size_t>(y - 1) * img.width * 3;
        const uint8_t* r0 = img.rgb.data() + static_cast<size_t>(y) * img.width * 3;
        const uint8_t* rp = img.rgb.data() + static_cast<size_t>(y + 1) * img.width * 3;
        for (uint32_t x = x0 + 1; x + 1 < x1; x += 2) {
            int gx = (r0[(x + 1) * 3 + 1] - r0[(x - 1) * 3 + 1]) * 2 +
                     (rm[(x + 1) * 3 + 1] - rm[(x - 1) * 3 + 1]) +
                     (rp[(x + 1) * 3 + 1] - rp[(x - 1) * 3 + 1]);
            int gy = (rp[x * 3 + 1] - rm[x * 3 + 1]) * 2 +
                     (rp[(x - 1) * 3 + 1] - rm[(x - 1) * 3 + 1]) +
                     (rp[(x + 1) * 3 + 1] - rm[(x + 1) * 3 + 1]);
            acc += static_cast<double>(gx * gx + gy * gy);
            cnt++;
        }
    }
    return cnt > 0 ? acc / static_cast<double>(cnt) : 0.0;
}

void Tb371fcCameraSession::rejectFocus(int error) {
    afInitialCountdown_ = -1;
    afPhase_ = AfPhase::kIdle;
    afWaitSettle_ = false;
    afState_ = afState_ == ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN
                   ? ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED
                   : ANDROID_CONTROL_AF_STATE_PASSIVE_UNFOCUSED;
    ALOGE("rear focus: movement not confirmed rc=%d", error);
}

bool Tb371fcCameraSession::moveFocus(int target) {
    const int ret = sensor_.setFocusPosition(target);
    if (ret != 0) {
        rejectFocus(ret);
        return false;
    }
    afCurTargetPos_ = sensor_.getFocusPosition();
    afMoveNs_ = StillLight::now();
    if (!afMoveNs_) {
        rejectFocus(-EIO);
        return false;
    }
    afWaitSettle_ = true;
    return true;
}

void Tb371fcCameraSession::processOne(PendingRequest& req) {
    static constexpr int kCoarsePos[] = {180, 260, 340, 420, 500, 580, 660, 740};
    static constexpr int kCoarseCount =
        static_cast<int>(sizeof(kCoarsePos) / sizeof(kCoarsePos[0]));

    if (spec_.afSubdevName) {
        if (req.hasAfRegion && spec_.rawWidth > 0 && spec_.rawHeight > 0) {
            afRoiNorm_[0] = static_cast<float>(req.afRegion[0]) / static_cast<float>(spec_.rawWidth);
            afRoiNorm_[1] = static_cast<float>(req.afRegion[1]) / static_cast<float>(spec_.rawHeight);
            afRoiNorm_[2] = static_cast<float>(req.afRegion[2]) / static_cast<float>(spec_.rawWidth);
            afRoiNorm_[3] = static_cast<float>(req.afRegion[3]) / static_cast<float>(spec_.rawHeight);
        }
        const bool continuous = req.afMode == ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE ||
                                req.afMode == ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO;
        if (!sensor_.hasFocusMotor()) {
            afPhase_ = AfPhase::kIdle;
            afState_ = req.triggerAf ? ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED
                                     : ANDROID_CONTROL_AF_STATE_INACTIVE;
        } else if (req.cancelAf || req.afMode == ANDROID_CONTROL_AF_MODE_OFF) {
            afPhase_ = AfPhase::kIdle;
            afWaitSettle_ = false;
            afInitialCountdown_ = continuous ? 0 : -1;
            afState_ = ANDROID_CONTROL_AF_STATE_INACTIVE;
            if (req.hasFocusDist) {
                int target = 180 + static_cast<int>(std::clamp(req.focusDist, 0.0f, 10.0f) * 60.0f);
                if (moveFocus(target)) afBestPos_ = sensor_.getFocusPosition();
            }
        } else if (req.triggerAf ||
                   (continuous && afPhase_ == AfPhase::kIdle &&
                    (afInitialCountdown_ == 0 ||
                     (afInitialCountdown_ < 0 && afState_ == ANDROID_CONTROL_AF_STATE_INACTIVE)))) {
            afInitialCountdown_ = -1;
            afPhase_ = AfPhase::kCoarse;
            afStepIdx_ = 0;
            afBestScore_ = -1.0;
            afBestPos_ = sensor_.getFocusPosition();
            afState_ = req.triggerAf ? ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN
                                     : ANDROID_CONTROL_AF_STATE_PASSIVE_SCAN;
            moveFocus(kCoarsePos[0]);
        } else if (afInitialCountdown_ > 0 && continuous) {
            --afInitialCountdown_;
        }
    }

    // Use true full-resolution bilinear demosaic whenever a still JPEG or YUV_420_888
    // capture stream is requested (preview uses IMPLEMENTATION_DEFINED -> RGBA_8888).
    bool wantFullRes = false;
    bool jpeg = false;
    bool canceled = false;
    {
        std::lock_guard<std::mutex> g(lock_);
        canceled = closed_ || flushing_;
        for (const auto& b : req.buffers) {
            const auto it = streams_.find(b.streamId);
            if (it == streams_.end()) continue;
            jpeg |= it->second.format == HAL_PIXEL_FORMAT_BLOB;
            wantFullRes |= jpeg || it->second.format == HAL_PIXEL_FORMAT_YCbCr_420_888;
        }
    }
    const bool photo = jpeg || (wantFullRes &&
            (req.light.intent == ANDROID_CONTROL_CAPTURE_INTENT_STILL_CAPTURE ||
             req.light.intent == ANDROID_CONTROL_CAPTURE_INTENT_VIDEO_SNAPSHOT));
    const bool cancelAE = req.aeTrigger == ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_CANCEL;
    const bool precapture = req.aeTrigger == ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_START;
    const bool forced = req.light.aeMode == ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH;
    const bool automatic = req.light.aeMode == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH;
    const bool need = sensor_.needsLight();
    const bool fire = StillLight::requested(torch_ != nullptr && spec_.facingBack, photo,
                                         canceled || cancelAE, forced, automatic, need,
                                         req.light.flashMode == ANDROID_FLASH_MODE_SINGLE);
    RgbImage img;
    int rc = canceled ? -ECANCELED : 0;
    {
        StillLight light(torch_.get());
        if (fire) {
            // Serialize the start against flush/close. Once running, capture
            // polls the session interrupt fd and every exit releases the lamp.
            std::lock_guard<std::mutex> g(lock_);
            rc = (closed_ || flushing_) ? -ECANCELED : light.start();
        }
        if (!rc) rc = sensor_.captureFrame(img, interruptFd_, wantFullRes,
                                           fire ? &light : nullptr);
        const int stop = light.finish();
        if (!rc) rc = stop;
        if (fire) {
            std::lock_guard<std::mutex> g(lock_);
            if (flushing_ || closed_) rc = -ECANCELED;
        }
        if (photo && torch_) {
            ALOGI("rear still: AE=%u flash=%u intent=%u lit=%d boundaries=%u rc=%d off=%d",
                  req.light.aeMode, req.light.flashMode, req.light.intent,
                  int(fire && !rc), light.boundaries(), rc, stop);
        }
    }
    if (rc < 0) {
        std::lock_guard<std::mutex> cg(cbLock_);
        NotifyMsg em{};
        em.set<NotifyMsg::Tag::error>(ErrorMsg{req.frameNumber, -1, ErrorCode::ERROR_REQUEST});
        callback_->notify({em});
        CaptureResult res{};
        res.frameNumber = req.frameNumber;
        res.partialResult = 0;
        res.inputBuffer.streamId = -1;
        for (auto& b : req.buffers) {
            if (b.acquireFenceFd >= 0) ::close(b.acquireFenceFd);
            StreamBuffer sb{};
            sb.streamId = b.streamId;
            sb.bufferId = b.bufferId;
            sb.status = BufferStatus::ERROR;
            res.outputBuffers.push_back(std::move(sb));
        }
        std::vector<CaptureResult> results;
        results.push_back(std::move(res));
        callback_->processCaptureResult(results);
        return;
    }

    if (spec_.afSubdevName && afPhase_ != AfPhase::kIdle) {
        // A queued old frame is not the motor's settling frame. Reject
        // frames that ended before the move, then wait one fresh boundary.
        if (img.timestampNs <= afMoveNs_ || fire) {
            // Do not compare a flash-lit still to ambient-light preview frames.
        } else if (afWaitSettle_) {
            afWaitSettle_ = false;
        } else {
            double score = computeRoiSharpness(img, afRoiNorm_);
            if (score > afBestScore_) {
                afBestScore_ = score;
                afBestPos_ = afCurTargetPos_;
            }
            afStepIdx_++;
            if (afPhase_ == AfPhase::kCoarse) {
                if (afStepIdx_ < kCoarseCount) {
                    moveFocus(kCoarsePos[afStepIdx_]);
                } else {
                    // Transition to fine hill-climb around coarse peak (+/-45, step 15).
                    int center = afBestPos_;
                    for (int i = 0; i < 7; ++i) {
                        afFinePositions_[i] = std::clamp(center + (i - 3) * 15, 140, 820);
                    }
                    afPhase_ = AfPhase::kFine;
                    afStepIdx_ = 0;
                    afBestScore_ = -1.0;
                    moveFocus(afFinePositions_[0]);
                }
            } else if (afPhase_ == AfPhase::kFine) {
                if (afStepIdx_ < 7) {
                    moveFocus(afFinePositions_[afStepIdx_]);
                } else {
                    const bool active = afState_ == ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN;
                    if (afBestScore_ <= 0.0) {
                        rejectFocus(-ENODATA);
                    } else if (moveFocus(afBestPos_)) {
                        afPhase_ = AfPhase::kIdle;
                        afState_ = active ? ANDROID_CONTROL_AF_STATE_FOCUSED_LOCKED
                                          : ANDROID_CONTROL_AF_STATE_PASSIVE_FOCUSED;
                        ALOGI("rear focus: scan complete, trigger=%d", int(active));
                    }
                }
            }
        }
    }

    {
        std::lock_guard<std::mutex> cg(cbLock_);
        NotifyMsg shutter{};
        shutter.set<NotifyMsg::Tag::shutter>(
            ShutterMsg{req.frameNumber, img.timestampNs, img.timestampNs});
        callback_->notify({shutter});
    }

    CaptureResult res{};
    res.frameNumber = req.frameNumber;
    res.partialResult = 1;
    res.inputBuffer.streamId = -1;

    auto& mapper = GraphicBufferMapper::get();
    for (auto& b : req.buffers) {
        if (b.acquireFenceFd >= 0) {
            sync_wait(b.acquireFenceFd, 1000);
            ::close(b.acquireFenceFd);
            b.acquireFenceFd = -1;
        }

        StreamInfo sinfo{};
        {
            std::lock_guard<std::mutex> g(lock_);
            auto it = streams_.find(b.streamId);
            if (it != streams_.end()) sinfo = it->second;
        }

        StreamBuffer sb{};
        sb.streamId = b.streamId;
        sb.bufferId = b.bufferId;
        sb.status = BufferStatus::ERROR;

        if (sinfo.format == HAL_PIXEL_FORMAT_BLOB) {
            std::vector<uint8_t> jpeg;
            if (encodeRgbToJpeg(img, sinfo.width, sinfo.height, req.jpegQuality, jpeg) == 0) {
                uint64_t bufW = 0;
                size_t bufBytes = static_cast<size_t>(kMaxJpegSize);
                if (mapper.getWidth(b.importedHandle, &bufW) == ::android::OK && bufW > 0) {
                    bufBytes = static_cast<size_t>(bufW);
                }
                void* dst = nullptr;
                Rect rect(static_cast<int32_t>(bufBytes), 1);
                if (mapper.lock(b.importedHandle, GRALLOC_USAGE_SW_WRITE_OFTEN, rect, &dst) ==
                        ::android::OK &&
                    dst) {
                    if (jpeg.size() + sizeof(Camera3JpegBlob) <= bufBytes) {
                        memcpy(dst, jpeg.data(), jpeg.size());
                        Camera3JpegBlob blob{kCamera3JpegBlobId,
                                             static_cast<uint32_t>(jpeg.size())};
                        memcpy(static_cast<uint8_t*>(dst) + bufBytes - sizeof(blob), &blob,
                               sizeof(blob));
                        sb.status = BufferStatus::OK;
                    }
                    ::android::base::unique_fd relFence;
                    mapper.unlock(b.importedHandle, &relFence);
                }
            }
        } else if (sinfo.format == HAL_PIXEL_FORMAT_RGBA_8888) {
            void* dst = nullptr;
            Rect rect(sinfo.width, sinfo.height);
            if (mapper.lock(b.importedHandle, GRALLOC_USAGE_SW_WRITE_OFTEN, rect, &dst) ==
                    ::android::OK &&
                dst) {
                uint32_t strideBytes = sinfo.width * 4;
                std::vector<::android::ui::PlaneLayout> layouts;
                if (mapper.getPlaneLayouts(b.importedHandle, &layouts) == ::android::OK &&
                    !layouts.empty() && layouts[0].strideInBytes > 0) {
                    strideBytes = static_cast<uint32_t>(layouts[0].strideInBytes);
                }
                scaleRgbToRgba8888(img, static_cast<uint8_t*>(dst), strideBytes, sinfo.width,
                                   sinfo.height);
                ::android::base::unique_fd relFence;
                mapper.unlock(b.importedHandle, &relFence);
                sb.status = BufferStatus::OK;
            }
        } else {
            android_ycbcr ycbcr{};
            Rect rect(sinfo.width, sinfo.height);
            if (mapper.lockYCbCr(b.importedHandle, GRALLOC_USAGE_SW_WRITE_OFTEN, rect, &ycbcr) ==
                    ::android::OK &&
                ycbcr.y && ycbcr.cb && ycbcr.cr) {
                scaleRgbToYuv420(img, static_cast<uint8_t*>(ycbcr.y),
                                 static_cast<uint32_t>(ycbcr.ystride),
                                 static_cast<uint8_t*>(ycbcr.cb),
                                 static_cast<uint32_t>(ycbcr.cstride),
                                 static_cast<uint32_t>(ycbcr.chroma_step),
                                 static_cast<uint8_t*>(ycbcr.cr),
                                 static_cast<uint32_t>(ycbcr.cstride),
                                 static_cast<uint32_t>(ycbcr.chroma_step), sinfo.width,
                                 sinfo.height);
                ::android::base::unique_fd relFence;
                mapper.unlock(b.importedHandle, &relFence);
                sb.status = BufferStatus::OK;
            }
        }
        res.outputBuffers.push_back(std::move(sb));
    }

    camera_metadata_t* rm = allocate_camera_metadata(32, 1024);
    addEntry(&rm, ANDROID_SENSOR_TIMESTAMP, &img.timestampNs, 1);
    const int64_t expNs = sensor_.lastExposureNs();
    addEntry(&rm, ANDROID_SENSOR_EXPOSURE_TIME, &expNs, 1);
    const int32_t iso = sensor_.lastIso();
    addEntry(&rm, ANDROID_SENSOR_SENSITIVITY, &iso, 1);
    const uint8_t ctrlMode = ANDROID_CONTROL_MODE_AUTO;
    addEntry(&rm, ANDROID_CONTROL_MODE, &ctrlMode, 1);
    const uint8_t aeMode = (torch_ && (forced || automatic)) ? req.light.aeMode
                              : static_cast<uint8_t>(ANDROID_CONTROL_AE_MODE_ON);
    addEntry(&rm, ANDROID_CONTROL_AE_MODE, &aeMode, 1);
    addEntry(&rm, ANDROID_CONTROL_CAPTURE_INTENT, &req.light.intent, 1);
    addEntry(&rm, ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER, &req.aeTrigger, 1);
    const uint8_t aeState = precapture && !photo ? ANDROID_CONTROL_AE_STATE_PRECAPTURE :
            (torch_ && automatic && sensor_.needsLight() && !photo ?
             ANDROID_CONTROL_AE_STATE_FLASH_REQUIRED : ANDROID_CONTROL_AE_STATE_CONVERGED);
    addEntry(&rm, ANDROID_CONTROL_AE_STATE, &aeState, 1);
    const uint8_t afMode = req.afMode;
    addEntry(&rm, ANDROID_CONTROL_AF_MODE, &afMode, 1);
    const uint8_t afState = afState_;
    addEntry(&rm, ANDROID_CONTROL_AF_STATE, &afState, 1);
    const float focusDist =
        sensor_.hasFocusMotor() ? std::max(0.0f, static_cast<float>(sensor_.getFocusPosition() - 180) / 60.0f)
                           : 0.0f;
    addEntry(&rm, ANDROID_LENS_FOCUS_DISTANCE, &focusDist, 1);
    const float focal = spec_.focalLengthMm;
    addEntry(&rm, ANDROID_LENS_FOCAL_LENGTH, &focal, 1);
    const float aperture = 2.0f;
    addEntry(&rm, ANDROID_LENS_APERTURE, &aperture, 1);
    const uint8_t awbMode = ANDROID_CONTROL_AWB_MODE_AUTO;
    addEntry(&rm, ANDROID_CONTROL_AWB_MODE, &awbMode, 1);
    const uint8_t awbState = ANDROID_CONTROL_AWB_STATE_CONVERGED;
    addEntry(&rm, ANDROID_CONTROL_AWB_STATE, &awbState, 1);
    const uint8_t flashMode = fire ? ANDROID_FLASH_MODE_SINGLE : ANDROID_FLASH_MODE_OFF;
    addEntry(&rm, ANDROID_FLASH_MODE, &flashMode, 1);
    const uint8_t flashState = !torch_ ? ANDROID_FLASH_STATE_UNAVAILABLE :
            (fire ? ANDROID_FLASH_STATE_FIRED : ANDROID_FLASH_STATE_READY);
    addEntry(&rm, ANDROID_FLASH_STATE, &flashState, 1);
    const int32_t crop[4] = {0, 0, int32_t(spec_.rawWidth), int32_t(spec_.rawHeight)};
    addEntry(&rm, ANDROID_SCALER_CROP_REGION, crop, 4);
    const uint8_t jpegQ = static_cast<uint8_t>(std::clamp(req.jpegQuality, 50, 100));
    addEntry(&rm, ANDROID_JPEG_QUALITY, &jpegQ, 1);
    const int32_t jpegOrient = 0;
    addEntry(&rm, ANDROID_JPEG_ORIENTATION, &jpegOrient, 1);
    CameraMetadata packed = packMetadata(rm);

    if (resQueue_->write(reinterpret_cast<const int8_t*>(packed.metadata.data()),
                         packed.metadata.size())) {
        res.fmqResultSize = static_cast<int64_t>(packed.metadata.size());
    } else {
        res.result = std::move(packed);
    }

    std::vector<CaptureResult> results;
    results.push_back(std::move(res));
    {
        std::lock_guard<std::mutex> cg(cbLock_);
        callback_->processCaptureResult(results);
    }
}

// ======================== Tb371fcCameraDevice ========================

Tb371fcCameraDevice::Tb371fcCameraDevice(int camId) : spec_(getSensorSpec(camId)) {
    if (const char* path = spec_.torchSysfsPath) {
        torch_ = std::make_shared<TorchController>(
            [path](int* value) { return getTorchBrightness(path, value); },
            [path](int value) { return setTorchBrightness(path, value); });
    }
}

void Tb371fcCameraDevice::setTorchCallback(
        const std::shared_ptr<ICameraProviderCallback>& callback) {
    if (!torch_) return;
    if (!callback) {
        torch_->subscribe({});
        return;
    }
    const auto name = "device@1.1/internal/" + std::to_string(spec_.id);
    torch_->subscribe([callback, name](TorchController::Mode state) {
        using ::aidl::android::hardware::camera::common::TorchModeStatus;
        auto value = TorchModeStatus::NOT_AVAILABLE;
        if (state == TorchController::Mode::On) value = TorchModeStatus::AVAILABLE_ON;
        if (state == TorchController::Mode::Off) value = TorchModeStatus::AVAILABLE_OFF;
        const auto status = callback->torchModeStatusChange(name, value);
        if (!status.isOk()) ALOGE("Torch state callback failed for %s: %d",
                                  name.c_str(), status.getStatus());
        return status.isOk();
    });
}

static ScopedAStatus torchResult(int rc) {
    if (!rc) return ScopedAStatus::ok();
    if (rc == -EBUSY) return statusErr(Status::CAMERA_IN_USE);
    ALOGE("Torch control I/O failed: %d", rc);
    return statusErr(Status::INTERNAL_ERROR);
}

ScopedAStatus Tb371fcCameraDevice::getCameraCharacteristics(CameraMetadata* _aidl_return) {
    *_aidl_return = buildStaticCharacteristics(spec_);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraDevice::getPhysicalCameraCharacteristics(const std::string&,
                                                                    CameraMetadata*) {
    return statusErr(Status::ILLEGAL_ARGUMENT);
}

ScopedAStatus Tb371fcCameraDevice::getResourceCost(CameraResourceCost* _aidl_return) {
    _aidl_return->resourceCost = 100;
    _aidl_return->conflictingDevices.clear();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraDevice::isStreamCombinationSupported(const StreamConfiguration& streams,
                                                                bool* _aidl_return) {
    *_aidl_return = !streams.streams.empty() && streams.streams.size() <= 3;
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraDevice::open(const std::shared_ptr<ICameraDeviceCallback>& callback,
                                        std::shared_ptr<ICameraDeviceSession>* _aidl_return) {
    if (!callback) return statusErr(Status::ILLEGAL_ARGUMENT);
    std::lock_guard<std::mutex> g(openLock_);
    if (auto prev = activeSession_.lock()) {
        prev->close();
    }
    if (torch_) {
        const auto rc = torch_->beginCamera();
        if (rc) return torchResult(rc);
    }
    auto session = ndk::SharedRefBase::make<Tb371fcCameraSession>(spec_.id, callback, torch_);
    activeSession_ = session;
    *_aidl_return = session;
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraDevice::openInjectionSession(
    const std::shared_ptr<ICameraDeviceCallback>&, std::shared_ptr<ICameraInjectionSession>*) {
    return statusErr(Status::OPERATION_NOT_SUPPORTED);
}

ScopedAStatus Tb371fcCameraDevice::setTorchMode(bool on) {
    if (!torch_) return statusErr(Status::OPERATION_NOT_SUPPORTED);
    return torchResult(torch_->setMode(on));
}

ScopedAStatus Tb371fcCameraDevice::turnOnTorchWithStrengthLevel(int32_t torchStrength) {
    if (!torch_) return statusErr(Status::OPERATION_NOT_SUPPORTED);
    if (torchStrength < 1 || torchStrength > TorchController::kMaximum)
        return statusErr(Status::ILLEGAL_ARGUMENT);
    return torchResult(torch_->setStrength(torchStrength));
}

ScopedAStatus Tb371fcCameraDevice::getTorchStrengthLevel(int32_t* _aidl_return) {
    if (!torch_) return statusErr(Status::OPERATION_NOT_SUPPORTED);
    return torchResult(torch_->strength(_aidl_return));
}

ScopedAStatus Tb371fcCameraDevice::constructDefaultRequestSettings(RequestTemplate type,
                                                                   CameraMetadata* _aidl_return) {
    *_aidl_return = buildDefaultRequest(spec_, type);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraDevice::isStreamCombinationWithSettingsSupported(
    const StreamConfiguration& streams, bool* _aidl_return) {
    return isStreamCombinationSupported(streams, _aidl_return);
}

ScopedAStatus Tb371fcCameraDevice::getSessionCharacteristics(const StreamConfiguration&,
                                                             CameraMetadata* _aidl_return) {
    *_aidl_return = buildStaticCharacteristics(spec_);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraDevice::warmUp() { return ScopedAStatus::ok(); }

// ======================== Tb371fcCameraProvider ========================

Tb371fcCameraProvider::Tb371fcCameraProvider() {
    for (int id : {0, 1}) {
        const auto& spec = getSensorSpec(id);
        if (probeSensorPresent(spec)) {
            presentIds_.push_back(id);
            devices_[id] = ndk::SharedRefBase::make<Tb371fcCameraDevice>(id);
            ALOGI("Enumerated real CAMSS camera %d (%s)", id, spec.name);
        } else {
            ALOGW("Camera %d (%s) not present on /dev/media0; not advertising", id, spec.name);
        }
    }
}

ScopedAStatus Tb371fcCameraProvider::setCallback(
    const std::shared_ptr<ICameraProviderCallback>& callback) {
    std::lock_guard<std::mutex> g(lock_);
    for (const auto& entry : devices_) entry.second->setTorchCallback(callback);
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraProvider::getVendorTags(std::vector<VendorTagSection>* _aidl_return) {
    _aidl_return->clear();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraProvider::getCameraIdList(std::vector<std::string>* _aidl_return) {
    _aidl_return->clear();
    for (int id : presentIds_) {
        _aidl_return->push_back("device@1.1/internal/" + std::to_string(id));
    }
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraProvider::getCameraDeviceInterface(
    const std::string& cameraDeviceName, std::shared_ptr<ICameraDevice>* _aidl_return) {
    constexpr const char* kPrefix = "device@1.1/internal/";
    if (cameraDeviceName.rfind(kPrefix, 0) != 0) return statusErr(Status::ILLEGAL_ARGUMENT);
    int id = atoi(cameraDeviceName.c_str() + strlen(kPrefix));
    auto it = devices_.find(id);
    if (it == devices_.end()) return statusErr(Status::ILLEGAL_ARGUMENT);
    *_aidl_return = it->second;
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraProvider::notifyDeviceStateChange(int64_t) {
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraProvider::getConcurrentCameraIds(
    std::vector<ConcurrentCameraIdCombination>* _aidl_return) {
    _aidl_return->clear();
    return ScopedAStatus::ok();
}

ScopedAStatus Tb371fcCameraProvider::isConcurrentStreamCombinationSupported(
    const std::vector<CameraIdAndStreamCombination>&, bool* _aidl_return) {
    *_aidl_return = false;
    return ScopedAStatus::ok();
}

}  // namespace tb371fc::camera
