from pathlib import Path
import difflib,hashlib
w=Path(__file__).parent
delta=[]
def change(path,old,new):
    p=w/'base'/path
    src=p.read_text()
    assert src.count(old)==1
    result=src.replace(old,new)
    rel='services/surfaceflinger/'+path
    delta.extend(difflib.unified_diff(src.splitlines(True),result.splitlines(True),'a/'+rel,'b/'+rel))
    out=w/'candidate'/path
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(result,encoding='utf8',newline='\n')
change("CompositionEngine/src/RenderSurface.cpp",
'''    status = native_window_set_buffers_format(window, HAL_PIXEL_FORMAT_RGBA_8888);
    ALOGE_IF(status != NO_ERROR, "Unable to set BQ format to RGBA888: %d", status);''',
'''    // GPU virtual displays render directly into the consumer's buffers. Do not
    // replace a high-precision RGB sink with an 8-bit client target.
    int32_t format = HAL_PIXEL_FORMAT_RGBA_8888;
    if (std::holds_alternative<GpuVirtualDisplayId>(makeDisplayIdVariant(mDisplay.getId()))) {
        const int32_t sinkFormat = ANativeWindow_getFormat(window);
        if (sinkFormat == HAL_PIXEL_FORMAT_RGBA_1010102) {
            format = sinkFormat;
        }
    }
    status = native_window_set_buffers_format(window, format);
    ALOGE_IF(status != NO_ERROR, "Unable to set BQ format to %d: %d", format, status);''')
change("CompositionEngine/tests/RenderSurfaceTest.cpp",
'''/*
 * RenderSurface::getSize()
 */''',
'''TEST_F(RenderSurfaceTest, gpuVirtualDisplayKeepsHighPrecisionRgb) {
    EXPECT_CALL(mDisplay, getId()).WillRepeatedly(Return(GpuVirtualDisplayId{123u}));
    EXPECT_CALL(*mNativeWindow, connect(NATIVE_WINDOW_API_EGL)).WillOnce(Return(NO_ERROR));
    EXPECT_CALL(*mNativeWindow, query(NATIVE_WINDOW_FORMAT, _))
            .WillOnce(DoAll(SetArgPointee<1>(HAL_PIXEL_FORMAT_RGBA_1010102), Return(NO_ERROR)));
    EXPECT_CALL(*mNativeWindow, setBuffersFormat(HAL_PIXEL_FORMAT_RGBA_1010102))
            .WillOnce(Return(NO_ERROR));
    EXPECT_CALL(*mNativeWindow, setUsage(GRALLOC_USAGE_HW_RENDER | GRALLOC_USAGE_HW_TEXTURE))
            .WillOnce(Return(NO_ERROR));

    mSurface.initialize();
}

TEST_F(RenderSurfaceTest, gpuVirtualDisplayDoesNotRenderIntoOpaqueEncoderFormat) {
    EXPECT_CALL(mDisplay, getId()).WillRepeatedly(Return(GpuVirtualDisplayId{123u}));
    EXPECT_CALL(*mNativeWindow, connect(NATIVE_WINDOW_API_EGL)).WillOnce(Return(NO_ERROR));
    EXPECT_CALL(*mNativeWindow, query(NATIVE_WINDOW_FORMAT, _))
            .WillOnce(DoAll(SetArgPointee<1>(HAL_PIXEL_FORMAT_IMPLEMENTATION_DEFINED),
                            Return(NO_ERROR)));
    EXPECT_CALL(*mNativeWindow, setBuffersFormat(HAL_PIXEL_FORMAT_RGBA_8888))
            .WillOnce(Return(NO_ERROR));
    EXPECT_CALL(*mNativeWindow, setUsage(GRALLOC_USAGE_HW_RENDER | GRALLOC_USAGE_HW_TEXTURE))
            .WillOnce(Return(NO_ERROR));

    mSurface.initialize();
}

/*
 * RenderSurface::getSize()
 */''')
p=w.parent/'sf.patch'
p.write_text(''.join(delta),encoding='utf8',newline='\n')
print(hashlib.sha256(p.read_bytes()).hexdigest())
