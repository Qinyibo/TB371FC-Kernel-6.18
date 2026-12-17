// SPDX-License-Identifier: GPL-2.0-only
// Camera-provider-scoped diagnostic bridge. Only owns its own CROS clones.
#include "cros_gralloc_handle.h"
#include <android/log.h>
#include <dlfcn.h>
#include <cstdio>
#include <cstdint>
#include <cerrno>
#include <mutex>
#include <unordered_set>
#include <sys/ioctl.h>
#include <linux/dma-buf.h>
#include <sys/stat.h>
#include <unistd.h>
#include <atomic>
namespace {
using H=const native_handle_t*;
using Import=bool(*)(void*,H&);
using Free=void(*)(void*,H);
const char imp[]="_ZN7android8hardware6camera6common4V1_06helper14HandleImporter12importBufferERPK13native_handle";
const char rel[]="_ZN7android8hardware6camera6common4V1_06helper14HandleImporter10freeBufferEPK13native_handle";
std::mutex mu;
std::unordered_set<H> clones;
std::atomic<unsigned> tried{0},accepted{0},rejected{0},released{0};
bool isCros(H h){
    if(!h||h->version!=sizeof(native_handle_t)||h->numFds<1||h->numFds>5||
       h->numInts!=int((sizeof(cros_gralloc_handle)-sizeof(native_handle_t))/sizeof(int))-h->numFds)return false;
    const auto *g=static_cast<const cros_gralloc_handle *>(h);
    return g->magic==0xABCDDCBA && g->num_planes>=1 && g->num_planes<=4 &&
           int(g->num_planes)<=g->numFds;
}
bool check_dma_plane(int fd){
    if(fd<0)return false;
    struct stat st{};
    if(fstat(fd,&st))return false;
    // A DMA-BUF fd supports SEEK_END and exposes a real allocation size.
    const auto n=lseek(fd,0,SEEK_END);
    if(n<1)return false;
    lseek(fd,0,SEEK_SET);
    return true;
}
}
extern "C" __attribute__((visibility("default")))
bool _ZN7android8hardware6camera6common4V1_06helper14HandleImporter12importBufferERPK13native_handle(void *self,H &h) {
    if(!isCros(h)) {
        auto fn=reinterpret_cast<Import>(dlsym(RTLD_NEXT,imp));
        return fn?fn(self,h):false;
    }
    ++tried;
    const auto *g=static_cast<const cros_gralloc_handle *>(h);
    for(unsigned i=0;i<g->num_planes;i++)if(!check_dma_plane(g->fds[i])){
        ++rejected; h=nullptr;
        return false;
    }
    H cloned=native_handle_clone(h);
    if(!cloned){++rejected;h=nullptr;return false;}
    {
        std::lock_guard<std::mutex> lock(mu);
        clones.insert(cloned);
    }
    h=cloned; if(++accepted<=12)__android_log_print(ANDROID_LOG_INFO,"tb371fc_camera","TB371FC_IMPORT_CLONED planes=%u",g->num_planes); return true;
}
extern "C" __attribute__((visibility("default")))
void _ZN7android8hardware6camera6common4V1_06helper14HandleImporter10freeBufferEPK13native_handle(void *self,H h) {
    if(!h)return;
    bool ours=false;
    {
        std::lock_guard<std::mutex> lock(mu);
        ours=clones.erase(h)!=0;
    }
    if(ours){
        native_handle_close(h);
        native_handle_delete(const_cast<native_handle_t *>(h));
        ++released; return;
    }
    auto fn=reinterpret_cast<Free>(dlsym(RTLD_NEXT,rel));
    if(fn)fn(self,h);
}
extern "C" __attribute__((visibility("default")))
void tb371fc_describe_import(int fd) {
    dprintf(fd,"TB371FC_CROS_IMPORT tried=%u accepted=%u rejected=%u released=%u\n",
            tried.load(),accepted.load(),rejected.load(),released.load());
}
