// SPDX-License-Identifier: Apache-2.0
#include <aidl/android/hardware/usb/gadget/BnUsbGadget.h>
#include <aidl/android/hardware/usb/gadget/GadgetFunction.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <android/log.h>
#include <fcntl.h>
#include <sys/inotify.h>
#include <unistd.h>

#include <chrono>
#include <cstring>
#include <condition_variable>
#include <mutex>
#include <string>

namespace {
using namespace aidl::android::hardware::usb::gadget;
using ndk::ScopedAStatus;
using Callback = std::shared_ptr<IUsbGadgetCallback>;
using F = GadgetFunction;
using std::string;

constexpr char root[] = "/config/usb_gadget/g1/";
constexpr char controller[] = "a600000.usb";
constexpr char tag[] = "UsbGadgetTB371FC";
constexpr char speedPath[] = "/sys/class/udc/a600000.usb/current_speed";

struct Profile {
    int64_t mask;
    const char* pid;
    const char* name;
    const char* media;
};
constexpr Profile profiles[] = {
    {F::NONE, nullptr, "none", nullptr},
    {F::ADB, "0x4ee7", "adb", nullptr},
    {F::MTP, "0x4ee1", "mtp", "mtp"},
    {int64_t(F::MTP) | F::ADB, "0x4ee2", "mtp_adb", "mtp"},
    {F::PTP, "0x4ee5", "ptp", "ptp"},
    {int64_t(F::PTP) | F::ADB, "0x4ee6", "ptp_adb", "ptp"},
};

bool failure(const string& path) {
    __android_log_print(ANDROID_LOG_ERROR, tag, "%s: %s", path.c_str(), strerror(errno));
    return false;
}

bool readValue(const string& path, string& value) {
    int fd = open(path.c_str(), O_RDONLY | O_CLOEXEC);
    if (fd < 0) return failure(path);
    char data[128];
    ssize_t n = TEMP_FAILURE_RETRY(read(fd, data, sizeof(data)));
    if (n < 0) failure(path);
    if (close(fd)) return failure(path);
    if (n < 0) return false;
    value.assign(data, n);
    if (value.ends_with('\n')) value.pop_back();
    return true;
}

bool setValue(const string& path, const string& value) {
    int fd = open(path.c_str(), O_WRONLY | O_CLOEXEC);
    if (fd < 0) return failure(path);
    ssize_t n = TEMP_FAILURE_RETRY(write(fd, value.data(), value.size()));
    if (n < 0) failure(path);
    if (close(fd)) return failure(path);
    if (n >= 0 && size_t(n) != value.size()) {
        __android_log_print(ANDROID_LOG_ERROR, tag, "Short write: %s", path.c_str());
    }
    return n == ssize_t(value.size());
}

string linkPath(int n) {
    return string(root) + "configs/b.1/f" + std::to_string(n);
}

bool disconnect() {
    string udc;
    if (!readValue(string(root) + "UDC", udc)) return false;
    return udc.empty() || setValue(string(root) + "UDC", "none");
}

bool selectProfile(const Profile& p) {
    if (!disconnect()) return false;
    for (int i : {2, 1}) {
        string link = linkPath(i);
        if (unlink(link.c_str()) && errno != ENOENT) return failure(link);
    }
    if (p.mask == F::NONE) return true;
    if (!setValue(string(root) + "idProduct", p.pid) ||
        !setValue(string(root) + "configs/b.1/strings/0x409/configuration", p.name))
        return false;
    int n = 1;
    for (const char* fn : {p.media, (p.mask & F::ADB) ? "adb" : nullptr}) {
        if (!fn) continue;
        string target = string(root) + "functions/ffs." + fn;
        if (symlink(target.c_str(), linkPath(n++).c_str())) return failure(target);
    }
    return true;
}

// FunctionFS owns the descriptors. Only bind the UDC when every selected
// function is ready, including after adbd or system_server reopens ep0.
class Gadget final : public BnUsbGadget {
    std::mutex lock;
    std::condition_variable changed;
    const Profile* current = &profiles[0];
    Status state = Status::FUNCTIONS_NOT_APPLIED;

