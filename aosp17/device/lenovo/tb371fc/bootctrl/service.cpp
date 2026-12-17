// SPDX-License-Identifier: Apache-2.0
#include "QtiBoot.h"
#include <aidl/android/hardware/boot/BnBootControl.h>
#include <android/binder_manager.h>
#include <android/binder_process.h>
#include <android/log.h>
#include <cstdlib>
#include <string>

namespace {
using aidl::android::hardware::boot::BnBootControl;
using aidl::android::hardware::boot::MergeStatus;
using ndk::ScopedAStatus;
constexpr char kTag[] = "BootControlTB371FC";

#define CHECK_STATUS(s) static_assert(static_cast<int>(MergeStatus::s) == static_cast<int>(QtiMerge::s))
CHECK_STATUS(NONE);
CHECK_STATUS(UNKNOWN);
CHECK_STATUS(SNAPSHOTTED);
CHECK_STATUS(MERGING);
CHECK_STATUS(CANCELLED);
#undef CHECK_STATUS

// Serialized by the single Binder thread. No cached slot state.
class BootControl final : public BnBootControl {
    static ScopedAStatus failure(const char* operation, int error) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "%s failed: %d", operation, error);
        return ScopedAStatus::fromServiceSpecificErrorWithMessage(COMMAND_FAILED, operation);
    }

    static bool valid(int32_t slot) { return slot >= 0 && slot < 2; }

    static ScopedAStatus query(int32_t slot, bool* out, int (*fn)(unsigned), const char* name) {
        if (!valid(slot)) return ScopedAStatus::fromServiceSpecificError(INVALID_SLOT);
        const int result = fn(slot);
        if (result < 0) return failure(name, result);
        *out = result != 0;
        return ScopedAStatus::ok();
    }

  public:
    ScopedAStatus getActiveBootSlot(int32_t* out) override {
        int active = activeBootSlot();
        if (active < 0) return failure(__func__, active);
        *out = active;
        return ScopedAStatus::ok();
    }
    ScopedAStatus getCurrentSlot(int32_t* out) override {
        const auto current = get_current_slot();
        if (current >= 2) return failure(__func__, current);
        *out = current;
        return ScopedAStatus::ok();
    }
    ScopedAStatus getNumberSlots(int32_t* out) override {
        const auto count = get_number_slots();
        if (count != 2) return failure(__func__, count);
        *out = count;
        return ScopedAStatus::ok();
    }
    ScopedAStatus getSuffix(int32_t slot, std::string* out) override {
        if (!valid(slot)) {
            out->clear();  // IBootControl specifies an empty suffix for an invalid index.
            return ScopedAStatus::ok();
        }
        const char* suffix = get_suffix(slot);
        if (!suffix) return failure(__func__, slot);
        *out = suffix;
        return ScopedAStatus::ok();
    }
    ScopedAStatus isSlotBootable(int32_t slot, bool* out) override {
        return query(slot, out, is_slot_bootable, __func__);
    }
    ScopedAStatus isSlotMarkedSuccessful(int32_t slot, bool* out) override {
        return query(slot, out, is_slot_marked_successful, __func__);
    }
    ScopedAStatus markBootSuccessful() override {
        const auto current = get_current_slot();
        if (current >= 2) return failure(__func__, current);
        const int result = mark_boot_successful();
        if (result != 0) return failure(__func__, result);
        const int success = is_slot_marked_successful(current);
        __android_log_print(ANDROID_LOG_INFO, kTag, "markBootSuccessful caller=%d slot=%u readback=%d",
                            AIBinder_getCallingPid(), current, success);
        if (success != 1) return failure(__func__, success);
        return ScopedAStatus::ok();
    }
    ScopedAStatus setActiveBootSlot(int32_t slot) override {
        if (!valid(slot)) return ScopedAStatus::fromServiceSpecificError(INVALID_SLOT);
        const int result = set_active_boot_slot(slot);
        if (result != 0) return failure(__func__, result);
        return ScopedAStatus::ok();
    }
    ScopedAStatus setSlotAsUnbootable(int32_t slot) override {
        if (!valid(slot)) return ScopedAStatus::fromServiceSpecificError(INVALID_SLOT);
        const int result = set_slot_as_unbootable(slot);
        if (result != 0) return failure(__func__, result);
        return ScopedAStatus::ok();
    }
    ScopedAStatus getSnapshotMergeStatus(MergeStatus* out) override {
        const auto status = get_snapshot_merge_status();
        if (status < QtiMerge::NONE || status > QtiMerge::CANCELLED)
            return failure(__func__, static_cast<int>(status));
        *out = static_cast<MergeStatus>(status);
        return ScopedAStatus::ok();
    }
    ScopedAStatus setSnapshotMergeStatus(MergeStatus status) override {
        if (status < MergeStatus::NONE || status > MergeStatus::CANCELLED)
            return ScopedAStatus::fromExceptionCode(EX_ILLEGAL_ARGUMENT);
        if (!set_snapshot_merge_status(static_cast<QtiMerge>(status)))
            return failure(__func__, static_cast<int>(status));
        return ScopedAStatus::ok();
    }
};
}  // namespace

int main() {
    if (!ABinderProcess_setThreadPoolMaxThreadCount(0)) return EXIT_FAILURE;
    if (!bootcontrol_init()) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "Qualcomm Boot Control initialization failed");
        return EXIT_FAILURE;
    }
    auto service = ndk::SharedRefBase::make<BootControl>();
    const auto instance = std::string(BootControl::descriptor) + "/default";
    const auto rc = AServiceManager_addService(service->asBinder().get(), instance.c_str());
    if (rc != STATUS_OK) {
        __android_log_print(ANDROID_LOG_ERROR, kTag, "registration failed: %d", rc);
        return EXIT_FAILURE;
    }
    __android_log_print(ANDROID_LOG_INFO, kTag, "registered %s", instance.c_str());
    ABinderProcess_joinThreadPool();
    return EXIT_FAILURE;
}
