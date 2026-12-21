"""Add native c2.v4l2.hevc.encoder (8-bit Main) + #20 safe teardown to external/v4l2_codec2."""
from pathlib import Path

V4 = Path("/work/external/v4l2_codec2")

def rep(rel, old, new):
    p = V4 / rel
    txt = p.read_text(encoding="utf-8")
    assert txt.count(old) == 1, f"{rel}: anchor count {txt.count(old)} for:\n{old[:120]}"
    p.write_text(txt.replace(old, new, 1), encoding="utf-8")

# 1. HEVCNalParser.h: add kVPSType (32) and kPPSType (34)
rep("common/include/v4l2_codec2/common/HEVCNalParser.h",
    "    static constexpr uint8_t kIDRType = 19;  //IDR_W_RADL\n    static constexpr uint8_t kSPSType = 33;",
    "    static constexpr uint8_t kIDRType = 19;  //IDR_W_RADL\n    static constexpr uint8_t kIDRNLPType = 20;  //IDR_N_LP\n    static constexpr uint8_t kVPSType = 32;\n    static constexpr uint8_t kSPSType = 33;\n    static constexpr uint8_t kPPSType = 34;")

# 2. EncodeHelpers.h: declare HEVC helpers
rep("common/include/v4l2_codec2/common/EncodeHelpers.h",
    "uint8_t c2LevelToV4L2Level(C2Config::level_t level);",
    "uint8_t c2LevelToV4L2Level(C2Config::level_t level);\n"
    "bool isHEVCProfile(C2Config::profile_t profile);\n"
    "uint8_t c2LevelToV4L2HEVCLevel(C2Config::level_t level);\n"
    "bool extractHEVCVPSSPSPPS(const uint8_t* data, size_t length, std::vector<uint8_t>* vps,\n"
    "                          std::vector<uint8_t>* sps, std::vector<uint8_t>* pps);\n"
    "bool extractHEVCCSDInfo(std::unique_ptr<C2StreamInitDataInfo::output>* const csd,\n"
    "                        const uint8_t* data, size_t length);\n"
    "size_t prependVPSSPSPPSToIDR(const uint8_t* src, size_t srcSize, uint8_t* dst, size_t dstSize,\n"
    "                             std::vector<uint8_t>* vps, std::vector<uint8_t>* sps,\n"
    "                             std::vector<uint8_t>* pps);")

# 3. EncodeHelpers.cpp: implement HEVC helpers reusing HEVCNalParser
rep("common/EncodeHelpers.cpp",
    "#include <v4l2_codec2/common/H264NalParser.h>",
    "#include <v4l2_codec2/common/H264NalParser.h>\n#include <v4l2_codec2/common/HEVCNalParser.h>")