    Status reconcile() {
        if (current->mask == F::NONE) return Status::FUNCTIONS_APPLIED;
        bool ready = true;
        for (const char* fn : {current->media, (current->mask & F::ADB) ? "adb" : nullptr}) {
            if (!fn) continue;
            string value;
            if (!readValue(string(root) + "functions/ffs." + fn + "/ready", value))
                return Status::ERROR;
            if (value != "1") ready = false;
        }
        if (!ready) return disconnect() ? Status::FUNCTIONS_NOT_APPLIED : Status::ERROR;
        string udc;
        if (!readValue(string(root) + "UDC", udc)) return Status::ERROR;
        if (udc.empty() && !setValue(string(root) + "UDC", controller)) return Status::ERROR;
        return Status::FUNCTIONS_APPLIED;
    }

public:
    void endpointsChanged() {
        std::lock_guard guard(lock);
        if (state == Status::ERROR) return;
        state = reconcile();
        changed.notify_all();
    }

    ScopedAStatus setCurrentUsbFunctions(int64_t mask, const Callback& cb,
                                        int64_t timeoutMs, int64_t id) override {
        Status result = Status::CONFIGURATION_NOT_SUPPORTED;
        for (const Profile& p : profiles) {
            if (p.mask != mask) continue;
            std::unique_lock guard(lock);
            current = &p;
            state = selectProfile(p) ? reconcile() : Status::ERROR;
            if (cb && state == Status::FUNCTIONS_NOT_APPLIED) {
                changed.wait_for(guard, std::chrono::milliseconds(timeoutMs),
                                 [this] { return state != Status::FUNCTIONS_NOT_APPLIED; });
            }
            result = state == Status::FUNCTIONS_APPLIED ? Status::SUCCESS : Status::ERROR;
            __android_log_print(ANDROID_LOG_INFO, tag, "%s state=%d", p.name, int(state));
            break;
        }
        if (cb) return cb->setCurrentUsbFunctionsCb(mask, result, id);
        return ScopedAStatus::ok();
    }

    ScopedAStatus getCurrentUsbFunctions(const Callback& cb, int64_t id) override {
        std::lock_guard guard(lock);
        return cb->getCurrentUsbFunctionsCb(current->mask, state, id);
    }

    ScopedAStatus reset(const Callback& cb, int64_t id) override {
        std::lock_guard guard(lock);
        state = disconnect() ? reconcile() : Status::ERROR;
        return cb->resetCb(state == Status::FUNCTIONS_APPLIED ? Status::SUCCESS : Status::ERROR, id);
    }

    ScopedAStatus getUsbSpeed(const Callback& cb, int64_t id) override {
        string value;
        UsbSpeed speed = UsbSpeed::UNKNOWN;
        if (readValue(speedPath, value)) {
            if (value == "full-speed") speed = UsbSpeed::FULLSPEED;
            if (value == "high-speed") speed = UsbSpeed::HIGHSPEED;
            if (value == "super-speed") speed = UsbSpeed::SUPERSPEED;
            if (value == "super-speed-plus") speed = UsbSpeed::SUPERSPEED_10Gb;
        }
        return cb->getUsbSpeedCb(speed, id);
    }
};
} // namespace

int main() {
    int fd = inotify_init1(IN_CLOEXEC);
    if (fd < 0) {
        failure("inotify_init1");
        return EXIT_FAILURE;
    }
    for (auto fn : {"adb", "mtp", "ptp"}) {
        string dir = string("/dev/usb-ffs/") + fn;
        if (inotify_add_watch(fd, dir.c_str(), IN_CREATE | IN_DELETE | IN_OPEN | IN_CLOSE_WRITE) < 0) {
            failure(dir);
            return EXIT_FAILURE;
        }
    }
    auto gadget = ndk::SharedRefBase::make<Gadget>();
    string name = string(Gadget::descriptor) + "/default";
    if (!ABinderProcess_setThreadPoolMaxThreadCount(1) ||
        AServiceManager_addService(gadget->asBinder().get(), name.c_str()) != STATUS_OK)
        return EXIT_FAILURE;
    ABinderProcess_startThreadPool();
    char events[4096];
    for (;;) {
        if (TEMP_FAILURE_RETRY(read(fd, events, sizeof(events))) <= 0) {
            failure("FunctionFS events");
            return EXIT_FAILURE;
        }
        gadget->endpointsChanged();
    }
}
