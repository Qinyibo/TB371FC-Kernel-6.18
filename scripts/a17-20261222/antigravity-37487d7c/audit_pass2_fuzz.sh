#!/bin/sh
set -eu
HDR_DIR=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/st2094_40_dev
cat > /tmp/fuzz_st2094.cpp <<'CPP'
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <random>
#include <vector>
#include "st2094_40.h"

using namespace android::tonemap::st2094_40;

static std::vector<uint8_t> buildPayload(uint8_t numWin, uint32_t targetNits,
                                         bool targetMat, uint8_t rows, uint8_t cols,
                                         uint32_t maxScl, uint32_t distVal,
                                         bool procMat, bool tmFlag,
                                         uint32_t kx, uint32_t ky,
                                         const std::vector<uint32_t>& anchors,
                                         bool satFlag, uint32_t satVal) {
    std::vector<uint8_t> bits;
    auto push = [&](int n, uint32_t v) {
        for (int i = n - 1; i >= 0; --i) bits.push_back((v >> i) & 1u);
    };
    push(8, 0xB5); push(16, 0x003C); push(16, 0x0001); push(8, 0x04); push(8, 1);
    push(2, numWin);
    for (uint8_t w = 1; w < numWin; ++w) {
        for (int i = 0; i < 19; ++i) push(8, 0);
        push(1, 0);
    }
    push(27, targetNits);
    push(1, targetMat ? 1 : 0);
    if (targetMat) {
        push(5, rows); push(5, cols);
        for (int i = 0; i < rows * cols; ++i) push(4, 1);
    }
    for (uint8_t w = 0; w < numWin; ++w) {
        for (int i = 0; i < 3; ++i) push(17, maxScl);
        push(17, maxScl / 2);
        push(4, distVal > 0 ? 1 : 0);
        if (distVal > 0) { push(7, 99); push(17, distVal); }
        push(10, 50);
    }
    push(1, procMat ? 1 : 0);
    if (procMat) {
        push(5, rows); push(5, cols);
        for (int i = 0; i < rows * cols; ++i) push(4, 1);
    }
    for (uint8_t w = 0; w < numWin; ++w) {
        push(1, tmFlag ? 1 : 0);
        if (tmFlag) {
            push(12, kx); push(12, ky);
            push(4, static_cast<uint32_t>(anchors.size()));
            for (uint32_t a : anchors) push(10, a);
        }
        push(1, satFlag ? 1 : 0);
        if (satFlag) push(6, satVal);
    }
    while (bits.size() % 8 != 0) bits.push_back(0);
    std::vector<uint8_t> out(bits.size() / 8, 0);
    for (size_t i = 0; i < bits.size(); ++i) out[i >> 3] |= (bits[i] << (7 - (i & 7)));
    return out;
}

static void assertMonotonic(const LutCurve& lut, double maxOut) {
    assert(lut.valid);
    assert(std::isfinite(lut.sourcePeakPQ) && lut.sourcePeakPQ > 0.0f);
    assert(lut.nits[0] == 0.0f);
    for (size_t i = 0; i < kLutSize; ++i) {
        assert(std::isfinite(lut.nits[i]));
        assert(lut.nits[i] >= 0.0f && lut.nits[i] <= static_cast<float>(maxOut) + 1e-4f);
        if (i > 0) assert(lut.nits[i] >= lut.nits[i - 1]);
    }
}