rep("common/EncodeHelpers.cpp",
    "}  // namespace android",
    """bool isHEVCProfile(C2Config::profile_t profile) {
    return profile >= C2Config::PROFILE_HEVC_MAIN &&
           profile <= C2Config::PROFILE_HEVC_3D_MAIN;
}

uint8_t c2LevelToV4L2HEVCLevel(C2Config::level_t level) {
    switch (level) {
    case C2Config::LEVEL_HEVC_MAIN_1:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_1;
    case C2Config::LEVEL_HEVC_MAIN_2:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_2;
    case C2Config::LEVEL_HEVC_MAIN_2_1:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_2_1;
    case C2Config::LEVEL_HEVC_MAIN_3:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_3;
    case C2Config::LEVEL_HEVC_MAIN_3_1:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_3_1;
    case C2Config::LEVEL_HEVC_MAIN_4:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_4;
    case C2Config::LEVEL_HEVC_MAIN_4_1:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_4_1;
    case C2Config::LEVEL_HEVC_MAIN_5:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_5;
    case C2Config::LEVEL_HEVC_MAIN_5_1:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_5_1;
    case C2Config::LEVEL_HEVC_MAIN_5_2:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_5_2;
    case C2Config::LEVEL_HEVC_MAIN_6:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_6;
    default:
        return V4L2_MPEG_VIDEO_HEVC_LEVEL_4_1;
    }
}

bool extractHEVCVPSSPSPPS(const uint8_t* data, size_t length, std::vector<uint8_t>* vps,
                          std::vector<uint8_t>* sps, std::vector<uint8_t>* pps) {
    bool foundVPS = false, foundSPS = false, foundPPS = false;
    HEVCNalParser parser(data, length);
    while (!(foundVPS && foundSPS && foundPPS) && parser.locateNextNal()) {
        switch (parser.type()) {
        case HEVCNalParser::kVPSType:
            vps->assign(parser.data(), parser.data() + parser.length());
            foundVPS = true;
            break;
        case HEVCNalParser::kSPSType:
            sps->assign(parser.data(), parser.data() + parser.length());
            foundSPS = true;
            break;
        case HEVCNalParser::kPPSType:
            pps->assign(parser.data(), parser.data() + parser.length());
            foundPPS = true;
            break;
        }
    }
    return foundVPS && foundSPS && foundPPS;
}

bool extractHEVCCSDInfo(std::unique_ptr<C2StreamInitDataInfo::output>* const csd,
                        const uint8_t* data, size_t length) {
    csd->reset();
    std::vector<uint8_t> vps, sps, pps;
    if (!extractHEVCVPSSPSPPS(data, length, &vps, &sps, &pps)) {
        return false;
    }
    size_t len = vps.size() + sps.size() + pps.size() + (3u * kH264StartCodeSize);
    *csd = C2StreamInitDataInfo::output::AllocUnique(len, 0u);
    uint8_t* dst = (*csd)->m.value;
    return copyNALUPrependingStartCode(vps.data(), vps.size(), &dst, &len) &&
           copyNALUPrependingStartCode(sps.data(), sps.size(), &dst, &len) &&
           copyNALUPrependingStartCode(pps.data(), pps.size(), &dst, &len);
}

size_t prependVPSSPSPPSToIDR(const uint8_t* src, size_t srcSize, uint8_t* dst, size_t dstSize,
                             std::vector<uint8_t>* vps, std::vector<uint8_t>* sps,
                             std::vector<uint8_t>* pps) {
    bool foundParams = false;
    size_t rem = dstSize;
    HEVCNalParser parser(src, srcSize);
    while (parser.locateNextNal()) {
        switch (parser.type()) {
        case HEVCNalParser::kVPSType:
            vps->assign(parser.data(), parser.data() + parser.length());
            foundParams = true;
            break;
        case HEVCNalParser::kSPSType:
            sps->assign(parser.data(), parser.data() + parser.length());
            foundParams = true;
            break;
        case HEVCNalParser::kPPSType:
            pps->assign(parser.data(), parser.data() + parser.length());
            foundParams = true;
            break;
        case HEVCNalParser::kIDRType:
        case HEVCNalParser::kIDRNLPType:
            if (foundParams) break;
            if (vps->empty() || sps->empty() || pps->empty()) return 0;
            if (!copyNALUPrependingStartCode(vps->data(), vps->size(), &dst, &rem) ||
                !copyNALUPrependingStartCode(sps->data(), sps->size(), &dst, &rem) ||
                !copyNALUPrependingStartCode(pps->data(), pps->size(), &dst, &rem)) {
                return 0;
            }
            break;
        }
        if (!copyNALUPrependingStartCode(parser.data(), parser.length(), &dst, &rem)) {
            return 0;
        }
    }
    return dstSize - rem;
}

}  // namespace android""")

# 4. EncodeInterface.h & .cpp: add HEVCProfileLevelSetter & VideoCodec::HEVC branch
rep("components/include/v4l2_codec2/components/EncodeInterface.h",
    "    static C2R VP9ProfileLevelSetter(",
    "    static C2R HEVCProfileLevelSetter(bool mayBlock,\n"
    "                                      C2P<C2StreamProfileLevelInfo::output>& info,\n"
    "                                      const C2P<C2StreamPictureSizeInfo::input>& videoSize,\n"
    "                                      const C2P<C2StreamFrameRateInfo::output>& frameRate,\n"
    "                                      const C2P<C2StreamBitrateInfo::output>& bitrate);\n"
    "    static C2R VP9ProfileLevelSetter(")

