// SPDX-License-Identifier: Apache-2.0
#pragma once

#include <aidl/android/hardware/camera/device/BnCameraDevice.h>
#include <aidl/android/hardware/camera/device/BnCameraDeviceSession.h>
#include <aidl/android/hardware/camera/provider/BnCameraProvider.h>
#include <fmq/AidlMessageQueue.h>
#include <system/camera_metadata.h>
#include <ui/GraphicBufferMapper.h>

#include <atomic>
#include <condition_variable>
#include <deque>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

#include "CamssSensor.h"
#include "TorchController.h"

namespace tb371fc::camera {

using ::aidl::android::hardware::camera::common::CameraResourceCost;
using ::aidl::android::hardware::camera::common::VendorTagSection;
using ::aidl::android::hardware::camera::device::BufferCache;
using ::aidl::android::hardware::camera::device::CameraMetadata;
using ::aidl::android::hardware::camera::device::CameraOfflineSessionInfo;
using ::aidl::android::hardware::camera::device::CaptureRequest;
using ::aidl::android::hardware::camera::device::ConfigureStreamsRet;
using ::aidl::android::hardware::camera::device::HalStream;
using ::aidl::android::hardware::camera::device::ICameraDevice;
using ::aidl::android::hardware::camera::device::ICameraDeviceCallback;
using ::aidl::android::hardware::camera::device::ICameraDeviceSession;
using ::aidl::android::hardware::camera::device::ICameraInjectionSession;
using ::aidl::android::hardware::camera::device::ICameraOfflineSession;
using ::aidl::android::hardware::camera::device::RequestTemplate;
using ::aidl::android::hardware::camera::device::Stream;
using ::aidl::android::hardware::camera::device::StreamConfiguration;
using ::aidl::android::hardware::camera::provider::CameraIdAndStreamCombination;
using ::aidl::android::hardware::camera::provider::ConcurrentCameraIdCombination;
using ::aidl::android::hardware::camera::provider::ICameraProviderCallback;
using ::aidl::android::hardware::common::fmq::MQDescriptor;
using ::aidl::android::hardware::common::fmq::SynchronizedReadWrite;
using ::android::AidlMessageQueue;
using ::ndk::ScopedAStatus;

class Tb371fcCameraSession : public ::aidl::android::hardware::camera::device::BnCameraDeviceSession {
  public:
    Tb371fcCameraSession(int camId, std::shared_ptr<ICameraDeviceCallback> callback,
                          std::shared_ptr<TorchController> torch);
    ~Tb371fcCameraSession() override;

    ScopedAStatus close() override;
    ScopedAStatus configureStreams(const StreamConfiguration& requestedConfiguration,
                                   std::vector<HalStream>* _aidl_return) override;
    ScopedAStatus configureStreamsV2(const StreamConfiguration& requestedConfiguration,
                                     ConfigureStreamsRet* _aidl_return) override;
    ScopedAStatus constructDefaultRequestSettings(RequestTemplate type,
                                                  CameraMetadata* _aidl_return) override;
    ScopedAStatus flush() override;
    ScopedAStatus getCaptureRequestMetadataQueue(
        MQDescriptor<int8_t, SynchronizedReadWrite>* _aidl_return) override;
    ScopedAStatus getCaptureResultMetadataQueue(
        MQDescriptor<int8_t, SynchronizedReadWrite>* _aidl_return) override;
    ScopedAStatus isReconfigurationRequired(const CameraMetadata& oldSessionParams,
                                            const CameraMetadata& newSessionParams,
                                            bool* _aidl_return) override;
    ScopedAStatus processCaptureRequest(const std::vector<CaptureRequest>& requests,
                                        const std::vector<BufferCache>& cachesToRemove,
                                        int32_t* _aidl_return) override;
    ScopedAStatus signalStreamFlush(const std::vector<int32_t>& streamIds,
                                    int32_t streamConfigCounter) override;
    ScopedAStatus switchToOffline(const std::vector<int32_t>& streamsToKeep,
                                  CameraOfflineSessionInfo* out_offlineSessionInfo,
                                  std::shared_ptr<ICameraOfflineSession>* _aidl_return) override;
    ScopedAStatus repeatingRequestEnd(int32_t frameNumber,
                                      const std::vector<int32_t>& streamIds) override;

  private:
    struct StreamInfo {
        int32_t id = -1;
        uint32_t width = 0;
        uint32_t height = 0;
        int32_t format = 0;
        uint64_t usage = 0;
    };

    struct PendingBuffer {
        int32_t streamId = -1;
        int64_t bufferId = 0;
        buffer_handle_t importedHandle = nullptr;
        int acquireFenceFd = -1;
    };

    struct LightRequest {
        uint8_t aeMode = ANDROID_CONTROL_AE_MODE_ON;
        uint8_t flashMode = ANDROID_FLASH_MODE_OFF;
        uint8_t intent = ANDROID_CONTROL_CAPTURE_INTENT_PREVIEW;
    };
    LightRequest lastLight_{};
    uint8_t lastAfMode_ = ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
    struct PendingRequest {
        LightRequest light{};
        uint8_t aeTrigger = ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_IDLE;
        int32_t frameNumber = 0;
        int jpegQuality = 90;
        uint8_t afMode = ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
        bool triggerAf = false;
        bool cancelAf = false;
        bool hasFocusDist = false;
        float focusDist = 0.0f;
        bool hasAfRegion = false;
        int32_t afRegion[4] = {0, 0, 0, 0};  // x0, y0, x1, y1 in active array coords
        std::vector<PendingBuffer> buffers;
    };

