// SPDX-License-Identifier: Apache-2.0
#include <android/native_window_jni.h>
#include <android/hardware_buffer.h>
#include <android/log.h>
#include <cstdint>
#define HAL_PIXEL_FORMAT_RGBA_8888 AHARDWAREBUFFER_FORMAT_R8G8B8A8_UNORM
#define HAL_PIXEL_FORMAT_RGBA_1010102 AHARDWAREBUFFER_FORMAT_R10G10B10A2_UNORM
static int produce(ANativeWindow* window, bool candidate) {
    const int raw=ANativeWindow_getFormat(window);
    // Insert the exact GPU-only format choice from RenderSurface.cpp.
#include "choice.inc"
    __android_log_print(ANDROID_LOG_INFO,"TurnipRun","SOURCE_FORMAT consumer=%d choice=%d mode=%d",raw,format,candidate);
    int ret=ANativeWindow_setBuffersGeometry(window,0,0,format);
    if(ret)return ret;
    ANativeWindow_Buffer buffer{};
    ret=ANativeWindow_lock(window,&buffer,nullptr);
    if(ret)return ret;
    if(buffer.format!=format||buffer.width!=1024||buffer.height!=16) {
        ANativeWindow_unlockAndPost(window);
        return -1;
    }
    for(int y=0;y<buffer.height;y++)for(int x=0;x<buffer.width;x++){
        size_t n=static_cast<size_t>(y)*buffer.stride+x;
        if(format==HAL_PIXEL_FORMAT_RGBA_8888){
            static_cast<uint32_t*>(buffer.bits)[n]=0xff000000u+(x>>2)*0x010101u;
        }else static_cast<uint32_t*>(buffer.bits)[n]=0xc0000000u+x*0x100401u;
    }
    return ANativeWindow_unlockAndPost(window);
}
extern "C" JNIEXPORT jint JNICALL Java_org_example_tucheck_r6_SinkCheck_write(JNIEnv *env,jclass,jobject surface,jboolean patched) {
    auto window=ANativeWindow_fromSurface(env,surface);
    if(!window)return -1;
    int result=produce(window,patched);
    ANativeWindow_release(window);
    return result;
}

#include <android/hardware_buffer_jni.h>
extern "C" JNIEXPORT jint JNICALL Java_org_example_tucheck_r6_PlaneTest_fill(JNIEnv *env,jclass,jobject obj) {
    auto *b=AHardwareBuffer_fromHardwareBuffer(env,obj);
    AHardwareBuffer_Desc d{};
    AHardwareBuffer_describe(b,&d);
    const bool ten=d.format==AHARDWAREBUFFER_FORMAT_YCbCr_P010;
    if(ten||d.format==AHARDWAREBUFFER_FORMAT_Y8Cb8Cr8_420) {
        AHardwareBuffer_Planes p{};
        int rc=AHardwareBuffer_lockPlanes(b,AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN,-1,nullptr,&p);
        if(rc)return rc;
        if(p.planeCount!=3){AHardwareBuffer_unlock(b,nullptr);return -2;}
        const uint16_t colors[][2]={{512,512},{688,512},{512,688},{350,512},{512,350},{640,448},{416,664},{640,640}};
        for(unsigned ch=0;ch<3;ch++){
            const auto &plane=p.planes[ch];
            const unsigned h=d.height>>(ch!=0),w=d.width>>(ch!=0);
            for(unsigned j=0;j<h;j++){
                auto *line=static_cast<uint8_t*>(plane.data)+j*plane.rowStride;
                for(unsigned i=0;i<w;i++){
                    unsigned code;
                    if(ch==0)code=j<h*3/4 ? 64+(i*64/w)*876/63 : 502;
                    else code=j<h*3/4 ? 512 : colors[(i*8)/w][ch-1];
                    auto *v=line+i*plane.pixelStride;
                    if(ten)*reinterpret_cast<uint16_t*>(v)=static_cast<uint16_t>(code<<6);
                    else *v=static_cast<uint8_t>(code>>2);
                }
            }
        }
    }else{
        void *data=nullptr;
        int rc=AHardwareBuffer_lock(b,AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN,-1,nullptr,&data);
        if(rc)return rc;
        for(unsigned y=0;y<d.height;y++)for(unsigned x=0;x<d.width;x++){
            unsigned q=x*1023/(d.width-1);
            static_cast<uint32_t*>(data)[y*d.stride+x]=d.format==AHARDWAREBUFFER_FORMAT_R8G8B8A8_UNORM?
                 (0xff000000u+(q>>2)*0x010101u):(0xc0000000u+q*0x100401u);
        }
    }
    return AHardwareBuffer_unlock(b,nullptr);
}
