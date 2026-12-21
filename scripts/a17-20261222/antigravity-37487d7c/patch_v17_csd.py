from pathlib import Path
import sys

root = Path(sys.argv[1])
h_path = root / "components/include/v4l2_codec2/components/DecodeComponent.h"
c_path = root / "components/DecodeComponent.cpp"

h = h_path.read_text(encoding="utf-8")
c = c_path.read_text(encoding="utf-8")

# 1. DecodeComponent.h: add <vector> and minimal CSD replay members
old_inc = "#include <memory>\n"
new_inc = "#include <memory>\n#include <vector>\n"
assert h.count(old_inc) == 1, "inc mismatch"
h = h.replace(old_inc, new_inc, 1)

old_mem = """    // Reset when a flush or stop abandons pending output.
    ui::Size mLastReportedSize;
    std::shared_ptr<C2StreamHdrStaticMetadataInfo::output> mHdrStatic;
"""
new_mem = """    // Reset when a flush or stop abandons pending output.
    ui::Size mLastReportedSize;
    std::shared_ptr<C2StreamHdrStaticMetadataInfo::output> mHdrStatic;
    // Retain H.264/HEVC CSD until the first decoded frame so pre-DRC flush or
    // back-to-back CSD+IDR submissions deliver one complete config+keyframe AU.
    std::vector<uint8_t> mCachedCSD;
    std::shared_ptr<C2BlockPool> mCSDBlockPool;
    bool mHasOutputSize = false;
    bool mNeedsCSDPrefix = false;
    bool mResetCSDOnNext = false;
"""
assert h.count(old_mem) == 1, "h mem mismatch"
h = h.replace(old_mem, new_mem, 1)

# 2. DecodeComponent.cpp: helper for SPS presence, stopTask reset, processCSDWork, processWork, flushTask
old_helper = """// Mask against 30 bits to avoid (undefined) wraparound on signed integer.
int32_t frameIndexToBitstreamId(c2_cntr64_t frameIndex) {
    return static_cast<int32_t>(frameIndex.peeku() & 0x3FFFFFFF);
}
"""
new_helper = """constexpr size_t kMaxCachedCSDSize = 64 * 1024;

// Mask against 30 bits to avoid (undefined) wraparound on signed integer.
int32_t frameIndexToBitstreamId(c2_cntr64_t frameIndex) {
    return static_cast<int32_t>(frameIndex.peeku() & 0x3FFFFFFF);
}

bool containsSPS(const C2ConstLinearBlock& block, VideoCodec codec) {
    C2ReadView view = block.map().get();
    if (view.error() != C2_OK || view.capacity() == 0) return false;
    if (codec == VideoCodec::HEVC) {
        HEVCNalParser nal(view.data(), view.capacity());
        while (nal.locateNextNal()) {
            if (nal.length() < 2) continue;
            const uint8_t type = nal.type();
            if (type == HEVCNalParser::kSPSType) return true;
            if (type < 32) break;
        }
    } else if (codec == VideoCodec::H264) {
        H264NalParser nal(view.data(), view.capacity());
        while (nal.locateNextNal()) {
            if (nal.length() < 1) continue;
            const uint8_t type = nal.type();
            if (type == H264NalParser::kSPSType) return true;
            if (type >= 1 && type <= 5) break;
        }
    }
    return false;
}
"""
assert c.count(old_helper) == 1, "helper mismatch"
c = c.replace(old_helper, new_helper, 1)

old_stop = """    mLastReportedSize = {};
    mHdrStatic.reset();

    releaseTask();"""
new_stop = """    mLastReportedSize = {};
    mHdrStatic.reset();
    mCachedCSD.clear();
    mCSDBlockPool.reset();
    mHasOutputSize = false;
    mNeedsCSDPrefix = false;
    mResetCSDOnNext = false;

    releaseTask();"""
assert c.count(old_stop) == 1, "stop mismatch"
c = c.replace(old_stop, new_stop, 1)

