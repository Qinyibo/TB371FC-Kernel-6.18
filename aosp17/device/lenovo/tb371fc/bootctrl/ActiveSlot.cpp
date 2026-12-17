// SPDX-License-Identifier: Apache-2.0
#include "QtiBoot.h"

#include <cerrno>
#include <cstdint>
#include <limits.h>
#include <memory>

#include <gpt-utils.h>

int activeBootSlot() {
    constexpr int kAttrByte = AB_FLAG_OFFSET;
    constexpr uint8_t kActive = AB_PARTITION_ATTR_SLOT_ACTIVE;
    constexpr const char* kNames[] = {"boot_a", "boot_b"};
    int selected = -1;
    for (int i = 0; i < 2; ++i) {
        std::unique_ptr<gpt_disk, decltype(&gpt_disk_free)> disk(gpt_disk_alloc(), gpt_disk_free);
        if (!disk) return -ENOMEM;
        if (gpt_disk_get_disk_info(kNames[i], disk.get()) != 0) return -EIO;
        const auto* primary = gpt_disk_get_pentry(disk.get(), kNames[i], PRIMARY_GPT);
        const auto* backup = gpt_disk_get_pentry(disk.get(), kNames[i], SECONDARY_GPT);
        if (!primary || !backup || primary[kAttrByte] != backup[kAttrByte]) return -EIO;
        if (primary[kAttrByte] & kActive) {
            if (selected >= 0) return -EINVAL;
            selected = i;
        }
    }
    return selected >= 0 ? selected : -ENODATA;
}
