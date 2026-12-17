#include <android/hardware_buffer.h>
#include <dlfcn.h>
#include <cstdio>
#include <unistd.h>
#include <initializer_list>
#include <fcntl.h>
struct Handle {int version,nfds,nints;int data[0];};
using H=const Handle*;
int main(int argc,char **argv) {
    if(argc!=2)return 2;
    auto nw=dlopen("libnativewindow.so",RTLD_NOW|RTLD_LOCAL);
    auto so=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
    if(!nw||!so){puts(dlerror());return 3;}
    auto get=reinterpret_cast<H(*)(const AHardwareBuffer*)>(dlsym(nw,"AHardwareBuffer_getNativeHandle"));
    auto imp=reinterpret_cast<bool(*)(void*,H&)>(dlsym(so,"_ZN7android8hardware6camera6common4V1_06helper14HandleImporter12importBufferERPK13native_handle"));
    auto rel=reinterpret_cast<void(*)(void*,H)>(dlsym(so,"_ZN7android8hardware6camera6common4V1_06helper14HandleImporter10freeBufferEPK13native_handle"));
    auto dump=reinterpret_cast<void(*)(int)>(dlsym(so,"tb371fc_describe_import"));
    if(!get||!imp||!rel||!dump)return 4;
    for(auto fmt : {0x23,0x22,0x21}) {
        AHardwareBuffer_Desc d{};
        d.width=fmt==0x21?1048576:640;d.height=fmt==0x21?1:480;
        d.layers=1;d.format=fmt;
        d.usage=AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN|AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN;
        if(fmt==0x22)d.usage|=AHARDWAREBUFFER_USAGE_GPU_SAMPLED_IMAGE|0x20000;
        AHardwareBuffer* b=nullptr;
        if(AHardwareBuffer_allocate(&d,&b)||!b)return 5;
        H orig=get(b),h=orig;
        if(!orig||!imp(nullptr,h)||h==orig||!h)return 6;
        const int input=orig->data[0],output=h->data[0];
        const auto n=lseek(input,0,SEEK_END),m=lseek(output,0,SEEK_END);
        if(n<=0||m!=n||input==output)return 7;
        rel(nullptr,h);
        if(fcntl(input,F_GETFD)<0||fcntl(output,F_GETFD)>=0)return 8;
        printf("IMPORT_CLONE_OK format=%#x size=%lld\n",fmt,(long long)n);
        AHardwareBuffer_release(b);
    }
    dump(STDOUT_FILENO);
}