old_csd = """    processWorkBuffer(bitstreamId, linearBlock);
}

void DecodeComponent::processWork(const int32_t bitstreamId, const C2Work* work) {
    // If input.buffers is not empty, the buffer should have meaningful content inside.
    C2ConstLinearBlock linearBlock = work->input.buffers.front()->data().linearBlocks().front();
    ALOG_ASSERT(linearBlock.size() > 0u, "Input buffer of work(%d) is empty.", bitstreamId);

    processWorkBuffer(bitstreamId, linearBlock);
}"""
new_csd = """    const std::optional<VideoCodec> codec = mIntfImpl->getVideoCodec();
    if (!mIsSecure && !mHasOutputSize &&
        (codec == VideoCodec::H264 || codec == VideoCodec::HEVC)) {
        C2ReadView view = linearBlock.map().get();
        if (view.error() == C2_OK) {
            if (mResetCSDOnNext) {
                mCachedCSD.clear();
                mResetCSDOnNext = false;
            }
            if (mCachedCSD.size() + view.capacity() <= kMaxCachedCSDSize) {
                mCachedCSD.insert(mCachedCSD.end(), view.data(), view.data() + view.capacity());
                mNeedsCSDPrefix = true;
                mWorksAtDecoder.at(bitstreamId)->input.buffers.front().reset();
                mOutputBitstreamIds.push(bitstreamId);
                pumpReportWork();
                return;
            }
        }
    }

    processWorkBuffer(bitstreamId, linearBlock);
}

void DecodeComponent::processWork(const int32_t bitstreamId, const C2Work* work) {
    // If input.buffers is not empty, the buffer should have meaningful content inside.
    C2ConstLinearBlock linearBlock = work->input.buffers.front()->data().linearBlocks().front();
    ALOG_ASSERT(linearBlock.size() > 0u, "Input buffer of work(%d) is empty.", bitstreamId);

    const std::optional<VideoCodec> codec = mIntfImpl->getVideoCodec();
    if (!mIsSecure && mNeedsCSDPrefix && !mCachedCSD.empty() &&
        (codec == VideoCodec::H264 || codec == VideoCodec::HEVC)) {
        mNeedsCSDPrefix = false;
        const size_t totalSize = mCachedCSD.size() + linearBlock.size();
        if (!containsSPS(linearBlock, *codec) && totalSize <= mIntfImpl->getInputBufferSize()) {
            if (!mCSDBlockPool) {
                c2_status_t st = GetCodec2BlockPool(C2BlockPool::BASIC_LINEAR, shared_from_this(),
                                                    &mCSDBlockPool);
                if (st != C2_OK) {
                    ALOGW("Failed to get BASIC_LINEAR pool for CSD merge: %d", st);
                    mCSDBlockPool.reset();
                }
            }
            if (mCSDBlockPool) {
                std::shared_ptr<C2LinearBlock> merged;
                const C2MemoryUsage usage(C2MemoryUsage::CPU_READ | C2MemoryUsage::CPU_WRITE);
                // vb2_dma_contig checks the dmabuf size against S_FMT sizeimage (getInputBufferSize).
                const size_t allocSize = mIntfImpl->getInputBufferSize();
                c2_status_t st = mCSDBlockPool->fetchLinearBlock(allocSize, usage, &merged);
                if (st == C2_OK && merged) {
                    bool copied = false;
                    {
                        C2WriteView dst = merged->map().get();
                        C2ReadView src = linearBlock.map().get();
                        if (dst.error() == C2_OK && src.error() == C2_OK &&
                            dst.capacity() >= totalSize && src.capacity() == linearBlock.size()) {
                            memcpy(dst.data(), mCachedCSD.data(), mCachedCSD.size());
                            memcpy(dst.data() + mCachedCSD.size(), src.data(), src.capacity());
                            copied = true;
                        }
                    }
                    // Unmap write view before QBUF so DMA cache sync finishes first.
                    if (copied) {
                        processWorkBuffer(bitstreamId, merged->share(0, totalSize, C2Fence()));
                        return;
                    }
                }
                ALOGW("Failed to merge cached CSD (%zu B) with frame (%u B): %d",
                      mCachedCSD.size(), linearBlock.size(), st);
            }
        }
    }

    processWorkBuffer(bitstreamId, linearBlock);
}"""
assert c.count(old_csd) == 1, "csd/work mismatch"
c = c.replace(old_csd, new_csd, 1)

old_size = """        mLastReportedSize = size;
    }"""
new_size = """        mLastReportedSize = size;
        mHasOutputSize = true;
    }"""
assert c.count(old_size) == 1, "size mismatch"
c = c.replace(old_size, new_size, 1)

old_flush = """    mLastReportedSize = {};
    mHdrStatic.reset();

    // Pending EOS work will be abandoned here due to component flush if any."""
new_flush = """    mLastReportedSize = {};
    mHdrStatic.reset();
    if (!mHasOutputSize && !mCachedCSD.empty()) {
        mNeedsCSDPrefix = true;
        mResetCSDOnNext = true;
    }

    // Pending EOS work will be abandoned here due to component flush if any."""
assert c.count(old_flush) == 1, "flush mismatch"
c = c.replace(old_flush, new_flush, 1)

h_path.write_text(h, encoding="utf-8")
c_path.write_text(c, encoding="utf-8")
print("PATCH_V17_CSD_APPLIED")
