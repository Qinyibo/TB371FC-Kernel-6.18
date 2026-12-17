// SPDX-License-Identifier: Apache-2.0
#ifndef TB371FC_QS_SLOT_MAP_H
#define TB371FC_QS_SLOT_MAP_H

#include <stddef.h>
#include <stdint.h>

/*
 * Stock QS routes primary and secondary banks to slots 0/1 and 2/3.
 * Duplicate decoded stereo into both banks; caller supplies separate buffers.
 * Physical channel orientation still needs a listening test on the board.
 */
static inline int tb371fc_qs_map_s16(const int16_t *stereo,
                                    size_t stereo_samples,
                                    int16_t *slots, size_t slot_capacity)
{
    if (stereo_samples & 1 ||
        stereo_samples > SIZE_MAX / sizeof(int16_t) / 2 ||
        slot_capacity < 2 * stereo_samples ||
        (stereo_samples && (!stereo || !slots)))
        return -1;

    for (size_t i = 0; i < stereo_samples; i += 2) {
        int16_t l = stereo[i];
        int16_t r = stereo[i + 1];
        slots[2 * i] = slots[2 * i + 2] = l;
        slots[2 * i + 1] = slots[2 * i + 3] = r;
    }
    return 0;
}
#endif
