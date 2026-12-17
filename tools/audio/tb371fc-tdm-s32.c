// SPDX-License-Identifier: Apache-2.0
/* Host-testable S16 stereo to four-slot S32_LE packing. No device access.
 * Slot numbers are digital indices, NOT physical speaker positions.
 * Build: cc -std=c11 -Wall -Wextra -Werror -DTB_PACK_TEST tb371fc-tdm-s32.c -o tdm-test
 */
#include <errno.h>
#include <stddef.h>
#include <stdint.h>

int tb371fc_pack_tdm_s32(const int16_t *src, size_t samples,
                        uint8_t *dst, size_t dst_bytes, size_t frames,
                        const int8_t route[4])
{
    if (!route || (frames && (!src || !dst)))
        return -EINVAL;
    if (frames > samples / 2 || frames > dst_bytes / 16)
        return -ENOSPC;

    for (size_t lane = 0; lane < 4; ++lane)
        if (route[lane] < -1 || route[lane] > 1)
            return -EINVAL;

    for (size_t f = 0; f < frames; ++f) {
        for (size_t lane = 0; lane < 4; ++lane) {
            const int8_t from = route[lane];
            const uint16_t sample = from < 0 ? 0 : (uint16_t)src[2 * f + (size_t)from];
            const size_t off = 16 * f + 4 * lane;
            /* Normalize the sample to Q31: exact S16 amplitude, no extra gain. */
            dst[off] = dst[off + 1] = 0;
            dst[off + 2] = (uint8_t)(sample & 0xff);
            dst[off + 3] = (uint8_t)(sample >> 8);
        }
    }
    return 0;
}

#ifdef TB_PACK_TEST
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    const int8_t duplicate[] = {0, 1, 0, 1};
    const int8_t bad[] = {0, 1, -1, 2};
    const int16_t src[] = {INT16_MIN, INT16_MAX, -1, 1, 0, 0};
    const uint8_t expect[] = {
        0,0,0,0x80, 0,0,0xff,0x7f, 0,0,0,0x80, 0,0,0xff,0x7f,
        0,0,0xff,0xff, 0,0,1,0, 0,0,0xff,0xff, 0,0,1,0,
        0,0,0,0, 0,0,0,0, 0,0,0,0, 0,0,0,0
    };
    uint8_t out[49];
    memset(out, 0x56, sizeof out);
    assert(tb371fc_pack_tdm_s32(src, 6, out, 48, 3, bad) == -EINVAL);
    assert(tb371fc_pack_tdm_s32(src, 5, out, 48, 3, duplicate) == -ENOSPC);
    assert(tb371fc_pack_tdm_s32(src, 6, out, 47, 3, duplicate) == -ENOSPC);
    assert(tb371fc_pack_tdm_s32(src, SIZE_MAX, out, SIZE_MAX, SIZE_MAX, duplicate) == -ENOSPC);
    assert(tb371fc_pack_tdm_s32(NULL, 6, out, 48, 3, duplicate) == -EINVAL);
    for (size_t i = 0; i < sizeof out; ++i) assert(out[i] == 0x56);
    assert(tb371fc_pack_tdm_s32(src, 6, out, 48, 3, duplicate) == 0);
    assert(!memcmp(expect, out, sizeof expect) && out[48] == 0x56);
    assert(tb371fc_pack_tdm_s32(NULL, 0, NULL, 0, 0, duplicate) == 0);
    for (size_t lane = 0; lane < 4; ++lane) {
        int8_t one[] = {-1, -1, -1, -1};
        one[lane] = 1;
        memset(out, 0x56, sizeof out);
        assert(tb371fc_pack_tdm_s32(src, 2, out, 16, 1, one) == 0);
        for (size_t i = 0; i < 16; ++i) {
            const uint8_t v = i == 4*lane+2 ? 0xff : i == 4*lane+3 ? 0x7f : 0;
            assert(out[i] == v);
        }
        assert(out[16] == 0x56);
    }
    puts("PASS: S32_LE full scale, sign, zero, four isolated slots, length guard");
    return 0;
}
#endif
