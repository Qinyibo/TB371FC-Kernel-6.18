// SPDX-License-Identifier: Apache-2.0
#include "primary/SpeakerLayout.h"
#include <array>
#include <cassert>
#include <cstdio>

int main() {
    // Left-hand pair by physical TDM slot, starting at natural orientation.
    constexpr int left[] = {0xc, 0x5, 0x3, 0xa};
    std::array<char, 1 + 480 * 4> bytes{};
    std::array<int16_t, 480 * 4 + 1> output{};
    for (int rotation = 0; rotation < 4; ++rotation) {
        tb371fc::speakerLayout.store(&tb371fc::kLayouts[rotation]);
        for (int n : {0, 1, 117, 479, 480}) {
            for (int i = 0; i < n; ++i) {
                const int16_t lr[] = {int16_t(32767 - i), int16_t(-32768 + i)};
                std::memcpy(bytes.data() + 1 + i * 4, lr, sizeof(lr));
            }
            output.fill(123);
            tb371fc::speakerLayout.load()->expand(bytes.data() + 1, output.data(), n);
            for (int i = 0; i < n; ++i) {
                for (int j = 0; j < 4; ++j) {
                    assert(output[4 * i + j] == ((left[rotation] & (1 << j)) ? 32767 - i : -32768 + i));
                }
            }
            assert(output[n * 4] == 123);
        }
        std::printf("DEG_%d left mask=%x PASS\n", 90 * rotation, left[rotation]);
    }
}
