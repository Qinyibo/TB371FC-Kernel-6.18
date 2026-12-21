"""Apply or reverse minimal native HDR10+ (SMPTE ST 2094-40) support in external/v4l2_codec2."""
import sys
from pathlib import Path

REV = '--reverse' in sys.argv

def swap_once(path: Path, a: str, b: str):
    old, new = (b, a) if REV else (a, b)
    txt = path.read_text(encoding='utf8')
    cnt = txt.count(old)
    assert cnt == 1, f'{path} (rev={REV}): expected 1 match, got {cnt} for:\n{old[:160]}'
    path.write_text(txt.replace(old, new, 1), encoding='utf8')

# 1. DecodeInterface.h
p_ih = Path('/work/external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeInterface.h')
swap_once(
    p_ih,
    '    static C2R HdrStaticSetter(bool, C2P<C2StreamHdrStaticMetadataInfo::output>& info);\n',
    '    static C2R HdrStaticSetter(bool, C2P<C2StreamHdrStaticMetadataInfo::output>& info);\n'
    '    static C2R HdrDynamicSetter(bool, C2P<C2StreamHdrDynamicMetadataInfo::output>& info);\n',
)
swap_once(
    p_ih,
    '    std::shared_ptr<C2StreamHdrStaticMetadataInfo::output> mHdrStatic;\n',
    '    std::shared_ptr<C2StreamHdrStaticMetadataInfo::output> mHdrStatic;\n'
    '    std::shared_ptr<C2StreamHdrDynamicMetadataInfo::output> mHdrDynamic;\n',
)

# 2. DecodeInterface.cpp
p_ic = Path('/work/external/v4l2_codec2/components/DecodeInterface.cpp')
swap_once(
    p_ic,
    '// static\n'
    'C2R DecodeInterface::HdrStaticSetter(bool, C2P<C2StreamHdrStaticMetadataInfo::output>& info) {\n'
    '    const auto& volume = info.v.mastering;\n'
    '    if (volume.minLuminance > volume.maxLuminance) {\n'
    '        return C2R(C2SettingResultBuilder::BadValue(info.F(volume.minLuminance)));\n'
    '    }\n'
    '    return C2R::Ok();\n'
    '}\n',
    '// static\n'
    'C2R DecodeInterface::HdrStaticSetter(bool, C2P<C2StreamHdrStaticMetadataInfo::output>& info) {\n'
    '    const auto& volume = info.v.mastering;\n'
    '    if (volume.minLuminance > volume.maxLuminance) {\n'
    '        return C2R(C2SettingResultBuilder::BadValue(info.F(volume.minLuminance)));\n'
    '    }\n'
    '    return C2R::Ok();\n'
    '}\n\n'
    '// static\n'
    'C2R DecodeInterface::HdrDynamicSetter(bool,\n'
    '                                      C2P<C2StreamHdrDynamicMetadataInfo::output>& info) {\n'
    '    (void)info;\n'
    '    return C2R::Ok();\n'
    '}\n',
)
swap_once(
    p_ic,
    '                    .withSetter(HdrStaticSetter)\n'
    '                    .build());\n'
    '    }\n',
    '                    .withSetter(HdrStaticSetter)\n'
    '                    .build());\n'
    '        helper->addStructDescriptors<C2HdrDynamicMetadataStruct>();\n'
    '        mHdrDynamic = C2StreamHdrDynamicMetadataInfo::output::AllocShared(\n'
    '                0u, 0u, C2Config::HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40);\n'
    '        addParameter(DefineParam(mHdrDynamic, C2_PARAMKEY_OUTPUT_HDR_DYNAMIC_INFO)\n'
    '                             .withDefault(mHdrDynamic)\n'
    '                             .withFields({\n'
    '                                     C2F(mHdrDynamic, m.type_).oneOf({\n'
    '                                             C2Config::HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40,\n'
    '                                     }),\n'
    '                                     C2F(mHdrDynamic, m.data).any(),\n'
    '                             })\n'
    '                             .withSetter(HdrDynamicSetter)\n'
    '                             .build());\n'
    '    }\n',
)

