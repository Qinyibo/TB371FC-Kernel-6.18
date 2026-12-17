// SPDX-License-Identifier: Apache-2.0
#include <array>
#include <cerrno>
#include <cmath>

#include "Rear.h"

namespace tb371fc {
namespace {

// Each packed group holds four high bytes followed by four two-bit tails.
inline int sumEven(const uint8_t *p) { return 4 * (p[0] + p[2]) + (p[4] & 3) + ((p[4] >> 4) & 3); }
inline int sumOdd(const uint8_t *p) { return 4 * (p[1] + p[3]) + ((p[4] >> 2) & 3) + (p[4] >> 6); }

// S5K4H7 reference pedestal. This transfer curve is not an AWB or CCM profile.
constexpr int kBlack = 64;
const auto curve = [] {
    std::array<uint8_t, 1024> table{};
    for (unsigned i = kBlack + 1; i < table.size(); i++) {
        double x = double(i - kBlack) / (1023 - kBlack);
        table[i] = std::lround(255 * (x < 0.018 ? 4.5 * x : 1.099 * std::pow(x, 0.45) - 0.099));
    }
    return table;
}();

struct RGB {
    int r, g, b;
};

inline RGB bin4x4(const uint8_t *p, unsigned stride) {
    auto q = p + stride;
    auto s = q + stride;
    auto t = s + stride;
    return {curve[(sumOdd(p) + sumOdd(s) + 2) / 4],
            curve[(sumEven(p) + sumEven(s) + sumOdd(q) + sumOdd(t) + 4) / 8],
            curve[(sumEven(q) + sumEven(t) + 2) / 4]};
}
}  // namespace

int render(const Frame &frame, const Plane (&planes)[3]) {
    if (!frame.data || frame.stride < kPackedRow ||
        frame.bytes < (kHeight - 1ULL) * frame.stride + kPackedRow)
        return -EINVAL;
    for (int i = 0; i < 3; ++i) {
        const auto &p = planes[i];
        unsigned w = i ? kPreviewWidth / 2 : kPreviewWidth;
        if (!p.data || (p.pixelStride != 1 && !(i && p.pixelStride == 2)) ||
            p.rowStride < (w - 1) * p.pixelStride + 1)
            return -EINVAL;
    }
    const auto &[y, u, v] = planes;
    // Limited-range BT.601. One chroma pair per four output luma samples.
    for (size_t row = 0; row < kPreviewHeight; row += 2) {
        auto top = frame.data + 4 * row * frame.stride;
        auto dst = y.data + row * y.rowStride;
        auto cb = u.data + row / 2 * u.rowStride;
        auto cr = v.data + row / 2 * v.rowStride;
        for (size_t col = 0; col < kPreviewWidth; col += 2) {
            RGB sum{};
            for (size_t j = 0; j < 2; ++j) {
                auto line = top + 4 * j * frame.stride;
                for (size_t i = 0; i < 2; ++i) {
                    RGB c = bin4x4(line + 5 * (col + i), frame.stride);
                    dst[j * y.rowStride + col + i] =
                        16 + ((66 * c.r + 129 * c.g + 25 * c.b + 128) >> 8);
                    sum.r += c.r;
                    sum.g += c.g;
                    sum.b += c.b;
                }
            }
            cb[col / 2 * u.pixelStride] =
                128 + ((-38 * sum.r - 74 * sum.g + 112 * sum.b + 512) >> 10);
            cr[col / 2 * v.pixelStride] =
                128 + ((112 * sum.r - 94 * sum.g - 18 * sum.b + 512) >> 10);
        }
    }
    return 0;
}

}  // namespace tb371fc
