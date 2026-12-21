#!/usr/bin/env python3
"""Apply (or --reverse) minimal open-source SMPTE ST 2094-40 dynamic tone mapping in frameworks/native."""
import shutil
import sys
from pathlib import Path

W = Path('/var/tmp/role47-01a293b9/ubuntu/work')
ST2094_HDR_SRC = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else None
BACKUP_DIR = Path('/tmp/hdr10p_sys_orig_37487d7c')

FILES = [
    'frameworks/native/libs/tonemap/include/tonemap/tonemap.h',
    'frameworks/native/libs/tonemap/tonemap.cpp',
    'frameworks/native/libs/tonemap/tests/tonemap_test.cpp',
    'frameworks/native/libs/shaders/include/shaders/shaders.h',
    'frameworks/native/libs/shaders/shaders.cpp',
    'frameworks/native/libs/renderengine/include/renderengine/LayerSettings.h',
    'frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.h',
    'frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.cpp',
    'frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp',
    'frameworks/native/services/surfaceflinger/LayerFE.cpp',
    'frameworks/native/services/surfaceflinger/CompositionEngine/src/ClientCompositionRequestCache.cpp',
]
NEW_HEADER = 'frameworks/native/libs/tonemap/include/tonemap/st2094_40.h'

def replace_once(path: Path, old: str, new: str):
    txt = path.read_text(encoding='utf8')
    cnt = txt.count(old)
    assert cnt == 1, f'{path}: expected 1 match, got {cnt} for:\n{old[:120]}'
    path.write_text(txt.replace(old, new, 1), encoding='utf8')

def backup():
    if BACKUP_DIR.exists():
        shutil.rmtree(BACKUP_DIR)
    for rel in FILES:
        dst = BACKUP_DIR / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(W / rel, dst)

def restore():
    assert BACKUP_DIR.exists(), 'no backup dir'
    for rel in FILES:
        shutil.copy2(BACKUP_DIR / rel, W / rel)
    nh = W / NEW_HEADER
    if nh.exists():
        nh.unlink()
    print('HDR10P_SYS_RESTORED=1')

