// SPDX-License-Identifier: Apache-2.0
#include "QtiBoot.h"
#include <cstdio>
int main() {
    // No initialization, registration, partition writes or snapshot calls.
    const unsigned n = get_number_slots();
    const auto current = get_current_slot();
    const int active = activeBootSlot();
    printf("slots=%u current=%u active=%d\n", n, current, active);
    if (n != 2 || current > 1 || active < 0) return 1;
    for (unsigned i = 0; i < n; ++i) {
        const auto* suffix = get_suffix(i);
        if (!suffix) return 2;
        int ok = is_slot_bootable(i);
        int success = is_slot_marked_successful(i);
        printf("slot=%u suffix=%s bootable=%d successful=%d\n",i,suffix,ok,success);
        if (ok < 0 || success < 0) return 3;
    }
}
