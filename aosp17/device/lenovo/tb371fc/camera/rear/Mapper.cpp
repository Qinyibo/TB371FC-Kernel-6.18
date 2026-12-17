// SPDX-License-Identifier: Apache-2.0
#include "Mapper.h"

#include <android/hardware_buffer.h>
#include <cerrno>
#include <system/graphics.h>
#include <ui/GraphicBufferMapper.h>
#include <ui/Rect.h>

namespace tb371fc {
int writeImported(const Frame &frame, const native_handle_t *buffer,
                  android::base::unique_fd &release) {
    if (!buffer || release.get() >= 0) return -EINVAL;
    auto &mapper = android::GraphicBufferMapper::get();
    uint64_t width, height, layers;
    android::ui::PixelFormat format;
    int rc = mapper.getWidth(buffer, &width);
    if (rc) return rc;
    rc = mapper.getHeight(buffer, &height);
    if (rc) return rc;
    rc = mapper.getLayerCount(buffer, &layers);
    if (rc) return rc;
    rc = mapper.getPixelFormatRequested(buffer, &format);
    if (rc) return rc;
    if (width != kPreviewWidth || height != kPreviewHeight || layers != 1 ||
        static_cast<int32_t>(format) != HAL_PIXEL_FORMAT_YCbCr_420_888)
        return -EINVAL;
    android_ycbcr yuv{};
    const android::Rect bounds(kPreviewWidth, kPreviewHeight);
    rc = mapper.lockYCbCr(buffer, AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN, bounds, &yuv);
    if (rc) return rc;
    if (yuv.ystride > UINT32_MAX || yuv.cstride > UINT32_MAX || yuv.chroma_step > UINT32_MAX) {
        rc = -EOVERFLOW;
    } else {
        const auto step = uint32_t(yuv.chroma_step);
        const auto stride = uint32_t(yuv.cstride);
        const Plane planes[] = {
            {static_cast<uint8_t *>(yuv.y), uint32_t(yuv.ystride), 1},
            {static_cast<uint8_t *>(yuv.cb), stride, step},
            {static_cast<uint8_t *>(yuv.cr), stride, step},
        };
        rc = render(frame, planes);
    }
    int status = mapper.unlock(buffer, &release);
    return status ? status : rc;
}
}  // namespace tb371fc