    void workerLoop();
    void processOne(PendingRequest& req);
    void freeBufferCacheLocked();
    void stopWorkerLocked();

    const SensorSpec& spec_;
    std::shared_ptr<ICameraDeviceCallback> callback_;
    std::shared_ptr<TorchController> torch_;
    std::unique_ptr<AidlMessageQueue<int8_t, SynchronizedReadWrite>> reqQueue_;
    std::unique_ptr<AidlMessageQueue<int8_t, SynchronizedReadWrite>> resQueue_;

    std::mutex lock_;
    std::mutex cbLock_;
    std::condition_variable cv_;
    std::condition_variable idleCv_;
    std::map<int32_t, StreamInfo> streams_;
    std::map<std::pair<int32_t, int64_t>, buffer_handle_t> bufferCache_;
    std::deque<PendingRequest> queue_;
    bool closed_ = false;
    bool flushing_ = false;
    bool processing_ = false;
    int interruptFd_ = -1;
    // Non-blocking 2-phase (coarse -> fine) hill-climbing CDAF state (rear GT9772 VCM).
    // Follows libcamera AfHillClimbing with 1-frame VCM settle per step and tap-ROI support.
    enum class AfPhase { kIdle, kCoarse, kFine };
    AfPhase afPhase_ = AfPhase::kIdle;
    int afStepIdx_ = 0;
    bool afWaitSettle_ = false;
    int64_t afMoveNs_ = 0;
    bool moveFocus(int target);
    void rejectFocus(int error);
    int afCurTargetPos_ = 350;
    int afBestPos_ = 350;
    double afBestScore_ = -1.0;
    int afFinePositions_[7] = {0};
    float afRoiNorm_[4] = {0.25f, 0.25f, 0.75f, 0.75f};  // normalized [x0,y0,x1,y1]
    uint8_t afState_ = 0;
    int afInitialCountdown_ = -1;
    std::thread worker_;
    CamssSensor sensor_;
};

class Tb371fcCameraDevice : public ::aidl::android::hardware::camera::device::BnCameraDevice {
  public:
    explicit Tb371fcCameraDevice(int camId);
    void setTorchCallback(const std::shared_ptr<ICameraProviderCallback>& callback);

    ScopedAStatus getCameraCharacteristics(CameraMetadata* _aidl_return) override;
    ScopedAStatus getPhysicalCameraCharacteristics(const std::string& physicalCameraId,
                                                   CameraMetadata* _aidl_return) override;
    ScopedAStatus getResourceCost(CameraResourceCost* _aidl_return) override;
    ScopedAStatus isStreamCombinationSupported(const StreamConfiguration& streams,
                                               bool* _aidl_return) override;
    ScopedAStatus open(const std::shared_ptr<ICameraDeviceCallback>& callback,
                       std::shared_ptr<ICameraDeviceSession>* _aidl_return) override;
    ScopedAStatus openInjectionSession(
        const std::shared_ptr<ICameraDeviceCallback>& callback,
        std::shared_ptr<ICameraInjectionSession>* _aidl_return) override;
    ScopedAStatus setTorchMode(bool on) override;
    ScopedAStatus turnOnTorchWithStrengthLevel(int32_t torchStrength) override;
    ScopedAStatus getTorchStrengthLevel(int32_t* _aidl_return) override;
    ScopedAStatus constructDefaultRequestSettings(RequestTemplate type,
                                                  CameraMetadata* _aidl_return) override;
    ScopedAStatus isStreamCombinationWithSettingsSupported(const StreamConfiguration& streams,
                                                           bool* _aidl_return) override;
    ScopedAStatus getSessionCharacteristics(const StreamConfiguration& sessionConfig,
                                            CameraMetadata* _aidl_return) override;
    ScopedAStatus warmUp() override;

  private:
    const SensorSpec& spec_;
    std::shared_ptr<TorchController> torch_;
    std::mutex openLock_;
    std::weak_ptr<Tb371fcCameraSession> activeSession_;
};

class Tb371fcCameraProvider : public ::aidl::android::hardware::camera::provider::BnCameraProvider {
  public:
    Tb371fcCameraProvider();

    ScopedAStatus setCallback(const std::shared_ptr<ICameraProviderCallback>& callback) override;
    ScopedAStatus getVendorTags(std::vector<VendorTagSection>* _aidl_return) override;
    ScopedAStatus getCameraIdList(std::vector<std::string>* _aidl_return) override;
    ScopedAStatus getCameraDeviceInterface(const std::string& cameraDeviceName,
                                           std::shared_ptr<ICameraDevice>* _aidl_return) override;
    ScopedAStatus notifyDeviceStateChange(int64_t deviceState) override;
    ScopedAStatus getConcurrentCameraIds(
        std::vector<ConcurrentCameraIdCombination>* _aidl_return) override;
    ScopedAStatus isConcurrentStreamCombinationSupported(
        const std::vector<CameraIdAndStreamCombination>& configs, bool* _aidl_return) override;

  private:
    std::mutex lock_;
    std::vector<int> presentIds_;
    std::map<int, std::shared_ptr<Tb371fcCameraDevice>> devices_;
};

}  // namespace tb371fc::camera
