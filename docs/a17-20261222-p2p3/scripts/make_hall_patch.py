from pathlib import Path
import difflib, sys

W = Path('/var/tmp/role47-01a293b9/ubuntu/work/hardware/interfaces/sensors/common/default/2.X/multihal')
OUT = Path('/var/tmp/hall-multihal/patched')
PATCH_OUT = Path('<PROJECT_ROOT>/live-1221-01a2965a-w08/v23-hall/sensors-multihal-hall-lid.patch')
OUT.mkdir(parents=True, exist_ok=True)
PATCH_OUT.parent.mkdir(parents=True, exist_ok=True)

h_orig = (W / 'include/HalProxy.h').read_text()
c_orig = (W / 'HalProxy.cpp').read_text()

# Patch HalProxy.h
h_target = '    //! The mutex protecting writing to the fmq and the pending events queue\n    std::mutex mEventQueueWriteMutex;'
assert h_orig.count(h_target) == 1, 'HalProxy.h target missing'
h_add = '''    //! TB371FC native Hall Lid bridge (bu52053nvx Wakeup -> /dev/uinput EV_SW/SW_LID)
    void ensureHallLidLocked();
    void handleHallEvent(float rawVal);
    void destroyHallLid();
    std::mutex mHallMutex;
    int mHallUinputFd = -1;
    int mLastLidClosed = -1;
    std::atomic<int32_t> mHallSensorHandle{-1};
    std::atomic<bool> mHallInternalActive{false};
    std::atomic<bool> mHallClientEnabled{false};

'''
h_new = h_orig.replace(h_target, h_add + h_target, 1)

# Patch HalProxy.cpp
c_inc_t = '#include <dlfcn.h>'
assert c_orig.count(c_inc_t) == 1
c_new = c_orig.replace(c_inc_t, '''#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/uinput.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>''', 1)

# Destructor
c_dtor_t = '''HalProxy::~HalProxy() {
    stopThreads();
}'''
assert c_new.count(c_dtor_t) == 1
c_new = c_new.replace(c_dtor_t, '''HalProxy::~HalProxy() {
    stopThreads();
    destroyHallLid();
}''', 1)

# activate()
c_act_t = '''Return<Result> HalProxy::activate(int32_t sensorHandle, bool enabled) {
    if (!isSubHalIndexValid(sensorHandle)) {
        return Result::BAD_VALUE;
    }
    return getSubHalForSensorHandle(sensorHandle)
            ->activate(clearSubHalIndex(sensorHandle), enabled);
}'''
assert c_new.count(c_act_t) == 1
c_new = c_new.replace(c_act_t, '''Return<Result> HalProxy::activate(int32_t sensorHandle, bool enabled) {
    if (!isSubHalIndexValid(sensorHandle)) {
        return Result::BAD_VALUE;
    }
    if (mHallInternalActive.load() && sensorHandle == mHallSensorHandle.load()) {
        mHallClientEnabled.store(enabled);
        if (!enabled) {
            return Result::OK;
        }
    }
    return getSubHalForSensorHandle(sensorHandle)
            ->activate(clearSubHalIndex(sensorHandle), enabled);
}''', 1)

# initializeCommon() tail
c_init_t = '''    mCurrentOperationMode = OperationMode::NORMAL;

    return result;
}'''
assert c_new.count(c_init_t) == 1
c_new = c_new.replace(c_init_t, '''    mCurrentOperationMode = OperationMode::NORMAL;
    ensureHallLidLocked();

    return result;
}''', 1)

# postEventsToMessageQueue() + helpers
c_post_t = '''void HalProxy::postEventsToMessageQueue(const std::vector<Event>& events, size_t numWakeupEvents,
                                        V2_0::implementation::ScopedWakelock wakelock) {
    size_t numToWrite = 0;
    std::lock_guard<std::mutex> lock(mEventQueueWriteMutex);'''