# 3. DecodeComponent.h
p_ch = Path('/work/external/v4l2_codec2/components/include/v4l2_codec2/components/DecodeComponent.h')
swap_once(
    p_ch,
    '    std::shared_ptr<C2StreamHdrStaticMetadataInfo::output> mHdrStatic;\n',
    '    std::shared_ptr<C2StreamHdrStaticMetadataInfo::output> mHdrStatic;\n'
    '    bool mSentHdrDynamic = false;\n',
)

# 4. DecodeComponent.cpp
p_cc = Path('/work/external/v4l2_codec2/components/DecodeComponent.cpp')
swap_once(
    p_cc,
    '#include <memory>\n',
    '#include <cstring>\n#include <memory>\n#include <vector>\n',
)
swap_once(
    p_cc,
    'bool readHdrSei(const uint8_t* data, size_t size, C2HdrStaticMetadataStruct* metadata) {\n'
    '    NALBitReader bits(data, size);\n'
    '    bool found = false;\n'
    '    while (bits.numBitsLeft() > 8) {\n'
    '        size_t type, bytes;\n'
    '        if (!readSeiField(bits, &type) || !readSeiField(bits, &bytes) ||\n'
    '            bytes > bits.numBitsLeft() / 8) {\n'
    '            return false;\n'
    '        }\n'
    '        if (type == 137 && bytes == 24) {  // mastering_display_colour_volume\n'
    '            C2MasteringDisplayColorVolumeStruct volume{};\n'
    '            // HEVC serializes primaries in green, blue, red order.\n'
    '            for (auto* point : {&volume.green, &volume.blue, &volume.red, &volume.white}) {\n'
    '                uint32_t x, y;\n'
    '                if (!bits.getBitsGraceful(16, &x) || !bits.getBitsGraceful(16, &y) ||\n'
    '                    x > 50000 || y > 50000) return false;\n'
    '                point->x = x / 50000.f;\n'
    '                point->y = y / 50000.f;\n'
    '            }\n'
    '            uint32_t high, low;\n'
    '            if (!bits.getBitsGraceful(32, &high) || !bits.getBitsGraceful(32, &low) ||\n'
    '                high <= low || high > 655350000 || low > 65535) return false;\n'
    '            volume.maxLuminance = high / 10000.f;\n'
    '            volume.minLuminance = low / 10000.f;\n'
    '            metadata->mastering = volume;\n'
    '            found = true;\n'
    '        } else if (type == 144 && bytes == 4) {  // content_light_level_info\n'
    '            uint32_t cll, fall;\n'
    '            if (!bits.getBitsGraceful(16, &cll) || !bits.getBitsGraceful(16, &fall)) return false;\n'
    '            metadata->maxCll = cll;\n'
    '            metadata->maxFall = fall;\n'
    '            found = true;\n'
    '        } else if (!bits.skipBits(bytes * 8)) {\n'
    '            return false;\n'
    '        }\n'
    '    }\n'
    '    return found;\n'
    '}\n',
    'bool readHdrSei(const uint8_t* data, size_t size, C2HdrStaticMetadataStruct* metadata,\n'
    '                bool* foundStatic, std::vector<uint8_t>* dynamicT35, bool* foundDynamic) {\n'
    '    NALBitReader bits(data, size);\n'
    '    *foundStatic = false;\n'
    '    *foundDynamic = false;\n'
    '    while (bits.numBitsLeft() > 8) {\n'
    '        size_t type, bytes;\n'
    '        if (!readSeiField(bits, &type) || !readSeiField(bits, &bytes) ||\n'
    '            bytes > bits.numBitsLeft() / 8) {\n'
    '            return false;\n'
    '        }\n'
    '        if (type == 137 && bytes == 24) {  // mastering_display_colour_volume\n'
    '            C2MasteringDisplayColorVolumeStruct volume{};\n'
    '            // HEVC serializes primaries in green, blue, red order.\n'
    '            for (auto* point : {&volume.green, &volume.blue, &volume.red, &volume.white}) {\n'
    '                uint32_t x, y;\n'
    '                if (!bits.getBitsGraceful(16, &x) || !bits.getBitsGraceful(16, &y) ||\n'
    '                    x > 50000 || y > 50000) return false;\n'
    '                point->x = x / 50000.f;\n'
    '                point->y = y / 50000.f;\n'
    '            }\n'
    '            uint32_t high, low;\n'
    '            if (!bits.getBitsGraceful(32, &high) || !bits.getBitsGraceful(32, &low) ||\n'
    '                high <= low || high > 655350000 || low > 65535) return false;\n'
    '            volume.maxLuminance = high / 10000.f;\n'
    '            volume.minLuminance = low / 10000.f;\n'
    '            metadata->mastering = volume;\n'
    '            *foundStatic = true;\n'
    '        } else if (type == 144 && bytes == 4) {  // content_light_level_info\n'
    '            uint32_t cll, fall;\n'
    '            if (!bits.getBitsGraceful(16, &cll) || !bits.getBitsGraceful(16, &fall)) return false;\n'
    '            metadata->maxCll = cll;\n'
    '            metadata->maxFall = fall;\n'
    '            *foundStatic = true;\n'
    '        } else if (type == 4 && bytes >= 7) {  // user_data_registered_itu_t_t35\n'
    '            std::vector<uint8_t> t35;\n'
    '            t35.reserve(bytes);\n'
    '            for (size_t i = 0; i < bytes; ++i) {\n'
    '                uint32_t v;\n'
    '                if (!bits.getBitsGraceful(8, &v)) return false;\n'
    '                t35.push_back(static_cast<uint8_t>(v));\n'
    '            }\n'
    '            // SMPTE ST 2094-40 (HDR10+): USA 0xB5, provider 0x003C, oriented 0x0001, app 0x04.\n'
    '            if (t35[0] == 0xB5 && t35[1] == 0x00 && t35[2] == 0x3C &&\n'
    '                t35[3] == 0x00 && t35[4] == 0x01 && t35[5] == 0x04) {\n'
    '                *dynamicT35 = std::move(t35);\n'
    '                *foundDynamic = true;\n'
    '            }\n'
    '        } else if (!bits.skipBits(bytes * 8)) {\n'
    '            return false;\n'
    '        }\n'
    '    }\n'
    '    return *foundStatic || *foundDynamic;\n'
    '}\n',
)
# Reset mSentHdrDynamic in stopTask and flushTask
old_r = '    mHdrStatic.reset();\n'
new_r = '    mHdrStatic.reset();\n    mSentHdrDynamic = false;\n'
src_r, dst_r = (new_r, old_r) if REV else (old_r, new_r)
txt_cc = p_cc.read_text(encoding='utf8')
assert txt_cc.count(src_r) == 2, f'expected 2 reset matches, got {txt_cc.count(src_r)}'
p_cc.write_text(txt_cc.replace(src_r, dst_r), encoding='utf8')