int main() {
    // 1. Null / tiny / oversized
    assert(!parseItuT35(nullptr, 0).valid);
    assert(!parseItuT35(nullptr, 100).valid);
    uint8_t z[1000] = {};
    assert(!parseItuT35(z, 0).valid);
    assert(!parseItuT35(z, 7).valid);
    // 2. Multi-window (2 & 3) with targeting & processing matrices
    auto w3 = buildPayload(3, 420, true, 2, 2, 10000, 0, true, true, 1200, 1800, {500, 700, 900}, true, 16);
    auto pw3 = parseItuT35(w3.data(), w3.size());
    assert(pw3.valid && pw3.numWindows == 3 && pw3.toneMappingFlag && pw3.colorSaturationMappingFlag);
    assertMonotonic(buildLutCurve(pw3, 420.0), 420.0);
    // 3. Invalid matrix dims (rows=1, rows=26)
    auto badm1 = buildPayload(1, 420, true, 1, 2, 10000, 0, false, false, 0, 0, {}, false, 0);
    assert(!parseItuT35(badm1.data(), badm1.size()).valid);
    auto badm2 = buildPayload(1, 420, true, 26, 2, 10000, 0, false, false, 0, 0, {}, false, 0);
    assert(!parseItuT35(badm2.data(), badm2.size()).valid);
    // 4. maxScl=0 falls back to distribution
    auto distOnly = buildPayload(1, 420, false, 0, 0, 0, 12000, false, true, 1000, 1500, {}, false, 0);
    auto pd = parseItuT35(distOnly.data(), distOnly.size());
    assert(pd.valid && std::abs(pd.sceneMaxNits() - 1200.0f) < 0.2f);
    assertMonotonic(buildLutCurve(pd, 420.0), 420.0);
    // 5. Inverted non-monotonic anchors & 15 anchors (max)
    auto inv = buildPayload(1, 1000, false, 0, 0, 40000, 0, false, true, 3000, 500,
                            {1023, 0, 1023, 0, 900, 100, 800, 200, 700, 300, 600, 400, 500, 450, 999}, false, 0);
    auto pi = parseItuT35(inv.data(), inv.size());
    assert(pi.valid && pi.numBezierAnchors == 15);
    assertMonotonic(buildLutCurve(pi, 420.0), 420.0);
    // 6. Dim scene (200 nits) on 500 nits panel: linear preservation
    auto dim = buildPayload(1, 500, false, 0, 0, 2000, 0, false, true, 1000, 500, {300, 600}, false, 0);
    auto pdim = parseItuT35(dim.data(), dim.size());
    auto ldim = buildLutCurve(pdim, 500.0);
    assertMonotonic(ldim, 500.0);
    assert(std::abs(sampleLut(ldim, 100.0) - 100.0) < 1.0);
    // 7. Invalid displayMaxLuminance values
    assert(!buildLutCurve(pw3, 0.0).valid);
    assert(!buildLutCurve(pw3, -5.0).valid);
    assert(!buildLutCurve(pw3, std::numeric_limits<double>::quiet_NaN()).valid);
    assert(!buildLutCurve(pw3, std::numeric_limits<double>::infinity()).valid);
    // 8. Oversized payload: trailing zeros OK up to 907+, nonzero rejected
    std::vector<uint8_t> pad = w3;
    pad.resize(950, 0);
    assert(parseItuT35(pad.data(), pad.size()).valid);
    pad[949] = 1;
    assert(!parseItuT35(pad.data(), pad.size()).valid);
    // 9. targetRefNits == 0 falls back to displayMaxLuminance
    auto t0 = buildPayload(1, 0, false, 0, 0, 20000, 0, false, true, 1000, 1500, {600, 800}, false, 0);
    auto pt0 = parseItuT35(t0.data(), t0.size());
    assert(pt0.valid);
    assertMonotonic(buildLutCurve(pt0, 500.0), 500.0);
    // 10. 5000 random fuzz payloads (valid header & pure random)
    std::mt19937 rng(20261221);
    for (int it = 0; it < 5000; ++it) {
        size_t len = rng() % 960;
        std::vector<uint8_t> buf(len);
        for (auto& x : buf) x = static_cast<uint8_t>(rng() & 0xff);
        if (it % 2 == 0 && len >= 8) {
            buf[0] = 0xB5; buf[1] = 0x00; buf[2] = 0x3C; buf[3] = 0x00; buf[4] = 0x01; buf[5] = 0x04; buf[6] = rng() & 1;
        }
        auto pm = parseItuT35(buf.data(), buf.size());
        if (pm.valid) {
            auto l = buildLutCurve(pm, 500.0);
            assertMonotonic(l, 500.0);
            double s = sampleLut(l, (rng() % 10000));
            assert(std::isfinite(s) && s >= 0.0 && s <= 500.0 + 1e-4);
        }
    }
    // 11. Compare real manifest sceneA/sceneB LUT at 500.0 nits
    const uint8_t sA[] = {0xb5,0x00,0x3c,0x00,0x01,0x04,0x01,0x40,0x00,0x0d,0x20,0x3e,0x80,0x1d,0x4c,0x0d,0xac,0x02,0x26,0x24,0x08,0x01,0x90,0x28,0x04,0xb0,0x50,0x09,0x60,0xc8,0x14,0x51,0x90,0x28,0xa2,0x58,0x46,0x52,0xd0,0x65,0x92,0xf8,0x76,0xc3,0x18,0x7d,0x00,0x00,0x56,0x66,0x0d,0x26,0x58,0xaf,0x31,0x6d,0x73,0x93,0xee,0xfd,0x4f,0x9b,0xf7,0x00};
    const uint8_t sB[] = {0xb5,0x00,0x3c,0x00,0x01,0x04,0x01,0x40,0x00,0x0d,0x21,0x38,0x80,0x98,0x58,0x4a,0x38,0x08,0xca,0x24,0x08,0x03,0x20,0x28,0x0c,0x80,0x50,0x1f,0x40,0xc8,0x4e,0x21,0x90,0x9c,0x42,0x59,0x57,0xc2,0xd1,0xf4,0x02,0xfa,0x51,0xc3,0x1a,0x71,0x00,0x00,0x4c,0xd1,0x1f,0xa5,0x68,0x75,0xa4,0x4a,0xa3,0x02,0xd4,0xb9,0x3f,0x17,0xed,0x00};
    auto la = buildLutCurve(parseItuT35(sA, sizeof(sA)), 500.0);
    auto lb = buildLutCurve(parseItuT35(sB, sizeof(sB)), 500.0);
    printf("LUT_500 sceneA: 50=%.2f 200=%.2f 600=%.2f 1000=%.2f\n", sampleLut(la,50), sampleLut(la,200), sampleLut(la,600), sampleLut(la,1000));
    printf("LUT_500 sceneB: 50=%.2f 200=%.2f 600=%.2f 1000=%.2f\n", sampleLut(lb,50), sampleLut(lb,200), sampleLut(lb,600), sampleLut(lb,1000));
    // Verify 420 / 500 max ratio ~ 0.84 -> matches sRGB ~0.92 vs ~0.75!
    printf("MAX_RATIO_A=%.4f MAX_RATIO_B=%.4f\n", sampleLut(la,1000)/500.0, sampleLut(lb,1000)/500.0);
    printf("ST2094_40_ASAN_UBSAN_FUZZ_PASS\n");
    return 0;
}
CPP
g++ -std=c++20 -O2 -Wall -Wextra -Werror -fsanitize=address,undefined -I"$HDR_DIR" /tmp/fuzz_st2094.cpp -o /tmp/fuzz_st2094
/tmp/fuzz_st2094
rm -f /tmp/fuzz_st2094 /tmp/fuzz_st2094.cpp