assert c_new.count(c_post_t) == 1
c_helpers = '''static constexpr int32_t kTb371fcHallSensorType = 33171002;

void HalProxy::ensureHallLidLocked() {
    int32_t hallHandle = mHallSensorHandle.load();
    if (hallHandle < 0) {
        for (const auto& entry : mSensors) {
            const SensorInfo& info = entry.second;
            const bool isWake = (info.flags & static_cast<uint32_t>(V1_0::SensorFlagBits::WAKE_UP)) != 0;
            const bool isHallType = (static_cast<int32_t>(info.type) == kTb371fcHallSensorType) ||
                                    (info.typeAsString == "qti.sensor.hall_effect");
            if (isWake && isHallType && strstr(info.name.c_str(), "bu52053") != nullptr) {
                hallHandle = entry.first;
                mHallSensorHandle.store(hallHandle);
                break;
            }
        }
    }
    if (hallHandle < 0) {
        return;
    }

    {
        std::lock_guard<std::mutex> hlock(mHallMutex);
        if (mHallUinputFd < 0) {
            int fd = open("/dev/uinput", O_WRONLY | O_CLOEXEC);
            if (fd < 0) {
                ALOGE("tb371fc hall: open /dev/uinput failed: %s", strerror(errno));
                return;
            }
            struct uinput_setup usetup = {};
            usetup.id.bustype = BUS_VIRTUAL;
            strncpy(usetup.name, "TB371FC Hall Lid Switch", sizeof(usetup.name) - 1);
            if (ioctl(fd, UI_SET_EVBIT, EV_SYN) < 0 ||
                ioctl(fd, UI_SET_EVBIT, EV_SW) < 0 ||
                ioctl(fd, UI_SET_SWBIT, SW_LID) < 0 ||
                ioctl(fd, UI_DEV_SETUP, &usetup) < 0 ||
                ioctl(fd, UI_DEV_CREATE) < 0) {
                ALOGE("tb371fc hall: uinput setup failed: %s", strerror(errno));
                close(fd);
                return;
            }
            mHallUinputFd = fd;
            ALOGI("tb371fc hall: created /dev/uinput SW_LID for sensor handle 0x%x", hallHandle);
        }
    }

    auto subHal = getSubHalForSensorHandle(hallHandle);
    const int32_t rawHandle = clearSubHalIndex(hallHandle);
    subHal->batch(rawHandle, 0, 0);
    Result actRes = subHal->activate(rawHandle, true);
    if (actRes == Result::OK) {
        mHallInternalActive.store(true);
        ALOGI("tb371fc hall: armed bu52053nvx wakeup sensor (raw=0x%x)", rawHandle);
    } else {
        ALOGE("tb371fc hall: failed to activate sensor 0x%x: %" PRId32, rawHandle,
              static_cast<int32_t>(actRes));
    }
}

void HalProxy::handleHallEvent(float rawVal) {
    // Verified live on TB371FC: 0.000 = cover closed (SW_LID=1), 1.000 = cover open (SW_LID=0).
    const int lidClosed = (rawVal < 0.5f) ? 1 : 0;
    std::lock_guard<std::mutex> hlock(mHallMutex);
    if (mHallUinputFd < 0 || lidClosed == mLastLidClosed) {
        return;
    }
    struct input_event ev[2] = {};
    ev[0].type = EV_SW;
    ev[0].code = SW_LID;
    ev[0].value = lidClosed;
    ev[1].type = EV_SYN;
    ev[1].code = SYN_REPORT;
    ev[1].value = 0;
    ssize_t wr = write(mHallUinputFd, ev, sizeof(ev));
    if (wr == static_cast<ssize_t>(sizeof(ev))) {
        mLastLidClosed = lidClosed;
        ALOGI("tb371fc hall: raw=%.2f -> SW_LID=%d", rawVal, lidClosed);
    } else {
        ALOGE("tb371fc hall: write SW_LID=%d failed: wr=%zd err=%s", lidClosed, wr,
              strerror(errno));
    }
}

void HalProxy::destroyHallLid() {
    if (mHallInternalActive.exchange(false)) {
        int32_t h = mHallSensorHandle.load();
        if (h >= 0 && isSubHalIndexValid(h)) {
            getSubHalForSensorHandle(h)->activate(clearSubHalIndex(h), false);
        }
    }
    std::lock_guard<std::mutex> hlock(mHallMutex);
    if (mHallUinputFd >= 0) {
        ioctl(mHallUinputFd, UI_DEV_DESTROY);
        close(mHallUinputFd);
        mHallUinputFd = -1;
    }
}

void HalProxy::postEventsToMessageQueue(const std::vector<Event>& eventsIn,
                                        size_t numWakeupEventsIn,
                                        V2_0::implementation::ScopedWakelock wakelock) {
    const std::vector<Event>* eventsPtr = &eventsIn;
    std::vector<Event> filtered;
    size_t numWakeupEvents = numWakeupEventsIn;
    if (mHallInternalActive.load()) {
        const int32_t hallHandle = mHallSensorHandle.load();
        bool sawHall = false;
        for (const Event& e : eventsIn) {
            if (e.sensorHandle == hallHandle &&
                static_cast<int32_t>(e.sensorType) == kTb371fcHallSensorType) {
                sawHall = true;
                handleHallEvent(e.u.scalar);
            }
        }
        if (sawHall && !mHallClientEnabled.load()) {
            filtered.reserve(eventsIn.size());
            size_t droppedWakeup = 0;
            for (const Event& e : eventsIn) {
                if (e.sensorHandle == hallHandle &&
                    static_cast<int32_t>(e.sensorType) == kTb371fcHallSensorType) {
                    droppedWakeup++;
                    continue;
                }
                filtered.push_back(e);
            }
            if (filtered.empty()) {
                return;
            }
            numWakeupEvents = (numWakeupEvents > droppedWakeup) ? (numWakeupEvents - droppedWakeup) : 0;
            eventsPtr = &filtered;
        }
    }
    const std::vector<Event>& events = *eventsPtr;
    size_t numToWrite = 0;
    std::lock_guard<std::mutex> lock(mEventQueueWriteMutex);'''

c_new = c_new.replace(c_post_t, c_helpers, 1)

(OUT / 'HalProxy.h').write_text(h_new)
(OUT / 'HalProxy.cpp').write_text(c_new)

patch = ''
for name, old, new in [('include/HalProxy.h', h_orig, h_new), ('HalProxy.cpp', c_orig, c_new)]:
    patch += ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                          fromfile=f'a/{name}', tofile=f'b/{name}'))
PATCH_OUT.write_text(patch)
print(f'PATCH_WRITTEN {PATCH_OUT} bytes={len(patch)}')
