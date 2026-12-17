// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <android-base/unique_fd.h>
#include <cutils/native_handle.h>

#include "Rear.h"

namespace tb371fc {
// The caller owns the mapper import and must satisfy the acquire fence first.
// The caller must forward any release fence even if conversion fails.
int writeImported(const Frame &frame, const native_handle_t *buffer,
                  android::base::unique_fd &release);
}  // namespace tb371fc