rep("components/EncodeInterface.cpp",
    "C2R EncodeInterface::VP9ProfileLevelSetter(",
    """C2R EncodeInterface::HEVCProfileLevelSetter(bool /*mayBlock*/,
                                            C2P<C2StreamProfileLevelInfo::output>& info,
                                            const C2P<C2StreamPictureSizeInfo::input>& videoSize,
                                            const C2P<C2StreamFrameRateInfo::output>& frameRate,
                                            const C2P<C2StreamBitrateInfo::output>& /*bitrate*/) {
    if (!info.F(info.v.profile).supportsAtAll(info.v.profile)) {
        info.set().profile = C2Config::PROFILE_HEVC_MAIN;
    }
    const uint64_t luma = static_cast<uint64_t>(videoSize.v.width) * videoSize.v.height;
    const C2Config::level_t minLevel =
            (luma > 2228224u) ? (frameRate.v.value > 30.0f ? C2Config::LEVEL_HEVC_MAIN_5_1
                                                           : C2Config::LEVEL_HEVC_MAIN_5)
                              : (luma > 983040u ? C2Config::LEVEL_HEVC_MAIN_4_1
                                                : C2Config::LEVEL_HEVC_MAIN_3_1);
    if (!info.F(info.v.level).supportsAtAll(info.v.level) || info.v.level < minLevel) {
        if (info.F(info.v.level).supportsAtAll(minLevel)) {
            info.set().level = minLevel;
        }
    }
    return C2R::Ok();
}

C2R EncodeInterface::VP9ProfileLevelSetter(""")

rep("components/EncodeInterface.cpp",
    """    } else {
        ALOGE("Unsupported component name: %s", name.c_str());""",
    """    } else if (caps.codec == VideoCodec::HEVC) {
        outputMime = MEDIA_MIMETYPE_VIDEO_HEVC;
        // /dev/video1 exposes 8-bit NV12 input only; advertise Main 8-bit honestly.
        std::vector<unsigned int> hevcProfiles = {C2Config::PROFILE_HEVC_MAIN};
        addParameter(
                DefineParam(mProfileLevel, C2_PARAMKEY_PROFILE_LEVEL)
                        .withDefault(new C2StreamProfileLevelInfo::output(
                                0u, C2Config::PROFILE_HEVC_MAIN, C2Config::LEVEL_HEVC_MAIN_4_1))
                        .withFields({C2F(mProfileLevel, profile).oneOf(hevcProfiles),
                                     C2F(mProfileLevel, level)
                                             .oneOf({C2Config::LEVEL_HEVC_MAIN_1,
                                                     C2Config::LEVEL_HEVC_MAIN_2,
                                                     C2Config::LEVEL_HEVC_MAIN_2_1,
                                                     C2Config::LEVEL_HEVC_MAIN_3,
                                                     C2Config::LEVEL_HEVC_MAIN_3_1,
                                                     C2Config::LEVEL_HEVC_MAIN_4,
                                                     C2Config::LEVEL_HEVC_MAIN_4_1,
                                                     C2Config::LEVEL_HEVC_MAIN_5,
                                                     C2Config::LEVEL_HEVC_MAIN_5_1})})
                        .withSetter(HEVCProfileLevelSetter, mInputVisibleSize, mFrameRate, mBitrate)
                        .build());
    } else {
        ALOGE("Unsupported component name: %s", name.c_str());""")

# 5. EncodeComponent.cpp: dispatch HEVC CSD extraction
rep("components/EncodeComponent.cpp",
    "        if (!extractCSDInfo(&csd, view.data(), view.capacity())) {",
    "        const bool csdOk = isHEVCProfile(mInterface->getOutputProfile())\n"
    "                                   ? extractHEVCCSDInfo(&csd, view.data(), view.capacity())\n"
    "                                   : extractCSDInfo(&csd, view.data(), view.capacity());\n"
    "        if (!csdOk) {")

# 6. V4L2ComponentCommon.h & .cpp
rep("v4l2/include/v4l2_codec2/v4l2/V4L2ComponentCommon.h",
    "    static const std::string kVP9Encoder;",
    "    static const std::string kVP9Encoder;\n    static const std::string kHEVCEncoder;")

