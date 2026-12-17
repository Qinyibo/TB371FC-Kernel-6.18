// SPDX-License-Identifier: Apache-2.0
// TB371FC, A17. This kernel exposes a Type-C sink with independent USB data roles.
#include <aidl/android/hardware/usb/BnUsb.h>
#include <aidl/android/hardware/usb/IUsbCallback.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <android/log.h>
#include <cutils/uevent.h>
#include <sys/stat.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <mutex>
#include <string_view>

namespace {
using namespace aidl::android::hardware::usb;
using ndk::ScopedAStatus;
using std::string;
using Callback = std::shared_ptr<IUsbCallback>;
constexpr char kPort[] = "port0";
constexpr char kPath[] = "/sys/class/typec/port0";
constexpr char kTag[] = "UsbPortTB371FC";

bool readLine(const string& path, string& value) {
    std::ifstream input(path);
    if (!input) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "Cannot open %s: %m", path.c_str());
        return false;
    }
    if (std::getline(input, value) && !value.empty()) return true;
    __android_log_print(ANDROID_LOG_ERROR, kTag, "No readable value at %s", path.c_str());
    return false;
}

struct Roles {
    PortDataRole data;
    bool dual;
};

bool decodeRoles(std::string_view data, std::string_view power, std::string_view type, Roles& roles) {
    if (power != "[sink]" || type != "[sink]") return false;
    if (data == "[device]") roles = {PortDataRole::DEVICE, false};
    else if (data == "host [device]") roles = {PortDataRole::DEVICE, true};
    else if (data == "[host] device") roles = {PortDataRole::HOST, true};
    else return false;
    return true;
}

bool readRoles(Roles& roles) {
    const string root = kPath;
    string data, power, type;
    if (!readLine(root + "/data_role", data) || !readLine(root + "/power_role", power) ||
        !readLine(root + "/port_type", type)) return false;
    if (!decodeRoles(data, power, type, roles)) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "Unexpected kernel roles %s %s %s",
                            data.c_str(), power.c_str(), type.c_str());
        return false;
    }
    return true;
}

bool snapshot(PortStatus& port) {
    const string root = kPath;
    Roles roles;
    if (!readRoles(roles)) return false;
    port.portName = kPort;
    port.supportedModes = {roles.dual ? PortMode::DRP : PortMode::UFP};
    port.usbDataStatus = {UsbDataStatus::UNKNOWN};
    struct stat st;
    const string partner = root + "-partner";
    if (stat(partner.c_str(), &st)) {
        if (errno != ENOENT) {
            __android_log_print(ANDROID_LOG_ERROR, kTag, "stat %s: %m", partner.c_str());
            return false;
        }
        port.plugOrientation = PlugOrientation::UNPLUGGED;
        port.powerBrickStatus = PowerBrickStatus::NOT_CONNECTED;
        return true;
    }
    string orientation;
    if (!readLine(root + "/orientation", orientation)) return false;
    if (orientation == "normal") port.plugOrientation = PlugOrientation::PLUGGED_NORMAL;
    else if (orientation == "reverse") port.plugOrientation = PlugOrientation::PLUGGED_FLIPPED;
    else if (orientation == "unknown") port.plugOrientation = PlugOrientation::PLUGGED_UNKNOWN;
    else {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "Unexpected orientation %s", orientation.c_str());
        return false;
    }
    port.currentPowerRole = PortPowerRole::SINK;
    port.currentMode = roles.data == PortDataRole::HOST ? PortMode::DFP : PortMode::UFP;
    port.currentDataRole = roles.data;
    port.powerBrickStatus = PowerBrickStatus::UNKNOWN;
    // A detached gadget can retain its last state. Never use it to describe a host.
    if (roles.data == PortDataRole::DEVICE) {
        string udc;
        if (!readLine("/sys/class/udc/a600000.usb/state", udc)) return false;
        if (udc == "configured" || udc == "addressed" || udc == "suspended")
            port.usbDataStatus = {UsbDataStatus::ENABLED};
    }
    return true;
}

class UsbPort final : public BnUsb {
    // oneway status callbacks must be submitted in snapshot order.
    std::mutex publishMutex_;
    std::mutex mutex_;
    Callback callback_;

    Callback callback() {
        std::lock_guard guard(mutex_);
        return callback_;
    }

    static Status unsupported(const string& name) {
        return name == kPort ? Status::NOT_SUPPORTED : Status::INVALID_ARGUMENT;
    }

    static ScopedAStatus publish(const Callback& cb, Status& status) {
        PortStatus port{};
        std::vector<PortStatus> ports;
        status = snapshot(port) ? Status::SUCCESS : Status::ERROR;
        if (status == Status::SUCCESS) ports.push_back(std::move(port));
        return cb->notifyPortStatusChange(ports, status);
    }

