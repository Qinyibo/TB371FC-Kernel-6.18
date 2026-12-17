// SPDX-License-Identifier: GPL-2.0-only
#include <android/binder_ibinder.h>
#include <android/binder_parcel.h>
#include <android/hardware_buffer.h>
#include <android/hardware_buffer_aidl.h>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>
#include <linux/dma-buf.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>
extern "C" binder_status_t AServiceManager_addService(AIBinder*,const char*);
extern "C" AIBinder *AServiceManager_checkService(const char*);
extern "C" void ABinderProcess_joinThreadPool();
static constexpr int kNum=3;
struct Handle {int ver,numfds,numints;int data[0];};
static void *create(void *arg){return arg;}
static void destroy(void*){}
static long len(int fd) {
    if(fd<0)return -1;
    struct stat st{};
    if(fstat(fd,&st))return -2;
    off_t n=lseek(fd,0,SEEK_END);
    if(n>=0)lseek(fd,0,SEEK_SET);
    return n>=0?n:st.st_size;
}
static int sync_buf(int fd){
    dma_buf_sync s{DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ};
    if(ioctl(fd,DMA_BUF_IOCTL_SYNC,&s))return 0;
    s.flags=DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ;
    return ioctl(fd,DMA_BUF_IOCTL_SYNC,&s)==0;
}
static const Handle *get_handle(const AHardwareBuffer *h) {
    static void *nw=dlopen("libnativewindow.so",RTLD_NOW|RTLD_LOCAL);
    static auto get=reinterpret_cast<const Handle*(*)(const AHardwareBuffer*)>(dlsym(nw,"AHardwareBuffer_getNativeHandle"));
    return get?get(h):nullptr;
}
static binder_status_t onTransact(AIBinder*,transaction_code_t code,const AParcel* in,AParcel*out){
    if(code!=FIRST_CALL_TRANSACTION)return STATUS_UNKNOWN_TRANSACTION;
    AHardwareBuffer *h=nullptr;
    const auto rc=AHardwareBuffer_readFromParcel(in,&h);
    if(rc!=STATUS_OK||!h)return STATUS_BAD_VALUE;
    auto handle=get_handle(h);
    if(!handle||handle->ver!=12||handle->numfds<1||handle->numfds>kNum){
        AHardwareBuffer_release(h);
        return STATUS_BAD_VALUE;
    }
    AHardwareBuffer_Desc desc{};
    AHardwareBuffer_describe(h,&desc);
    AParcel_writeInt32(out,handle->numfds);
    AParcel_writeInt32(out,desc.width);
    AParcel_writeInt32(out,desc.height);
    AParcel_writeInt32(out,desc.format);
    for(int i=0;i<handle->numfds;i++){
        int fd=handle->data[i];
        AParcel_writeInt64(out,len(fd));
        AParcel_writeInt32(out,sync_buf(fd));
    }
    AHardwareBuffer_release(h);
    return STATUS_OK;
}
int main(int argc,char**argv){
    if(argc!=3)return 2;
    void *lib=dlopen("libbinder_ndk.so",RTLD_NOW|RTLD_LOCAL);
    if(!lib){puts(dlerror());return 11;}
    auto add=reinterpret_cast<decltype(&AServiceManager_addService)>(dlsym(lib,"AServiceManager_addService"));
    auto check=reinterpret_cast<decltype(&AServiceManager_checkService)>(dlsym(lib,"AServiceManager_checkService"));
    auto join=reinterpret_cast<decltype(&ABinderProcess_joinThreadPool)>(dlsym(lib,"ABinderProcess_joinThreadPool"));
    if(!add||!check||!join)return 12;
    auto cls=AIBinder_Class_define("com.tb371fc.diag.IDmaProbe",create,destroy,onTransact);
    if(argv[1][0]=='s'){
        AIBinder *b=AIBinder_new(cls,nullptr);
        binder_status_t rc=add(b,argv[2]);
        printf("FD_TEST_REGISTER=%d\n",rc);fflush(stdout);
        if(rc!=STATUS_OK)return 1;
        join();
        return 0;
    }
    AIBinder *b=nullptr;
    for(int i=0;i<30&&!b;i++){
        b=check(argv[2]);
        if(!b)usleep(100000);
    }
    if(!b||!AIBinder_associateClass(b,cls))return 3;

    const uint32_t formats[]={0x23,0x22,0x21};
    for(auto f:formats){
        AHardwareBuffer_Desc d{};
        d.width=f==0x21?1048576:640;d.height=f==0x21?1:480;
        d.layers=1;d.format=f;
        d.usage=AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN|AHARDWAREBUFFER_USAGE_CPU_READ_OFTEN;
        if(f==0x22)d.usage|=AHARDWAREBUFFER_USAGE_GPU_SAMPLED_IMAGE|0x20000;
        AHardwareBuffer*h=nullptr;
        const int alloc=AHardwareBuffer_allocate(&d,&h);
        if(alloc||!h){printf("alloc fmt=%#x rc=%d\n",f,alloc);continue;}
        auto handle=get_handle(h);
        if(!handle||handle->ver!=12||handle->numfds<1||handle->numfds>kNum)return 5;
        AParcel *in=nullptr,*out=nullptr;
        if(AIBinder_prepareTransaction(b,&in)!=STATUS_OK)return 6;
        if(AHardwareBuffer_writeToParcel(h,in)!=STATUS_OK)return 7;
        binder_status_t rc=AIBinder_transact(b,FIRST_CALL_TRANSACTION,&in,&out,0);
        if(rc!=STATUS_OK){printf("FD_TEST_TX=%d\n",rc);return 8;}
        int32_t nf=0,w=0,hh=0,fmt=0;
        if(AParcel_readInt32(out,&nf)!=STATUS_OK||AParcel_readInt32(out,&w)!=STATUS_OK||
           AParcel_readInt32(out,&hh)!=STATUS_OK||AParcel_readInt32(out,&fmt)!=STATUS_OK||
           nf!=handle->numfds||uint32_t(w)!=d.width||uint32_t(hh)!=d.height||uint32_t(fmt)!=d.format)return 13;
        for(int i=0;i<handle->numfds;i++){
            int64_t n=0;int32_t ds=0;
            if(AParcel_readInt64(out,&n)!=STATUS_OK||AParcel_readInt32(out,&ds)!=STATUS_OK)return 9;
            const auto local=len(handle->data[i]);
            const auto local_sync=sync_buf(handle->data[i]);
            printf("fmt=%#x plane-fd=%d local=%ld/%d remote=%lld/%d\n",f,i,local,local_sync,(long long)n,ds);
            if(local!=n||local_sync!=ds)return 10;
        }
        AParcel_delete(out);
        AHardwareBuffer_release(h);
    }
    AIBinder_decStrong(b);
    puts("AHB_TEST_BINDER_OK");
}