rep("v4l2/V4L2ComponentCommon.cpp",
    'const std::string V4L2ComponentName::kVP9Encoder = "c2.v4l2.vp9.encoder";',
    'const std::string V4L2ComponentName::kVP9Encoder = "c2.v4l2.vp9.encoder";\n'
    'const std::string V4L2ComponentName::kHEVCEncoder = "c2.v4l2.hevc.encoder";')

rep("v4l2/V4L2ComponentCommon.cpp",
    "    return name == kH264Encoder || name == kVP8Encoder || name == kVP9Encoder ||",
    "    return name == kH264Encoder || name == kVP8Encoder || name == kVP9Encoder ||\n"
    "           name == kHEVCEncoder ||")

rep("v4l2/V4L2ComponentCommon.cpp",
    "    return name == kH264Encoder || name == kVP8Encoder || name == kVP9Encoder;",
    "    return name == kH264Encoder || name == kVP8Encoder || name == kVP9Encoder ||\n"
    "           name == kHEVCEncoder;")

rep("v4l2/V4L2ComponentCommon.cpp",
    "            {kHEVCDecoder, VideoCodec::HEVC}, {kHEVCSecureDecoder, VideoCodec::HEVC},",
    "            {kHEVCDecoder, VideoCodec::HEVC}, {kHEVCSecureDecoder, VideoCodec::HEVC},\n"
    "            {kHEVCEncoder, VideoCodec::HEVC},")

# 7. V4L2ComponentStore.cpp
rep("v4l2/V4L2ComponentStore.cpp",
    "    builder.encoder(V4L2ComponentName::kVP9Encoder, VideoCodec::VP9, &V4L2ComponentFactory::create);",
    "    builder.encoder(V4L2ComponentName::kVP9Encoder, VideoCodec::VP9, &V4L2ComponentFactory::create);\n"
    "    builder.encoder(V4L2ComponentName::kHEVCEncoder, VideoCodec::HEVC,\n"
    "                    &V4L2ComponentFactory::create);")

# 8. V4L2Device.h & .cpp: c2ProfileToV4L2HEVCProfile
rep("v4l2/include/v4l2_codec2/v4l2/V4L2Device.h",
    "    static int32_t c2ProfileToV4L2H264Profile(C2Config::profile_t profile);",
    "    static int32_t c2ProfileToV4L2H264Profile(C2Config::profile_t profile);\n"
    "    static int32_t c2ProfileToV4L2HEVCProfile(C2Config::profile_t profile);")

rep("v4l2/V4L2Device.cpp",
    "int32_t V4L2Device::c2ProfileToV4L2H264Profile(C2Config::profile_t profile) {",
    """int32_t V4L2Device::c2ProfileToV4L2HEVCProfile(C2Config::profile_t profile) {
    switch (profile) {
    case C2Config::PROFILE_HEVC_MAIN:
        return V4L2_MPEG_VIDEO_HEVC_PROFILE_MAIN;
    case C2Config::PROFILE_HEVC_MAIN_STILL:
        return V4L2_MPEG_VIDEO_HEVC_PROFILE_MAIN_STILL_PICTURE;
    case C2Config::PROFILE_HEVC_MAIN_10:
        return V4L2_MPEG_VIDEO_HEVC_PROFILE_MAIN_10;
    default:
        return -1;
    }
}

int32_t V4L2Device::c2ProfileToV4L2H264Profile(C2Config::profile_t profile) {""")

# 9. V4L2Encoder.h & .cpp: configureHEVC + VPS/SPS/PPS cache + #20 safe teardown
rep("v4l2/include/v4l2_codec2/v4l2/V4L2Encoder.h",
    "    bool configureH264(C2Config::profile_t outputProfile,\n                       std::optional<const uint8_t> outputH264Level);",
    "    bool configureH264(C2Config::profile_t outputProfile,\n                       std::optional<const uint8_t> outputH264Level);\n"
    "    bool configureHEVC(C2Config::profile_t outputProfile,\n                       std::optional<const uint8_t> outputHEVCLevel);")

