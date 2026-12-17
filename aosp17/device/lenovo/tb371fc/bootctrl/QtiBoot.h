// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <libboot_control_qti.h>

using QtiMerge = android::hardware::boot::V1_1::MergeStatus;

// Negative errno if GPT does not identify exactly one next slot.
int activeBootSlot();
