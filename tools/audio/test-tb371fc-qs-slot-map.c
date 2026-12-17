// SPDX-License-Identifier: Apache-2.0
#include "tb371fc-qs-slot-map.h"

#include <assert.h>
#include <string.h>

int main(void)
{
    const int16_t input[] = {INT16_MIN, 0, 0, INT16_MAX, -27, 70};
    const int16_t expected[] = {INT16_MIN, 0, INT16_MIN, 0,
                                0, INT16_MAX, 0, INT16_MAX,
                                -27, 70, -27, 70};
    int16_t result[13] = {[12] = 555};
    int16_t sentinels[] = {321, 322, 323, 324};

    assert(tb371fc_qs_map_s16(input, 6, result, 12) == 0);
    assert(memcmp(result, expected, sizeof(expected)) == 0);
    assert(result[12] == 555);
    assert(tb371fc_qs_map_s16(input, 3, sentinels, 4) == -1);
    assert(tb371fc_qs_map_s16(input, 4, sentinels, 4) == -1);
    assert(tb371fc_qs_map_s16(input, SIZE_MAX - 1, sentinels, SIZE_MAX) == -1);
    assert(tb371fc_qs_map_s16(NULL, 2, sentinels, 4) == -1);
    assert(tb371fc_qs_map_s16(NULL, 0, NULL, 0) == 0);
    assert(sentinels[0] == 321 && sentinels[3] == 324);
    return 0;
}
