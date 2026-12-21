"""Add ordered motor ownership and validated CDAF transitions over the independently built photo change."""
from pathlib import Path
import shutil,difflib,hashlib,re
C=Path(__file__).resolve().parent
s=C/'source';dest=C/'joined';dest.mkdir(exist_ok=True)
diff=[]
def put(n,v):
 old=(s/n).read_text(encoding='utf8')
 diff.extend(difflib.unified_diff(old.splitlines(True),v.splitlines(True),'a/'+n,'b/'+n))
 (dest/n).write_bytes(v.encode())
def sub(a,o,n):
 assert a.count(o)==1,(o,a.count(o))
 return a.replace(o,n)
k=(s/'CamssSensor.h').read_text()
k=sub(k,'    int getFocusPosition() const { return focusPos_; }','''    int getFocusPosition() const { return focusPos_; }
    bool hasFocusMotor() const { return afFd_ >= 0; }''')
put('CamssSensor.h',k)
k=(s/'CamssSensor.cpp').read_text()
i=k.index('    // Open rear AF subdev');j=k.index('    int type = kBufType;',i);k=k[:i]+k[j:]
k=sub(k,'    running_ = true;','''    running_ = true;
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
    }''')
old='''    if (afFd_ >= 0) {
        close(afFd_);
        afFd_ = -1;
    }
'''
k=sub(k,old,'')
k=sub(k,'void CamssSensor::stop() {\n','''void CamssSensor::stop() {
    // Release the motor while its shared bus is still powered.
'''+old)
put('CamssSensor.cpp',k)
k=(s/'CameraProvider.h').read_text()
k=sub(k,'    bool afWaitSettle_ = false;', '''    bool afWaitSettle_ = false;
    int64_t afMoveNs_ = 0;
    bool moveFocus(int target);
    void rejectFocus(int error);''')
k=sub(k,'        bool triggerAf = false;','''        uint8_t afMode = ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
        bool triggerAf = false;''')
k=sub(k,'    LightRequest lastLight_{};', '''    LightRequest lastLight_{};
    uint8_t lastAfMode_ = ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE;''')
put('CameraProvider.h',k)
k=(s/'CameraProvider.cpp').read_text()
k=sub(k,'    afInitialCountdown_ = spec_.afSubdevName ? 10 : -1;', '''    afInitialCountdown_ = sensor_.hasFocusMotor() ? 10 : -1;
    afMoveNs_ = 0;
    afWaitSettle_ = false;
    afState_ = ANDROID_CONTROL_AF_STATE_INACTIVE;
    lastAfMode_ = spec_.afSubdevName ? ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE
                                     : ANDROID_CONTROL_AF_MODE_OFF;''')
k=sub(k,'            pr.light = lastLight_;','            pr.light = lastLight_;\n            pr.afMode = lastAfMode_;')
k=sub(k,'            getByte(ANDROID_CONTROL_CAPTURE_INTENT, pr.light.intent);','''            getByte(ANDROID_CONTROL_CAPTURE_INTENT, pr.light.intent);
            getByte(ANDROID_CONTROL_AF_MODE, pr.afMode);''')
k=sub(k,'        lastLight_ = pr.light;', '''        if (!spec_.afSubdevName) pr.afMode = ANDROID_CONTROL_AF_MODE_OFF;
        lastAfMode_ = pr.afMode;
        lastLight_ = pr.light;''')
k=sub(k,'void Tb371fcCameraSession::processOne(PendingRequest& req) {',r'''void Tb371fcCameraSession::rejectFocus(int error) {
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

void Tb371fcCameraSession::processOne(PendingRequest& req) {''')
i=k.index('        if (req.cancelAf) {');j=k.index('    // Use true full-resolution',i)
k=k[:i]+r'''        const bool continuous = req.afMode == ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE ||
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

'''+k[j:]
k=sub(k,'''        if (afWaitSettle_) {
            // Skip measuring the frame captured while VCM was still moving.
            afWaitSettle_ = false;
        } else {''','''        // A queued old frame is not the motor's settling frame. Reject
        // frames that ended before the move, then wait one fresh boundary.
        if (img.timestampNs <= afMoveNs_ || fire) {
            // Do not compare a flash-lit still to ambient-light preview frames.
        } else if (afWaitSettle_) {
            afWaitSettle_ = false;
        } else {''')
for phase in ('kCoarsePos[afStepIdx_]','afFinePositions_[0]','afFinePositions_[afStepIdx_]'):
 k=sub(k,'                    afCurTargetPos_ = '+phase+';\n                    sensor_.setFocusPosition(afCurTargetPos_);\n                    afWaitSettle_ = true;', '                    moveFocus('+phase+');')
i=k.index('                    sensor_.setFocusPosition(afBestPos_);')
j=k.index('\n                }',i)
k=k[:i]+'''                    const bool active = afState_ == ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN;
                    if (afBestScore_ <= 0.0) {
                        rejectFocus(-ENODATA);
                    } else if (moveFocus(afBestPos_)) {
                        afPhase_ = AfPhase::kIdle;
                        afState_ = active ? ANDROID_CONTROL_AF_STATE_FOCUSED_LOCKED
                                          : ANDROID_CONTROL_AF_STATE_PASSIVE_FOCUSED;
                        ALOGI("rear focus: scan complete, trigger=%d", int(active));
                    }'''+k[j:]
i=k.index('    const uint8_t afMode = spec_.afSubdevName ? ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE')
j=k.index('    const float focusDist',i)
k=k[:i]+'''    const uint8_t afMode = req.afMode;
    addEntry(&rm, ANDROID_CONTROL_AF_MODE, &afMode, 1);
    const uint8_t afState = afState_;
    addEntry(&rm, ANDROID_CONTROL_AF_STATE, &afState, 1);
'''+k[j:]
k=sub(k,'spec_.afSubdevName ? std::max(0.0f, static_cast<float>(sensor_.getFocusPosition() - 180) / 60.0f)','sensor_.hasFocusMotor() ? std::max(0.0f, static_cast<float>(sensor_.getFocusPosition() - 180) / 60.0f)')
assert k.count('sensor_.setFocusPosition(')==1
put('CameraProvider.cpp',k)
for fn in ('StillLight.h','TorchController.h','main.cpp','Android.bp'):shutil.copyfile(s/fn,dest/fn)
d=''.join(diff).encode();(C/'25-focus.patch').write_bytes(d)
print(len(d),hashlib.sha256(d).hexdigest())