rep("v4l2/include/v4l2_codec2/v4l2/V4L2Encoder.h",
    "    // Whether we need to manually cache and prepend SPS and PPS to IDR frames.\n    bool mInjectParamsBeforeIDR = false;\n    // The latest cached SPS and PPS (without H.264 start code).\n    std::vector<uint8_t> mCachedSPS;",
    "    bool mIsHEVC = false;\n    // Whether we need to manually cache and prepend SPS and PPS to IDR frames.\n    bool mInjectParamsBeforeIDR = false;\n    // The latest cached VPS (HEVC), SPS and PPS (without start code).\n    std::vector<uint8_t> mCachedVPS;\n    std::vector<uint8_t> mCachedSPS;")

rep("v4l2/V4L2Encoder.cpp",
    "    if (outputProfile >= C2Config::PROFILE_AVC_BASELINE &&\n        outputProfile <= C2Config::PROFILE_AVC_ENHANCED_MULTIVIEW_DEPTH_HIGH) {\n        return configureH264(outputProfile, outputH264Level);\n    }",
    "    mIsHEVC = isHEVCProfile(outputProfile);\n"
    "    if (outputProfile >= C2Config::PROFILE_AVC_BASELINE &&\n"
    "        outputProfile <= C2Config::PROFILE_AVC_ENHANCED_MULTIVIEW_DEPTH_HIGH) {\n"
    "        return configureH264(outputProfile, outputH264Level);\n"
    "    }\n"
    "    if (mIsHEVC) {\n"
    "        return configureHEVC(outputProfile, outputH264Level);\n"
    "    }")

rep("v4l2/V4L2Encoder.cpp",
    "bool V4L2Encoder::configureBitrateMode(C2Config::bitrate_mode_t bitrateMode) {",
    """bool V4L2Encoder::configureHEVC(C2Config::profile_t outputProfile,
                                std::optional<const uint8_t> outputHEVCLevel) {
    if (mDevice->isCtrlExposed(V4L2_CID_MPEG_VIDEO_PREPEND_SPSPPS_TO_IDR)) {
        if (!mDevice->setExtCtrls(V4L2_CTRL_CLASS_MPEG,
                                  {V4L2ExtCtrl(V4L2_CID_MPEG_VIDEO_PREPEND_SPSPPS_TO_IDR, 1)})) {
            ALOGW("Failed to enable PREPEND_SPSPPS_TO_IDR for HEVC; injecting manually");
            mInjectParamsBeforeIDR = true;
        } else {
            mInjectParamsBeforeIDR = false;
        }
    } else {
        mInjectParamsBeforeIDR = true;
    }

    const int32_t profile = V4L2Device::c2ProfileToV4L2HEVCProfile(outputProfile);
    if (profile < 0) {
        ALOGE("Trying to set invalid HEVC profile %u", outputProfile);
        return false;
    }
    if (!mDevice->setExtCtrls(V4L2_CTRL_CLASS_MPEG,
                              {V4L2ExtCtrl(V4L2_CID_MPEG_VIDEO_HEVC_PROFILE, profile)})) {
        ALOGE("Failed setting HEVC profile to %d", profile);
        return false;
    }

    std::vector<V4L2ExtCtrl> hevcCtrls;
    const int32_t hevcLevel =
            static_cast<int32_t>(outputHEVCLevel.value_or(V4L2_MPEG_VIDEO_HEVC_LEVEL_4_1));
    hevcCtrls.emplace_back(V4L2_CID_MPEG_VIDEO_HEVC_LEVEL, hevcLevel);
    hevcCtrls.emplace_back(V4L2_CID_MPEG_VIDEO_HEVC_MIN_QP, 10);
    hevcCtrls.emplace_back(V4L2_CID_MPEG_VIDEO_HEVC_MAX_QP, 51);
    hevcCtrls.emplace_back(V4L2_CID_MPEG_VIDEO_HEADER_MODE,
                           V4L2_MPEG_VIDEO_HEADER_MODE_JOINED_WITH_1ST_FRAME);
    // Optional tuning controls.
    mDevice->setExtCtrls(V4L2_CTRL_CLASS_MPEG, std::move(hevcCtrls));
    return true;
}

bool V4L2Encoder::configureBitrateMode(C2Config::bitrate_mode_t bitrateMode) {""")

