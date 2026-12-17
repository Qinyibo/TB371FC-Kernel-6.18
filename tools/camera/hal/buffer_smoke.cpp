// SPDX-License-Identifier: GPL-2.0-only
#include <android/hardware_buffer.h>
#include <dlfcn.h>
#include <initializer_list>
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
extern "C" {
struct TbBuffer {
    const void *token;
    unsigned char *y, *uv;
    size_t stride,uv_stride,blob_size;
    int vu,rgba;
};
bool tb_lock(const void *,unsigned,unsigned,bool,TbBuffer *);
bool tb_unlock(TbBuffer *,int *);
}
int main(){
    auto nw=dlopen("libnativewindow.so",RTLD_NOW|RTLD_LOCAL);
    auto raw=reinterpret_cast<const void *(*)(const AHardwareBuffer *)>(dlsym(nw,"AHardwareBuffer_getNativeHandle"));
    if(!raw){fprintf(stderr,"native handle unavailable\n");return 1;}
    for(bool blob : {false,true}){
        AHardwareBuffer_Desc d{};
        d.width=blob?1048576:640;d.height=blob?1:480;d.layers=1;
        d.format=blob?AHARDWAREBUFFER_FORMAT_BLOB:AHARDWAREBUFFER_FORMAT_Y8Cb8Cr8_420;
        d.usage=AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN | AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN;
        AHardwareBuffer *b=nullptr;
        int rc=AHardwareBuffer_allocate(&d,&b);
        if(rc||!b){fprintf(stderr,"allocation failed blob=%d rc=%d\n",blob,rc);return 1;}
        TbBuffer m{};
        if(!tb_lock(raw(b),640,480,blob,&m)){fprintf(stderr,"mapper lock failed blob=%d\n",blob);AHardwareBuffer_release(b);return 1;}
        if(blob) {m.y[0]=0x43;m.y[m.blob_size-1]=0x52;}
        else {memset(m.y,16,640);if(m.uv) memset(m.uv,128,640);}
        int f=-1;
        bool ok=tb_unlock(&m,&f);
        if(f>=0){pollfd p{f,POLLIN,0};ok=ok&&poll(&p,1,2000)>0;close(f);}
        AHardwareBuffer_release(b);
        if(!ok)return 1;
        printf("TB371FC_MAPPER_SMOKE_%s_OK stride=%zu uv=%zu size=%zu\n",blob?"BLOB":"YUV",m.stride,m.uv_stride,m.blob_size);
    }
}
