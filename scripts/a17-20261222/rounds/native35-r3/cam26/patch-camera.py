from pathlib import Path
import hashlib,shutil,difflib
C=Path(__file__).resolve().parent
base=C.parents[1]/'TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc/camera/aidl'
out=C/'patched';out.mkdir(exist_ok=True)
parts=[]
def emit(name,src):
 f=base/name;prev=f.read_text(encoding='utf8') if f.exists() else ''
 x=src.rstrip()+'\n';(out/name).write_bytes(x.encode())
 if x!=prev:
  parts.extend(difflib.unified_diff(prev.splitlines(True),x.splitlines(True),fromfile='a/'+name if f.exists() else '/dev/null',tofile='b/'+name))
def sub(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
h=(base/'CameraProvider.h').read_text()
h=sub(h,'#include "CamssSensor.h"','#include "CamssSensor.h"\n#include "TorchController.h"')
h=sub(h,'Tb371fcCameraSession(int camId, std::shared_ptr<ICameraDeviceCallback> callback);','''Tb371fcCameraSession(int camId, std::shared_ptr<ICameraDeviceCallback> callback,
                          std::shared_ptr<TorchController> torch);''')
h=sub(h,'    std::shared_ptr<ICameraDeviceCallback> callback_;','''    std::shared_ptr<ICameraDeviceCallback> callback_;
    std::shared_ptr<TorchController> torch_;''')
h=sub(h,'    explicit Tb371fcCameraDevice(int camId);','''    explicit Tb371fcCameraDevice(int camId);
    void setTorchCallback(const std::shared_ptr<ICameraProviderCallback>& callback);''')
h=sub(h,'    std::mutex openLock_;','    std::shared_ptr<TorchController> torch_;\n    std::mutex openLock_;')
h=sub(h,'    std::shared_ptr<ICameraProviderCallback> callback_;\n','')
s=(base/'CameraProvider.cpp').read_text()
s=sub(s,'#include <aidl/android/hardware/camera/common/Status.h>','#include <aidl/android/hardware/camera/common/Status.h>\n#include <aidl/android/hardware/camera/common/TorchModeStatus.h>')
s=sub(s,'const int32_t maxTorch = 255;','const int32_t maxTorch = TorchController::kMaximum;')
s=sub(s,'const int32_t defTorch = 128;','const int32_t defTorch = TorchController::kDefault;')
i=s.index('Tb371fcCameraSession::Tb371fcCameraSession(int camId,');j=s.index('    reqQueue_',i)
s=s[:i]+'''Tb371fcCameraSession::Tb371fcCameraSession(int camId,
                                           std::shared_ptr<ICameraDeviceCallback> callback,
                                           std::shared_ptr<TorchController> torch)
    : spec_(getSensorSpec(camId)), callback_(std::move(callback)),
      torch_(std::move(torch)), sensor_(spec_) {
'''+s[j:]
s=sub(s,'    streams_.clear();\n    return ScopedAStatus::ok();\n}', '''    streams_.clear();
    if (torch_) torch_->endCamera();
    return ScopedAStatus::ok();
}''')
s=sub(s,'Tb371fcCameraDevice::Tb371fcCameraDevice(int camId) : spec_(getSensorSpec(camId)) {}',r'''Tb371fcCameraDevice::Tb371fcCameraDevice(int camId) : spec_(getSensorSpec(camId)) {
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
}''')
s=sub(s,'    auto session = ndk::SharedRefBase::make<Tb371fcCameraSession>(spec_.id, callback);','''    if (torch_) {
        const auto rc = torch_->beginCamera();
        if (rc) return torchResult(rc);
    }
    auto session = ndk::SharedRefBase::make<Tb371fcCameraSession>(spec_.id, callback, torch_);''')
i=s.index('ScopedAStatus Tb371fcCameraDevice::setTorchMode');j=s.index('ScopedAStatus Tb371fcCameraDevice::constructDefaultRequestSettings',i)
s=s[:i]+'''ScopedAStatus Tb371fcCameraDevice::setTorchMode(bool on) {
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

'''+s[j:]
s=sub(s,'    callback_ = callback;\n    return ScopedAStatus::ok();','''    for (const auto& entry : devices_) entry.second->setTorchCallback(callback);
    return ScopedAStatus::ok();''')
emit('CameraProvider.h',h)
emit('CameraProvider.cpp',s)
emit('TorchController.h',(C/'TorchController.h').read_text())
for name in ['CamssSensor.cpp','CamssSensor.h','main.cpp','Android.bp']:shutil.copyfile(base/name,out/name)
patch=''.join(parts).encode()
(C/'26-provider.patch').write_bytes(patch)
print('provider patch',len(patch),hashlib.sha256(patch).hexdigest())