rep("v4l2/V4L2Encoder.cpp",
    "            extractSPSPPS(readView.data(), encodedDataSize, &mCachedSPS, &mCachedPPS);",
    "            if (mIsHEVC) {\n"
    "                extractHEVCVPSSPSPPS(readView.data(), encodedDataSize, &mCachedVPS, &mCachedSPS,\n"
    "                                     &mCachedPPS);\n"
    "            } else {\n"
    "                extractSPSPPS(readView.data(), encodedDataSize, &mCachedSPS, &mCachedPPS);\n"
    "            }")

rep("v4l2/V4L2Encoder.cpp",
    "            size_t newSize = prependSPSPPSToIDR(readView.data(), encodedDataSize, writeView.data(),\n                                                writeView.size(), &mCachedSPS, &mCachedPPS);",
    "            size_t newSize =\n"
    "                    mIsHEVC ? prependVPSSPSPPSToIDR(readView.data(), encodedDataSize,\n"
    "                                                    writeView.data(), writeView.size(), &mCachedVPS,\n"
    "                                                    &mCachedSPS, &mCachedPPS)\n"
    "                            : prependSPSPPSToIDR(readView.data(), encodedDataSize,\n"
    "                                                 writeView.data(), writeView.size(), &mCachedSPS,\n"
    "                                                 &mCachedPPS);")

# #20 safe teardown in V4L2Encoder.cpp
rep("v4l2/V4L2Encoder.cpp",
    """void V4L2Encoder::destroyInputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());
    ALOG_ASSERT(!mInputQueue->isStreaming());

    if (!mInputQueue || mInputQueue->allocatedBuffersCount() == 0) return;
    mInputQueue->deallocateBuffers();
    mInputBuffers.clear();
}

void V4L2Encoder::destroyOutputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());
    ALOG_ASSERT(!mOutputQueue->isStreaming());

    if (!mOutputQueue || mOutputQueue->allocatedBuffersCount() == 0) return;
    mOutputQueue->deallocateBuffers();
    mOutputBuffers.clear();
}""",
    """void V4L2Encoder::destroyInputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());

    if (!mInputQueue || mInputQueue->allocatedBuffersCount() == 0) {
        mInputBuffers.clear();
        return;
    }
    if (mInputQueue->isStreaming()) {
        ALOGW("Input queue still streaming during teardown; stopping before deallocate");
        mInputQueue->streamoff();
    }
    mInputQueue->deallocateBuffers();
    mInputBuffers.clear();
}

void V4L2Encoder::destroyOutputBuffers() {
    ALOGV("%s()", __func__);
    ALOG_ASSERT(mTaskRunner->RunsTasksInCurrentSequence());

    if (!mOutputQueue || mOutputQueue->allocatedBuffersCount() == 0) {
        mOutputBuffers.clear();
        return;
    }
    if (mOutputQueue->isStreaming()) {
        ALOGW("Output queue still streaming during teardown; stopping before deallocate");
        mOutputQueue->streamoff();
    }
    mOutputQueue->deallocateBuffers();
    mOutputBuffers.clear();
}""")

# 10. V4L2EncodeComponent.cpp
rep("v4l2/V4L2EncodeComponent.cpp",
    "    // CSD only needs to be extracted when using an H.264 profile.\n    mExtractCSD = isH264Profile(outputProfile);\n\n    std::optional<uint8_t> h264Level;\n    if (isH264Profile(outputProfile)) {\n        h264Level = c2LevelToV4L2Level(mInterface->getOutputLevel());\n    }",
    "    // CSD needs to be extracted for H.264 and HEVC.\n"
    "    mExtractCSD = isH264Profile(outputProfile) || isHEVCProfile(outputProfile);\n\n"
    "    std::optional<uint8_t> outputLevel;\n"
    "    if (isH264Profile(outputProfile)) {\n"
    "        outputLevel = c2LevelToV4L2Level(mInterface->getOutputLevel());\n"
    "    } else if (isHEVCProfile(outputProfile)) {\n"
    "        outputLevel = c2LevelToV4L2HEVCLevel(mInterface->getOutputLevel());\n"
    "    }")

rep("v4l2/V4L2EncodeComponent.cpp",
    "            outputProfile, h264Level, mInterface->getInputVisibleSize(), *stride,",
    "            outputProfile, outputLevel, mInterface->getInputVisibleSize(), *stride,")

print("PATCH_V11_HEVC_ENC_AND_V20_OK")