  public:
    void changed() {
        std::lock_guard order(publishMutex_);
        auto cb = callback();
        if (!cb) return;
        Status status;
        auto rc = publish(cb, status);
        if (!rc.isOk() || status != Status::SUCCESS)
            __android_log_print(ANDROID_LOG_ERROR, kTag, "Port update failed (%d): %s",
                                int(status), rc.getDescription().c_str());
    }

    ScopedAStatus setCallback(const Callback& cb) override {
        {
            std::lock_guard guard(mutex_);
            callback_ = cb;
        }
        changed();
        return ScopedAStatus::ok();
    }

    ScopedAStatus queryPortStatus(int64_t id) override {
        std::lock_guard order(publishMutex_);
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        Status status;
        auto result = publish(cb,status);
        if (!result.isOk()) return result;
        return cb->notifyQueryPortStatus("all", status, id);
    }

    ScopedAStatus queryStaticPortInformation(const string& name, int64_t id) override {
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        StaticPortInformation info{};
        auto status = Status::INVALID_ARGUMENT;
        Roles roles;
        if (name == kPort && !readRoles(roles)) {
            status = Status::ERROR;
        } else if (name == kPort) {
            info.portName = name;
            info.sysfsPath = kPath;
            info.connectorType = ConnectorType::C;
            info.powerRolesSupported = {PortPowerRole::SINK};
            info.dataRolesSupported = {PortDataRole::DEVICE};
            if (roles.dual) info.dataRolesSupported.push_back(PortDataRole::HOST);
            status = Status::SUCCESS;
        }
        return cb->notifyQueryStaticPortInformation(name, info, status, id);
    }

    // TCPM negotiates partner requests. This HAL does not initiate role swaps.
    ScopedAStatus switchRole(const string& name, const PortRole& role, int64_t id) override {
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        return cb->notifyRoleSwitchStatus(name,role,unsupported(name),id);
    }
    ScopedAStatus enableUsbData(const string& name, bool enable, int64_t id) override {
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        return cb->notifyEnableUsbDataStatus(name,enable,unsupported(name),id);
    }
    ScopedAStatus enableUsbDataWhileDocked(const string& name, int64_t id) override {
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        return cb->notifyEnableUsbDataWhileDockedStatus(name,unsupported(name),id);
    }
    ScopedAStatus enableContaminantPresenceDetection(const string& name, bool enable,
                                                    int64_t id) override {
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        return cb->notifyContaminantEnabledStatus(name,enable,unsupported(name),id);
    }
    ScopedAStatus limitPowerTransfer(const string& name, bool limit, int64_t id) override {
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        return cb->notifyLimitPowerTransferStatus(name,limit,unsupported(name),id);
    }
    ScopedAStatus resetUsbPort(const string& name, int64_t id) override {
        auto cb = callback();
        if (!cb) return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_STATE);
        return cb->notifyResetUsbPortStatus(name,unsupported(name),id);
    }
};
}  // namespace

int main(int argc, char** argv) {
    if (argc == 2 && !strcmp(argv[1],"--inspect")) {
        PortStatus status{};
        if (!snapshot(status)) return EXIT_FAILURE;
        puts(status.toString().c_str());
        return EXIT_SUCCESS;
    }
    if (argc != 1) return EXIT_FAILURE;
    int fd = uevent_open_socket(64 * 1024, true);
    if (fd < 0 || !ABinderProcess_setThreadPoolMaxThreadCount(1)) return EXIT_FAILURE;
    auto service = ndk::SharedRefBase::make<UsbPort>();
    auto name = string(UsbPort::descriptor) + "/default";
    if (AServiceManager_addService(service->asBinder().get(),name.c_str()) != STATUS_OK)
        return EXIT_FAILURE;
    ABinderProcess_startThreadPool();
    for (;;) {
        char data[64 * 1024];
        ssize_t size = TEMP_FAILURE_RETRY(uevent_kernel_multicast_recv(fd,data,sizeof(data)));
        if (size < 0 && errno == EIO) {
            __android_log_print(ANDROID_LOG_WARN,kTag,"Rejected non-kernel uevent");
            continue;
        }
        if ((size < 0 && errno == ENOBUFS) || size == sizeof(data)) {
            __android_log_print(ANDROID_LOG_WARN,kTag,"Lost uevents, rereading port0");
            service->changed();
            continue;
        }
        if (size <= 0) {
            __android_log_print(ANDROID_LOG_ERROR,kTag,"uevent size=%zd errno=%d",size,errno);
            return EXIT_FAILURE;
        }
        const std::string_view event(data,size);
        const auto path = event.substr(0,event.find(char(0)));
        if (path.ends_with("/typec/port0") || path.ends_with("/port0/port0-partner") ||
            path.ends_with("/udc/a600000.usb"))
            service->changed();
    }
}
