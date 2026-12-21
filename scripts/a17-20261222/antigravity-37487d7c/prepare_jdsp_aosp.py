"""Prepare AOSP 17 QPR2-ready JamesDSP AIDL source tree in scratch/jdsp-src/aosp-ready."""
import shutil
from pathlib import Path

SRC = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch\jdsp-src\patched\jni\jamesdsp')
DST = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch\jdsp-src\aosp-ready')

if DST.exists():
    shutil.rmtree(DST)
shutil.copytree(SRC, DST)

def replace_once(p: Path, old: str, new: str):
    raw = p.read_bytes().replace(b'\r\n', b'\n').decode('utf8')
    cnt = raw.count(old)
    assert cnt == 1, f'{p.name}: expected 1 match, got {cnt} for:\n{old[:160]}'
    p.write_bytes(raw.replace(old, new, 1).encode('utf8'))

# 1. Fix Android.bp for A17 QPR2 (drop duplicate libaudio_aidl_conversion_common_ndk static_lib,
#    replace deprecated -Ofast with -O3, suppress third-party warnings, use shared libstagefright_foundation,
#    restrict visibility to hardware/interfaces/audio/aidl/default).
bp = DST / 'Android.bp'
bp_txt = bp.read_bytes().replace(b'\r\n', b'\n').decode('utf8')
bp_txt = bp_txt.replace('\t', '    ')
bp_old_cflags = '''    cflags: [
        "-Wall",
        "-Wextra",
        "-Ofast",
        "-ftree-vectorize",
        "-ffunction-sections",
        "-fdata-sections",
        "-g",
        "-DAOSP_SOONG_BUILD",
        "-DJAMESDSP_REFERENCE_IMPL",
        "-DNDEBUG",
    ],'''
bp_new_cflags = '''    cflags: [
        "-O3",
        "-fno-fast-math",
        "-ftree-vectorize",
        "-ffunction-sections",
        "-fdata-sections",
        "-Wno-error",
        "-Wno-unused-parameter",
        "-Wno-unused-variable",
        "-Wno-unused-function",
        "-Wno-sign-compare",
        "-Wno-missing-field-initializers",
        "-DAOSP_SOONG_BUILD",
        "-DJAMESDSP_REFERENCE_IMPL",
        "-DNDEBUG",
    ],'''
assert bp_txt.count(bp_old_cflags) == 1, 'bp cflags mismatch'
bp_txt = bp_txt.replace(bp_old_cflags, bp_new_cflags, 1)

# Only build libjamesdspaidl (no unused legacy HIDL/hal libjamesdsp.so)
bp_old_tail = '''cc_library_shared {
    name: "libjamesdsp",
    vendor: true,
    relative_install_path: "soundfx",
    defaults: [
        "jdspEffectDefaults",
    ],
    srcs: [
        "jamesdsp.c",
    ],
    cflags: [
        "-fvisibility=hidden",
    ],
}

cc_library_shared {
    name: "libjamesdspaidl",
    vendor: true,
    relative_install_path: "soundfx",
    defaults: [
        "aidlaudioeffectservice_defaults",
        "jdspEffectDefaults",
    ],
    srcs: [
        "jamesdsp_aidl.cpp",
        // AOSP
        ":effectCommonFile",
    ],
    static_libs: [
        "libaudio_aidl_conversion_common_ndk",
        "libstagefright_foundation",
    ],
}'''
bp_new_tail = '''cc_library_shared {
    name: "libjamesdspaidl",
    vendor: true,
    relative_install_path: "soundfx",
    defaults: [
        "aidlaudioeffectservice_defaults",
        "jdspEffectDefaults",
    ],
    srcs: [
        "jamesdsp_aidl.cpp",
        // AOSP
        ":effectCommonFile",
    ],
    shared_libs: [
        "libstagefright_foundation",
    ],
    visibility: [
        "//hardware/interfaces/audio/aidl/default:__subpackages__",
    ],
}'''
assert bp_txt.count(bp_old_tail) == 1, 'bp tail mismatch'
bp_txt = bp_txt.replace(bp_old_tail, bp_new_tail, 1)
bp.write_bytes(bp_txt.encode('utf8'))

