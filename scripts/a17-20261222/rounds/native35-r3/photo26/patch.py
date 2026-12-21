"""Photo request handling layered only over the verified CAM26 sources."""
from pathlib import Path
import difflib,shutil,hashlib
D=Path(__file__).resolve().parent
p=D.parent/'cam26/patched';out=D/'source';out.mkdir(exist_ok=True)
patch=[]
def sub(s,a,b):
 assert s.count(a)==1,(a[:90],s.count(a))
 return s.replace(a,b)
def emit(name,content):
 src=p/name;old=src.read_text() if src.exists() else ''
 b=content.rstrip()+'\n'
 patch.extend(difflib.unified_diff(old.splitlines(True),b.splitlines(True),'a/'+name if src.exists() else '/dev/null','b/'+name))
 (out/name).write_bytes(b.encode())
emit('StillLight.h',(D/'StillLight.h').read_text())
s=(p/'TorchController.h').read_text()
s=sub(s,'    void endCamera() {',r'''    // The camera session exclusively owns the LED until endCamera().
    // Do not publish AVAILABLE_ON to the independent quick-settings tile.
    int stillLight(bool enabled) {
        std::lock_guard<std::mutex> g(lock_);
        if (!inUse_) return -EBUSY;
        if (enabled) stillPending_ = true;
        const int rc = write_(enabled ? kMaximum : 0);
        if (rc) return rc;
        int value = 0;
        if (const int result = readLevel(&value)) return result;
        if (enabled != (value > 0)) return -EIO;
        stillPending_ = enabled;
        return 0;
    }
    void endCamera() {''')
s=sub(s,'        inUse_ = false;\n        int current = 0;', '''        if (stillPending_) {
            if (write_(0) == 0) stillPending_ = false;
        }
        inUse_ = false;
        int current = 0;''')
s=sub(s,'    bool inUse_ = false;','    bool stillPending_ = false;\n    bool inUse_ = false;')
emit('TorchController.h',s)
s=(p/'CamssSensor.h').read_text()
s=sub(s,'class CamssSensor {','class StillLight;\nclass CamssSensor {')
s=sub(s,'int captureFrame(RgbImage& out, int interruptFd = -1, bool fullRes = false);','''int captureFrame(RgbImage& out, int interruptFd = -1, bool fullRes = false,
                     StillLight* light = nullptr);
    bool needsLight() const { return needsLight_; }''')
s=sub(s,'    bool hasExpCtrl_ = false;', '    bool needsLight_ = false;\n    bool hasExpCtrl_ = false;')
emit('CamssSensor.h',s)
s=(p/'CamssSensor.cpp').read_text()
s=sub(s,'#include "CamssSensor.h"','#include "CamssSensor.h"\n#include "StillLight.h"')
s=sub(s,'    bufCount_ = 0;', '    bufCount_ = 0;\n    needsLight_ = false;')
s=sub(s,'int CamssSensor::captureFrame(RgbImage& out, int interruptFd, bool fullRes) {','''int CamssSensor::captureFrame(RgbImage& out, int interruptFd, bool fullRes, StillLight* light) {''')
i=s.index('    int pr = poll(fds, nfds, 3000);');j=s.index('    const auto& lut = gammaLut();',i)
s=s[:i]+r'''    v4l2_plane plane{};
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

'''+s[j:]
s=sub(s,'    updateAutoExposure(out.meanLuma);','''    // Use the existing metering target and exposure ceiling. No image data
    // leaves this worker. Ignore flash-lit frames when metering AUTO.
    if (!light && spec_.torchSysfsPath) {
        const bool atLimit = hasExpCtrl_ && expMax_ > 0 && expCur_ >= expMax_ - expMax_ / 20;
        needsLight_ = out.meanLuma < 110.0 * 0.88 ||
                      (atLimit && (digitalGain_ > 1.0 || gainCur_ > gainMin_));
    }
    updateAutoExposure(out.meanLuma);''')
emit('CamssSensor.cpp',s)
s=(p/'CameraProvider.h').read_text()
s=sub(s,'    struct PendingRequest {','''    struct LightRequest {
        uint8_t aeMode = ANDROID_CONTROL_AE_MODE_ON;
        uint8_t flashMode = ANDROID_FLASH_MODE_OFF;
        uint8_t intent = ANDROID_CONTROL_CAPTURE_INTENT_PREVIEW;
    };
    LightRequest lastLight_{};
    struct PendingRequest {
        LightRequest light{};
        uint8_t aeTrigger = ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_IDLE;''')
emit('CameraProvider.h',s)
s=(p/'CameraProvider.cpp').read_text()
s=sub(s,'#include "CameraProvider.h"','#include "CameraProvider.h"\n#include "StillLight.h"')
s=sub(s,'    const uint8_t aeModes[] = {ANDROID_CONTROL_AE_MODE_ON};\n    addEntry(&m, ANDROID_CONTROL_AE_AVAILABLE_MODES, aeModes, 1);','''    const uint8_t aeModes[] = {ANDROID_CONTROL_AE_MODE_ON,
                               ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH,
                               ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH};
    addEntry(&m, ANDROID_CONTROL_AE_AVAILABLE_MODES, aeModes,
             spec.torchSysfsPath ? std::size(aeModes) : 1);''')
s=sub(s,'        ANDROID_CONTROL_CAPTURE_INTENT, ANDROID_FLASH_MODE,','''        ANDROID_CONTROL_CAPTURE_INTENT, ANDROID_FLASH_MODE,
        ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER,''')