swap_once(
    p_cc,
    '        HEVCNalParser nal(view.data(), view.capacity());\n'
    '        C2HdrStaticMetadataStruct metadata{};\n'
    '        bool updated = false;\n'
    '        while (nal.locateNextNal()) {\n'
    '            if (nal.length() < 2) continue;\n'
    '            if (nal.type() < 32) break;  // first slice\n'
    '            if (nal.type() == HEVCNalParser::kSPSType) mHdrStatic.reset();\n'
    '            if (nal.type() != 39) continue;\n'
    '            auto parsed = metadata;\n'
    '            if (readHdrSei(nal.data() + 2, nal.length() - 2, &parsed)) {\n'
    '                metadata = parsed;\n'
    '                updated = true;\n'
    '            }\n'
    '        }\n'
    '        if (updated) {\n'
    '            mHdrStatic = std::make_shared<C2StreamHdrStaticMetadataInfo::output>(0u, metadata);\n'
    '        }\n'
    '        // Keep the metadata with its input work even when B frames are reordered.\n'
    '        if (mHdrStatic) {\n'
    '            auto info = C2Param::Copy(*mHdrStatic);\n'
    '            if (!info) {\n'
    '                reportError(C2_NO_MEMORY);\n'
    '                return;\n'
    '            }\n'
    '            auto& work = mWorksAtDecoder.at(bitstreamId);\n'
    '            work->worklets.front()->output.configUpdate.push_back(std::move(info));\n'
    '        }\n',
    '        HEVCNalParser nal(view.data(), view.capacity());\n'
    '        C2HdrStaticMetadataStruct metadata{};\n'
    '        std::vector<uint8_t> dynamicT35;\n'
    '        bool updated = false;\n'
    '        bool dynamicUpdated = false;\n'
    '        while (nal.locateNextNal()) {\n'
    '            if (nal.length() < 2) continue;\n'
    '            if (nal.type() < 32) break;  // first slice\n'
    '            if (nal.type() == HEVCNalParser::kSPSType) mHdrStatic.reset();\n'
    '            if (nal.type() != 39) continue;\n'
    '            auto parsed = metadata;\n'
    '            std::vector<uint8_t> nalT35;\n'
    '            bool foundStatic = false;\n'
    '            bool foundDynamic = false;\n'
    '            if (readHdrSei(nal.data() + 2, nal.length() - 2, &parsed, &foundStatic,\n'
    '                           &nalT35, &foundDynamic)) {\n'
    '                if (foundStatic) {\n'
    '                    metadata = parsed;\n'
    '                    updated = true;\n'
    '                }\n'
    '                if (foundDynamic) {\n'
    '                    dynamicT35 = std::move(nalT35);\n'
    '                    dynamicUpdated = true;\n'
    '                }\n'
    '            }\n'
    '        }\n'
    '        if (updated) {\n'
    '            mHdrStatic = std::make_shared<C2StreamHdrStaticMetadataInfo::output>(0u, metadata);\n'
    '        }\n'
    '        // Keep metadata with its input work even when B frames are reordered.\n'
    '        auto& work = mWorksAtDecoder.at(bitstreamId);\n'
    '        if (mHdrStatic) {\n'
    '            auto info = C2Param::Copy(*mHdrStatic);\n'
    '            if (!info) {\n'
    '                reportError(C2_NO_MEMORY);\n'
    '                return;\n'
    '            }\n'
    '            work->worklets.front()->output.configUpdate.push_back(std::move(info));\n'
    '        }\n'
    '        if (dynamicUpdated) {\n'
    '            auto dyn = C2StreamHdrDynamicMetadataInfo::output::AllocUnique(\n'
    '                    dynamicT35.size(), 0u, C2Config::HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40);\n'
    '            if (!dyn) {\n'
    '                reportError(C2_NO_MEMORY);\n'
    '                return;\n'
    '            }\n'
    '            memcpy(dyn->m.data, dynamicT35.data(), dynamicT35.size());\n'
    '            work->worklets.front()->output.configUpdate.push_back(std::move(dyn));\n'
    '            mSentHdrDynamic = true;\n'
    '        } else if (mSentHdrDynamic) {\n'
    '            // Clear sticky dynamic metadata when a subsequent frame carries no ST 2094-40 SEI.\n'
    '            auto clear = C2StreamHdrDynamicMetadataInfo::output::AllocUnique(\n'
    '                    0u, 0u, C2Config::HDR_DYNAMIC_METADATA_TYPE_SMPTE_2094_40);\n'
    '            if (!clear) {\n'
    '                reportError(C2_NO_MEMORY);\n'
    '                return;\n'
    '            }\n'
    '            work->worklets.front()->output.configUpdate.push_back(std::move(clear));\n'
    '            mSentHdrDynamic = false;\n'
    '        }\n',
)
swap_once(
    p_cc,
    '    for (const auto& update : work->worklets.front()->output.configUpdate) {\n'
    '        if (auto* hdr = C2StreamHdrStaticMetadataInfo::output::From(update.get())) {\n'
    '            buffer->setInfo(std::make_shared<C2StreamHdrStaticMetadataInfo::output>(*hdr));\n'
    '        }\n'
    '    }\n',
    '    for (const auto& update : work->worklets.front()->output.configUpdate) {\n'
    '        if (auto* hdr = C2StreamHdrStaticMetadataInfo::output::From(update.get())) {\n'
    '            buffer->setInfo(std::make_shared<C2StreamHdrStaticMetadataInfo::output>(*hdr));\n'
    '        } else if (auto* dyn = C2StreamHdrDynamicMetadataInfo::output::From(update.get())) {\n'
    '            if (dyn->flexCount() > 0) {\n'
    '                auto copy = C2StreamHdrDynamicMetadataInfo::output::AllocShared(\n'
    '                        dyn->flexCount(), 0u, dyn->m.type_);\n'
    '                if (copy) {\n'
    '                    memcpy(copy->m.data, dyn->m.data, dyn->flexCount());\n'
    '                    buffer->setInfo(std::move(copy));\n'
    '                }\n'
    '            }\n'
    '        }\n'
    '    }\n',
)
print('PATCH_V06_REVERSED_OK' if REV else 'PATCH_V06_APPLIED_OK')
