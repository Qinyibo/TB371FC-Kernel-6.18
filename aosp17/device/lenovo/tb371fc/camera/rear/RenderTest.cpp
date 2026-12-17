// SPDX-License-Identifier: Apache-2.0
// Exercise all four two-bit tails, quadrant position, row padding and flexible chroma.
#include <array>
#include <cassert>
#include <cerrno>
#include <vector>

#include "Rear.h"

using namespace tb371fc;
namespace {
constexpr size_t kStride = kPackedRow + 32;
constexpr size_t kPitch = kPreviewWidth + 16;
constexpr int kLow = 64;
constexpr int kHigh = 1023;
constexpr uint8_t kPadding = 0xff;

struct Color {
    int r, g, b;
    uint8_t y, u, v;
};
constexpr Color kChart[] = {{kHigh, kLow, kLow, 82, 90, 240},
                            {kLow, kHigh, kLow, 144, 54, 34},
                            {kLow, kLow, kHigh, 41, 240, 110},
                            {kHigh, kHigh, kHigh, 235, 128, 128}};

Color chart(size_t x, size_t y) {
    return kChart[(x >= kPreviewWidth / 2) + 2 * (y >= kPreviewHeight / 2)];
}

void pack(uint8_t *row, unsigned a, unsigned b) {
    row[0] = row[2] = a >> 2;
    row[1] = row[3] = b >> 2;
    row[4] = ((a & 3) | ((b & 3) << 2)) * 17;
}

void verify(const Frame &f, unsigned step, bool swap) {
    std::vector<uint8_t> y(kPitch * kPreviewHeight, kPadding);
    std::vector<uint8_t> uv(kPitch * kPreviewHeight / 2, kPadding);
    size_t split = step == 1 ? uv.size() / 2 : 1;
    Plane p[] = {{y.data(), kPitch, 1},
                 {uv.data() + (swap ? split : 0), uint32_t(kPitch / 2 * step), step},
                 {uv.data() + (swap ? 0 : split), uint32_t(kPitch / 2 * step), step}};
    assert(render(f, p) == 0);
    for (size_t i = 0; i < 3; ++i) {
        auto &plane = p[i];
        size_t scale = i ? 2 : 1;
        for (size_t row = 0; row < kPreviewHeight / scale; ++row) {
            for (size_t col = 0; col < kPitch / scale; ++col) {
                Color rgb = chart(col * scale, row * scale);
                uint8_t expected = col >= kPreviewWidth / scale ? kPadding
                                   : i == 0                     ? rgb.y
                                   : i == 1                     ? rgb.u
                                                                : rgb.v;
                assert(plane.data[row * plane.rowStride + col * plane.pixelStride] == expected);
            }
        }
    }
    Frame invalid = f;
    invalid.bytes = (kHeight - 1) * kStride + kPackedRow - 1;
    assert(render(invalid, p) == -EINVAL);
    p[1].rowStride = kPreviewWidth / 2 - 1;
    assert(render(f, p) == -EINVAL);
}
}  // namespace

int main() {
    std::vector<uint8_t> bytes(kStride * kHeight, kPadding);
    for (size_t row = 0; row < kHeight; ++row) {
        for (size_t col = 0; col < kWidth; col += 4) {
            Color c = chart(col / 4, row / 4);
            pack(bytes.data() + row * kStride + col / 4 * 5, row % 2 ? c.b : c.g,
                 row % 2 ? c.g : c.r);
        }
    }
    Frame f{bytes.data(), bytes.size(), kStride, 0, 0};
    verify(f, 1, false);
    verify(f, 2, false);
    verify(f, 2, true);
    // 67 and 64 share the same high eight bits. Ignoring the tails yields black.
    for (size_t row = 0; row < 4; row++) pack(bytes.data() + row * kStride, 67, 67);
    std::vector<uint8_t> test(kPitch * kPreviewHeight * 3 / 2);
    auto uv = test.data() + kPitch * kPreviewHeight;
    Plane p[] = {{test.data(), kPitch, 1}, {uv, kPitch, 2}, {uv + 1, kPitch, 2}};
    assert(render(f, p) == 0);
    assert(test[0] == 19);
}