# 2. Fix critical float32 bug in jamesdsp_aidl.h:
#    EffectImpl::effectProcessImpl always passes float32 interleaved buffers,
#    so formatFloatModeInt32Mode MUST stay 1 even if client configures PCM_16_BIT.
replace_once(
    DST / 'jamesdsp_aidl.h',
    '''    int32_t handleCommand(uint32_t cmdCode, uint32_t cmdSize, void* pCmdData, uint32_t* replySize, void* pReplyData) {
        return EffectDSPMainCommand(e.get(), cmdCode, cmdSize, pCmdData, replySize, pReplyData);
    }''',
    '''    int32_t handleCommand(uint32_t cmdCode, uint32_t cmdSize, void* pCmdData, uint32_t* replySize, void* pReplyData) {
        int32_t status = EffectDSPMainCommand(e.get(), cmdCode, cmdSize, pCmdData, replySize, pReplyData);
        if (cmdCode == EFFECT_CMD_SET_CONFIG && status == 0) {
            // AIDL EffectImpl::effectProcessImpl always supplies float32 interleaved buffers.
            e->formatFloatModeInt32Mode = 1;
        }
        return status;
    }''',
)

# 3. Fix commandImpl null check + safe cast + null check in effectProcessImpl.
replace_once(
    DST / 'jamesdsp_aidl.cpp',
    '''    RETURN_IF(mContext->handleCommand(EFFECT_CMD_SET_PARAM, defaultExt->bytes.size(), defaultExt->bytes.data(), &ret_size, &ret) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");''',
    '''    RETURN_IF(mContext->handleCommand(EFFECT_CMD_SET_PARAM, static_cast<uint32_t>(defaultExt->bytes.size()), defaultExt->bytes.data(), &ret_size, &ret) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");''',
)
replace_once(
    DST / 'jamesdsp_aidl.cpp',
    '''    RETURN_IF(mContext->handleCommand(EFFECT_CMD_GET_PARAM, defaultIdExt->bytes.size(), defaultIdExt->bytes.data(), &data_size, defaultExt.bytes.data()) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");''',
    '''    RETURN_IF(mContext->handleCommand(EFFECT_CMD_GET_PARAM, static_cast<uint32_t>(defaultIdExt->bytes.size()), defaultIdExt->bytes.data(), &data_size, defaultExt.bytes.data()) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");''',
)
replace_once(
    DST / 'jamesdsp_aidl.cpp',
    '''ndk::ScopedAStatus JamesDSPAIDL::commandImpl(CommandId command) {
    RETURN_IF(!mImplContext, EX_NULL_POINTER, "nullContext");
    int32_t ret = 0;
    uint32_t ret_size = sizeof(ret);
    switch (command) {
        case CommandId::START:
            RETURN_IF(mContext->handleCommand(EFFECT_CMD_ENABLE, 0, NULL, &ret_size, &ret) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");
            RETURN_IF(ret != 0, EX_ILLEGAL_ARGUMENT, "handleCommandInternalFailed");
            break;
        case CommandId::STOP:
            RETURN_IF(mContext->handleCommand(EFFECT_CMD_DISABLE, 0, NULL, &ret_size, &ret) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");
            RETURN_IF(ret != 0, EX_ILLEGAL_ARGUMENT, "handleCommandInternalFailed");
            break;
        case CommandId::RESET:
            mImplContext->resetBuffer();
            break;
        default:
            break;
    }
    return ndk::ScopedAStatus::ok();
}''',
    '''ndk::ScopedAStatus JamesDSPAIDL::commandImpl(CommandId command) {
    RETURN_IF(!mContext, EX_NULL_POINTER, "nullContext");
    int32_t ret = 0;
    uint32_t ret_size = sizeof(ret);
    switch (command) {
        case CommandId::START:
            RETURN_IF(mContext->handleCommand(EFFECT_CMD_ENABLE, 0, NULL, &ret_size, &ret) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");
            RETURN_IF(ret != 0, EX_ILLEGAL_ARGUMENT, "handleCommandInternalFailed");
            break;
        case CommandId::STOP:
            RETURN_IF(mContext->handleCommand(EFFECT_CMD_DISABLE, 0, NULL, &ret_size, &ret) != 0, EX_ILLEGAL_ARGUMENT, "handleCommandFailed");
            RETURN_IF(ret != 0, EX_ILLEGAL_ARGUMENT, "handleCommandInternalFailed");
            break;
        case CommandId::RESET:
            if (mImplContext) {
                mImplContext->resetBuffer();
            }
            break;
        default:
            break;
    }
    return ndk::ScopedAStatus::ok();
}''',
)
replace_once(
    DST / 'jamesdsp_aidl.cpp',
    '''IEffect::Status JamesDSPAIDL::effectProcessImpl(float* in_, float* out_, int samples) {
    size_t frames = static_cast<size_t>(samples) / 2;''',
    '''IEffect::Status JamesDSPAIDL::effectProcessImpl(float* in_, float* out_, int samples) {
    if (!mContext) {
        return {STATUS_INVALID_OPERATION, 0, 0};
    }
    size_t frames = static_cast<size_t>(samples) / 2;''',
)
# Ensure LF line endings across modified files and inspect jdsp_impl.c LF
print('JDSP_AOSP_READY_OK', DST)
