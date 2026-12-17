// SPDX-License-Identifier: Apache-2.0
#include <cstdint>
#include <limits.h>
#include <iostream>
#include "gpt-utils.h"
const char ab[][MAX_GPT_NAME_SIZE] = {AB_PTN_LIST};
const char sw[][MAX_GPT_NAME_SIZE] = {PTN_SWAP_LIST};
static_assert(AB_FLAG_OFFSET == 0x36);
static_assert(AB_PARTITION_ATTR_BOOT_SUCCESSFUL == 0x40);
static_assert(AB_PARTITION_ATTR_UNBOOTABLE == 0x80);
static_assert(AB_PARTITION_ATTR_SLOT_ACTIVE == 4);
static_assert(sizeof(ab) == 39 * 72 && sizeof(sw) == 33 * 72);
int main() {
    std::cout.write(reinterpret_cast<const char*>(ab), sizeof(ab));
    std::cout.write(reinterpret_cast<const char*>(sw), sizeof(sw));
    return std::cout.good() ? 0 : 1;
}