def apply():
    assert ST2094_HDR_SRC and ST2094_HDR_SRC.exists(), 'missing st2094_40.h src'
    backup()
    hdr_bytes = ST2094_HDR_SRC.read_bytes().replace(b'\r\n', b'\n')
    (W / NEW_HEADER).write_bytes(hdr_bytes)

    # 1. tonemap.h: trailing defaulted ST 2094-40 payload pointer/size (ABI-safe for existing aggregate/default callers)
    replace_once(
        W / 'frameworks/native/libs/tonemap/include/tonemap/tonemap.h',
        '    aidl::android::hardware::graphics::composer3::RenderIntent renderIntent =\n'
        '            aidl::android::hardware::graphics::composer3::RenderIntent::TONE_MAP_COLORIMETRIC;\n'
        '};',
        '    aidl::android::hardware::graphics::composer3::RenderIntent renderIntent =\n'
        '            aidl::android::hardware::graphics::composer3::RenderIntent::TONE_MAP_COLORIMETRIC;\n'
        '\n'
        '    // Optional SMPTE ST 2094-40 (HDR10+) user_data_registered_itu_t_t35 payload starting at 0xB5.\n'
        '    // Used when buffer metadata is unavailable (e.g. minigbm). Null/empty falls back to static.\n'
        '    const uint8_t* hdr10PlusData = nullptr;\n'
        '    size_t hdr10PlusSize = 0;\n'
        '};',
    )

    # 2. tonemap.cpp: integrate st2094_40.h cleanly in ToneMapper13 (GPU SkSL + CPU parity + seamless fallback)
    replace_once(
        W / 'frameworks/native/libs/tonemap/tonemap.cpp',
        '#include <tonemap/tonemap.h>\n',
        '#include <tonemap/st2094_40.h>\n#include <tonemap/tonemap.h>\n',
    )
    replace_once(
        W / 'frameworks/native/libs/tonemap/tonemap.cpp',
        '                uniform float in_libtonemap_hlgGamma;\n            )");',
        '                uniform float in_libtonemap_hlgGamma;\n'
        '                uniform float in_libtonemap_hdr10pEnabled;\n'
        '                uniform float in_libtonemap_hdr10pPeakPQ;\n'
        '                uniform float in_libtonemap_hdr10pLut[33];\n            )");',
    )
    replace_once(
        W / 'frameworks/native/libs/tonemap/tonemap.cpp',
        '                                float libtonemap_ToneMapTargetNits(float maxRGB) {\n'
        '                                    float maxInLumi = in_libtonemap_inputMaxLuminance;\n'
        '                                    float maxOutLumi = in_libtonemap_displayMaxLuminance;\n'
        '\n'
        '                                    float nits = maxRGB;\n',
        '                                float libtonemap_SampleHdr10pLut(float u) {\n'
        '                                    float pos = clamp(u, 0.0, 1.0) * 32.0;\n'
        '                                    float idx = floor(pos);\n'
        '                                    float frac = pos - idx;\n'
        '                                    float v0 = 0.0;\n'
        '                                    float v1 = 0.0;\n'
        '                                    for (int i = 0; i < 33; ++i) {\n'
        '                                        float fi = float(i);\n'
        '                                        if (fi == idx) v0 = in_libtonemap_hdr10pLut[i];\n'
        '                                        if (fi == idx + 1.0) v1 = in_libtonemap_hdr10pLut[i];\n'
        '                                    }\n'
        '                                    if (idx >= 32.0) v1 = v0;\n'
        '                                    return mix(v0, v1, frac);\n'
        '                                }\n'
        '\n'
        '                                float libtonemap_ToneMapTargetNits(float maxRGB) {\n'
        '                                    if (in_libtonemap_hdr10pEnabled > 0.5 &&\n'
        '                                        in_libtonemap_hdr10pPeakPQ > 0.0) {\n'
        '                                        float pq = libtonemap_OETFTone(max(maxRGB, 0.0));\n'
        '                                        return libtonemap_SampleHdr10pLut(\n'
        '                                                pq / in_libtonemap_hdr10pPeakPQ);\n'
        '                                    }\n'
        '                                    float maxInLumi = in_libtonemap_inputMaxLuminance;\n'
        '                                    float maxOutLumi = in_libtonemap_displayMaxLuminance;\n'
        '\n'
        '                                    float nits = maxRGB;\n',
    )
    replace_once(
        W / 'frameworks/native/libs/tonemap/tonemap.cpp',
        '        uniforms.reserve(3);\n'
        '        uniforms.push_back({.name = "in_libtonemap_displayMaxLuminance",\n'
        '                            .value = buildUniformValue<float>(metadata.displayMaxLuminance)});\n'
        '        uniforms.push_back({.name = "in_libtonemap_inputMaxLuminance",\n'
        '                            .value = buildUniformValue<float>(kContentMaxLuminance)});\n'
        '        uniforms.push_back({.name = "in_libtonemap_hlgGamma",\n'
        '                            .value = buildUniformValue<float>(\n'
        '                                    computeHlgGamma(metadata.currentDisplayLuminance))});\n'
        '        return uniforms;',
        '        uniforms.reserve(6);\n'
        '        uniforms.push_back({.name = "in_libtonemap_displayMaxLuminance",\n'
        '                            .value = buildUniformValue<float>(metadata.displayMaxLuminance)});\n'
        '        uniforms.push_back({.name = "in_libtonemap_inputMaxLuminance",\n'
        '                            .value = buildUniformValue<float>(kContentMaxLuminance)});\n'
        '        uniforms.push_back({.name = "in_libtonemap_hlgGamma",\n'
        '                            .value = buildUniformValue<float>(\n'
        '                                    computeHlgGamma(metadata.currentDisplayLuminance))});\n'
        '        const auto parsed =\n'
        '                st2094_40::parseItuT35(metadata.hdr10PlusData, metadata.hdr10PlusSize);\n'
        '        const auto lut = st2094_40::buildLutCurve(parsed, metadata.displayMaxLuminance);\n'
        '        uniforms.push_back({.name = "in_libtonemap_hdr10pEnabled",\n'
        '                            .value = buildUniformValue<float>(lut.valid ? 1.0f : 0.0f)});\n'
        '        uniforms.push_back({.name = "in_libtonemap_hdr10pPeakPQ",\n'
        '                            .value = buildUniformValue<float>(lut.valid ? lut.sourcePeakPQ : 1.0f)});\n'
        '        std::vector<uint8_t> lutBytes(sizeof(lut.nits));\n'
        '        std::memcpy(lutBytes.data(), lut.nits.data(), sizeof(lut.nits));\n'
        '        uniforms.push_back({.name = "in_libtonemap_hdr10pLut", .value = std::move(lutBytes)});\n'
        '        return uniforms;',
    )
    replace_once(
        W / 'frameworks/native/libs/tonemap/tonemap.cpp',
        '        const double hlgGamma = computeHlgGamma(metadata.currentDisplayLuminance);\n\n'
        '        for (const auto [linearRGB, _] : colors) {',
        '        const double hlgGamma = computeHlgGamma(metadata.currentDisplayLuminance);\n'
        '        const auto hdr10pParsed =\n'
        '                st2094_40::parseItuT35(metadata.hdr10PlusData, metadata.hdr10PlusSize);\n'
        '        const auto hdr10pLut = st2094_40::buildLutCurve(hdr10pParsed, maxOutLumi);\n\n'
        '        for (const auto [linearRGB, _] : colors) {',
    )
    replace_once(
        W / 'frameworks/native/libs/tonemap/tonemap.cpp',
        '                        default:\n'
        '                            targetNits = maxRGB;\n'
        '                            if (targetNits < x1) {',
        '                        default:\n'
        '                            if (hdr10pLut.valid) {\n'
        '                                targetNits = st2094_40::sampleLut(hdr10pLut, maxRGB);\n'
        '                                break;\n'
        '                            }\n'
        '                            targetNits = maxRGB;\n'
        '                            if (targetNits < x1) {',
    )

    # 3. shaders.h & shaders.cpp: forward optional ST 2094-40 bytes into tonemap::Metadata
    replace_once(
        W / 'frameworks/native/libs/shaders/include/shaders/shaders.h',
        '        aidl::android::hardware::graphics::composer3::RenderIntent renderIntent =\n'
        '                aidl::android::hardware::graphics::composer3::RenderIntent::TONE_MAP_COLORIMETRIC);',
        '        aidl::android::hardware::graphics::composer3::RenderIntent renderIntent =\n'
        '                aidl::android::hardware::graphics::composer3::RenderIntent::TONE_MAP_COLORIMETRIC,\n'
        '        const uint8_t* hdr10PlusData = nullptr, size_t hdr10PlusSize = 0);',
    )
    replace_once(
        W / 'frameworks/native/libs/shaders/shaders.cpp',
        '        aidl::android::hardware::graphics::composer3::RenderIntent renderIntent) {',
        '        aidl::android::hardware::graphics::composer3::RenderIntent renderIntent,\n'
        '        const uint8_t* hdr10PlusData, size_t hdr10PlusSize) {',
    )
    replace_once(
        W / 'frameworks/native/libs/shaders/shaders.cpp',
        '                               .buffer = buffer,\n'
        '                               .renderIntent = renderIntent};',
        '                               .buffer = buffer,\n'
        '                               .renderIntent = renderIntent,\n'
        '                               .hdr10PlusData = hdr10PlusData,\n'
        '                               .hdr10PlusSize = hdr10PlusSize};',
    )

    # 4. LayerSettings.h: carry hdr10Plus bytes on renderengine::Buffer
    replace_once(
        W / 'frameworks/native/libs/renderengine/include/renderengine/LayerSettings.h',
        '    float maxLuminanceNits = 0.0;\n};',
        '    float maxLuminanceNits = 0.0;\n'
        '\n'
        '    // Optional SMPTE ST 2094-40 (HDR10+) payload delivered via HdrMetadata.\n'
        '    std::vector<uint8_t> hdr10Plus;\n};',
    )
    replace_once(
        W / 'frameworks/native/libs/renderengine/include/renderengine/LayerSettings.h',
        '            lhs.isOpaque == rhs.isOpaque && lhs.maxLuminanceNits == rhs.maxLuminanceNits;',
        '            lhs.isOpaque == rhs.isOpaque && lhs.maxLuminanceNits == rhs.maxLuminanceNits &&\n'
        '            lhs.hdr10Plus == rhs.hdr10Plus;',
    )

    # 5. RuntimeEffectManager.h & .cpp
    replace_once(
        W / 'frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.h',
        '            ftl::Flags<ColorSpaceOptions> options = ColorSpaceOptions::None);',
        '            ftl::Flags<ColorSpaceOptions> options = ColorSpaceOptions::None,\n'
        '            const uint8_t* hdr10PlusData = nullptr, size_t hdr10PlusSize = 0);',
    )
    replace_once(
        W / 'frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.cpp',
        '        ftl::Flags<ColorSpaceOptions> options) {',
        '        ftl::Flags<ColorSpaceOptions> options, const uint8_t* hdr10PlusData,\n'
        '        size_t hdr10PlusSize) {',
    )
    replace_once(
        W / 'frameworks/native/libs/renderengine/skia/filters/RuntimeEffectManager.cpp',
        '                                               currentDisplayLuminanceNits, maxLuminance, buffer,\n'
        '                                               renderIntent);',
        '                                               currentDisplayLuminanceNits, maxLuminance, buffer,\n'
        '                                               renderIntent, hdr10PlusData, hdr10PlusSize);',
    )

    # 6. SkiaRenderEngine.cpp: forward hdr10Plus when neither LUT nor AGTM overrides it
    replace_once(
        W / 'frameworks/native/libs/renderengine/skia/SkiaRenderEngine.cpp',
        '        shader = RuntimeEffectManager::createLinearEffectShader(shader, effect, runtimeEffect,\n'
        '                                                                std::move(colorTransform),\n'
        '                                                                parameters.display.maxLuminance,\n'
        '                                                                parameters.display\n'
        '                                                                        .currentLuminanceNits,\n'
        '                                                                parameters.layer.source.buffer\n'
        '                                                                        .maxLuminanceNits,\n'
        '                                                                hardwareBuffer,\n'
        '                                                                parameters.display.renderIntent,\n'
        '                                                                parameters.colorSpaceOptions);',
        '        const auto& hdr10Plus = parameters.layer.source.buffer.hdr10Plus;\n'
        '        const bool useHdr10Plus = !usedAgtm && !(graphicBuffer && parameters.layer.luts) &&\n'
        '                !hdr10Plus.empty();\n'
        '        shader = RuntimeEffectManager::createLinearEffectShader(\n'
        '                shader, effect, runtimeEffect, std::move(colorTransform),\n'
        '                parameters.display.maxLuminance, parameters.display.currentLuminanceNits,\n'
        '                parameters.layer.source.buffer.maxLuminanceNits, hardwareBuffer,\n'
        '                parameters.display.renderIntent, parameters.colorSpaceOptions,\n'
        '                useHdr10Plus ? hdr10Plus.data() : nullptr,\n'
        '                useHdr10Plus ? hdr10Plus.size() : 0);',
    )

    # 7. LayerFE.cpp: copy HdrMetadata::HDR10PLUS bytes into LayerSettings
    replace_once(
        W / 'frameworks/native/services/surfaceflinger/LayerFE.cpp',
        '    layerSettings.source.buffer.maxLuminanceNits = maxLuminance;\n',
        '    layerSettings.source.buffer.maxLuminanceNits = maxLuminance;\n'
        '    if ((mSnapshot->hdrMetadata.validTypes & HdrMetadata::HDR10PLUS) &&\n'
        '        !mSnapshot->hdrMetadata.hdr10plus.empty()) {\n'
        '        layerSettings.source.buffer.hdr10Plus = mSnapshot->hdrMetadata.hdr10plus;\n'
        '    }\n',
    )

    # 8. ClientCompositionRequestCache.cpp: invalidate cached composition on HDR10+ metadata change
    replace_once(
        W / 'frameworks/native/services/surfaceflinger/CompositionEngine/src/ClientCompositionRequestCache.cpp',
        '            lhs.isOpaque == rhs.isOpaque && lhs.maxLuminanceNits == rhs.maxLuminanceNits;',
        '            lhs.isOpaque == rhs.isOpaque && lhs.maxLuminanceNits == rhs.maxLuminanceNits &&\n'
        '            lhs.hdr10Plus == rhs.hdr10Plus;',
    )

    # 9. tonemap_test.cpp: verify dynamic curve differentiation, corrupt fallback, and SDR/HLG parity
    replace_once(
        W / 'frameworks/native/libs/tonemap/tests/tonemap_test.cpp',
        '    EXPECT_THAT(shader, HasSubstr("float libtonemap_LookupTonemapGain(vec3 linearRGB, vec3 xyz)"));\n'
        '}\n\n'
        '} // namespace android',
        '    EXPECT_THAT(shader, HasSubstr("float libtonemap_LookupTonemapGain(vec3 linearRGB, vec3 xyz)"));\n'
        '}\n\n'
        'namespace {\n'
        'std::vector<uint8_t> makeSt2094_40(uint8_t appVer, uint32_t targetNits, uint32_t maxNits,\n'
        '                                   uint32_t kx, uint32_t ky,\n'
        '                                   const std::vector<uint32_t>& anchors) {\n'
        '    std::vector<uint8_t> bits;\n'
        '    auto push = [&](int n, uint32_t v) {\n'
        '        for (int i = n - 1; i >= 0; --i) bits.push_back((v >> i) & 1u);\n'
        '    };\n'
        '    push(8, 0xB5); push(16, 0x003C); push(16, 0x0001); push(8, 0x04);\n'
        '    push(8, appVer); push(2, 1); push(27, targetNits); push(1, 0);\n'
        '    for (int i = 0; i < 3; ++i) push(17, maxNits * 10);\n'
        '    push(17, (maxNits / 4) * 10); push(4, 0); push(10, 0); push(1, 0);\n'
        '    push(1, 1); push(12, kx); push(12, ky);\n'
        '    push(4, static_cast<uint32_t>(anchors.size()));\n'
        '    for (uint32_t a : anchors) push(10, a);\n'
        '    push(1, 0);\n'
        '    while (bits.size() % 8 != 0) bits.push_back(0);\n'
        '    std::vector<uint8_t> out(bits.size() / 8, 0);\n'
        '    for (size_t i = 0; i < bits.size(); ++i) out[i >> 3] |= (bits[i] << (7 - (i & 7)));\n'
        '    return out;\n'
        '}\n'
        '} // namespace\n\n'
        'TEST_F(TonemapTest, hdr10Plus_dynamicScenesDifferAndInvalidFallsBackToStatic) {\n'
        '    using DS = aidl::android::hardware::graphics::common::Dataspace;\n'
        '    const auto sceneA = makeSt2094_40(1, 420, 800, 1433, 2100,\n'
        '                                      {600, 700, 790, 860, 915, 955, 980, 998, 1015});\n'
        '    const auto sceneB = makeSt2094_40(1, 420, 4000, 820, 1150,\n'
        '                                      {360, 470, 580, 680, 770, 850, 915, 965, 1005});\n'
        '    const auto badVer = makeSt2094_40(2, 420, 800, 1433, 2100, {600, 800});\n'
        '    const std::vector<tonemap::Color> px = {\n'
        '            {.linearRGB = {50.f, 50.f, 50.f}, .xyz = {50.f, 50.f, 50.f}},\n'
        '            {.linearRGB = {200.f, 200.f, 200.f}, .xyz = {200.f, 200.f, 200.f}},\n'
        '            {.linearRGB = {600.f, 600.f, 600.f}, .xyz = {600.f, 600.f, 600.f}}};\n'
        '    auto* tm = tonemap::getToneMapper();\n'
        '    tonemap::Metadata mStatic{.displayMaxLuminance = 420.f, .currentDisplayLuminance = 256.f};\n'
        '    tonemap::Metadata mA = mStatic;\n'
        '    mA.hdr10PlusData = sceneA.data(); mA.hdr10PlusSize = sceneA.size();\n'
        '    tonemap::Metadata mB = mStatic;\n'
        '    mB.hdr10PlusData = sceneB.data(); mB.hdr10PlusSize = sceneB.size();\n'
        '    tonemap::Metadata mBad = mStatic;\n'
        '    mBad.hdr10PlusData = badVer.data(); mBad.hdr10PlusSize = badVer.size();\n'
        '    const auto gStatic = tm->lookupTonemapGain(DS::BT2020_ITU_PQ, DS::DISPLAY_P3, px, mStatic);\n'
        '    const auto gA = tm->lookupTonemapGain(DS::BT2020_ITU_PQ, DS::DISPLAY_P3, px, mA);\n'
        '    const auto gB = tm->lookupTonemapGain(DS::BT2020_ITU_PQ, DS::DISPLAY_P3, px, mB);\n'
        '    const auto gBad = tm->lookupTonemapGain(DS::BT2020_ITU_PQ, DS::DISPLAY_P3, px, mBad);\n'
        '    for (size_t i = 0; i < px.size(); ++i) {\n'
        '        EXPECT_GT(std::abs(gA[i] - gB[i]), 0.05);\n'
        '        EXPECT_DOUBLE_EQ(gBad[i], gStatic[i]);\n'
        '    }\n'
        '    // Truncated / zero-length fallback\n'
        '    tonemap::Metadata mTrunc = mStatic;\n'
        '    mTrunc.hdr10PlusData = sceneA.data(); mTrunc.hdr10PlusSize = 10;\n'
        '    EXPECT_EQ(tm->lookupTonemapGain(DS::BT2020_ITU_PQ, DS::DISPLAY_P3, px, mTrunc), gStatic);\n'
        '    // SDR & HLG unaffected by ST 2094-40 payload\n'
        '    EXPECT_EQ(tm->lookupTonemapGain(DS::SRGB, DS::DISPLAY_P3, px, mA),\n'
        '              tm->lookupTonemapGain(DS::SRGB, DS::DISPLAY_P3, px, mStatic));\n'
        '    EXPECT_EQ(tm->lookupTonemapGain(DS::BT2020_ITU_HLG, DS::DISPLAY_P3, px, mA),\n'
        '              tm->lookupTonemapGain(DS::BT2020_ITU_HLG, DS::DISPLAY_P3, px, mStatic));\n'
        '}\n\n'
        '} // namespace android',
    )

    print('HDR10P_SYS_PATCHED=1')

if __name__ == '__main__':
    if '--reverse' in sys.argv:
        restore()
    else:
        apply()