s=sub(s,'    addEntry(&m, ANDROID_REQUEST_AVAILABLE_RESULT_KEYS, reqKeys, std::size(reqKeys));','''    int32_t resultKeys[std::size(reqKeys) + 2]{};
    std::copy(std::begin(reqKeys), std::end(reqKeys), resultKeys);
    resultKeys[std::size(reqKeys)] = ANDROID_FLASH_STATE;
    resultKeys[std::size(reqKeys) + 1] = ANDROID_CONTROL_AE_STATE;
    addEntry(&m, ANDROID_REQUEST_AVAILABLE_RESULT_KEYS, resultKeys, std::size(resultKeys));''')
s=sub(s,'    addEntry(&m, ANDROID_FLASH_MODE, &flashMode, 1);','''    addEntry(&m, ANDROID_FLASH_MODE, &flashMode, 1);
    const uint8_t aeTrigger = ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER_IDLE;
    addEntry(&m, ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER, &aeTrigger, 1);''')
s=sub(s,'    worker_ = std::thread(&Tb371fcCameraSession::workerLoop, this);','''    lastLight_ = {};
    worker_ = std::thread(&Tb371fcCameraSession::workerLoop, this);''')
s=sub(s,'            reqQueue_->read(reinterpret_cast<int8_t*>(settingsBytes.data()), settingsBytes.size());','''            if (!reqQueue_->read(reinterpret_cast<int8_t*>(settingsBytes.data()), settingsBytes.size()))
                return statusErr(Status::ILLEGAL_ARGUMENT);''')
s=sub(s,'        if (!settingsBytes.empty()) {','''        if (settingsBytes.empty()) {
            pr.light = lastLight_;
        } else {''')
s=sub(s,'            camera_metadata_ro_entry_t e{};\n            if (find_camera_metadata_ro_entry(meta, ANDROID_JPEG_QUALITY, &e) == 0 &&','''            camera_metadata_ro_entry_t e{};
            auto getByte = [&](uint32_t key, uint8_t& value) {
                camera_metadata_ro_entry_t field{};
                if (find_camera_metadata_ro_entry(meta, key, &field) == 0 &&
                    field.type == TYPE_BYTE && field.count == 1)
                    value = field.data.u8[0];
            };
            getByte(ANDROID_CONTROL_CAPTURE_INTENT, pr.light.intent);
            getByte(ANDROID_CONTROL_AE_MODE, pr.light.aeMode);
            getByte(ANDROID_FLASH_MODE, pr.light.flashMode);
            getByte(ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER, pr.aeTrigger);
            if (find_camera_metadata_ro_entry(meta, ANDROID_JPEG_QUALITY, &e) == 0 &&''')
s=sub(s,'        queue_.push_back(std::move(pr));','''        lastLight_ = pr.light;
        queue_.push_back(std::move(pr));''')
i=s.index('    bool wantFullRes = false;');j=s.index('    if (rc < 0) {',i)
s=s[:i]+r'''    bool wantFullRes = false;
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
'''+s[j:]
s=sub(s,'''    const uint8_t aeMode = ANDROID_CONTROL_AE_MODE_ON;
    addEntry(&rm, ANDROID_CONTROL_AE_MODE, &aeMode, 1);
    const uint8_t aeState = ANDROID_CONTROL_AE_STATE_CONVERGED;''','''    const uint8_t aeMode = (torch_ && (forced || automatic)) ? req.light.aeMode
                              : static_cast<uint8_t>(ANDROID_CONTROL_AE_MODE_ON);
    addEntry(&rm, ANDROID_CONTROL_AE_MODE, &aeMode, 1);
    addEntry(&rm, ANDROID_CONTROL_CAPTURE_INTENT, &req.light.intent, 1);
    addEntry(&rm, ANDROID_CONTROL_AE_PRECAPTURE_TRIGGER, &req.aeTrigger, 1);
    const uint8_t aeState = precapture && !photo ? ANDROID_CONTROL_AE_STATE_PRECAPTURE :
            (torch_ && automatic && sensor_.needsLight() && !photo ?
             ANDROID_CONTROL_AE_STATE_FLASH_REQUIRED : ANDROID_CONTROL_AE_STATE_CONVERGED);''')
s=sub(s,'''    const uint8_t flashMode = ANDROID_FLASH_MODE_OFF;
    addEntry(&rm, ANDROID_FLASH_MODE, &flashMode, 1);
    const uint8_t flashState = spec_.torchSysfsPath ? ANDROID_FLASH_STATE_READY
                                                    : ANDROID_FLASH_STATE_UNAVAILABLE;''','''    const uint8_t flashMode = fire ? ANDROID_FLASH_MODE_SINGLE : ANDROID_FLASH_MODE_OFF;
    addEntry(&rm, ANDROID_FLASH_MODE, &flashMode, 1);
    const uint8_t flashState = !torch_ ? ANDROID_FLASH_STATE_UNAVAILABLE :
            (fire ? ANDROID_FLASH_STATE_FIRED : ANDROID_FLASH_STATE_READY);''')
emit('CameraProvider.cpp',s)
for n in ['main.cpp','Android.bp']:shutil.copyfile(p/n,out/n)
change=''.join(patch).encode();(D/'26-photo.patch').write_bytes(change)
print('photo patch',len(change),hashlib.sha256(change).hexdigest())
