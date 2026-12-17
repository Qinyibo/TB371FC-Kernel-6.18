// SPDX-License-Identifier: GPL-2.0-only
#include <stddef.h>
#include "cros_gralloc_handle.h"
#include <linux/dma-buf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <new>
#include <cerrno>
#include <atomic>
extern "C" {
struct TbBuffer {
    const void *token;
    unsigned char *y,*uv;
    size_t stride, uv_stride, blob_size;
    int vu,rgba;
};
}
namespace {
enum { E_HANDLE=1,E_FMT=2,E_RANGE=3,E_SYNC=4,E_MAP=5 };
std::atomic<int> last_error{0}, got_version{0},got_fds{0},got_ints{0},got_errno{0};
std::atomic<uint32_t> got_fmt{0},got_w{0},got_h{0},got_planes{0};
std::atomic<uint64_t> got_modifier{0},got_plane{0},got_bytes{0},got_end{0},got_declared{0},got_fstat{0},got_seek{0};
struct Plane {
    void *addr=nullptr;
    size_t size=0;
    int fd=-1;
    bool sync=false;
};
struct Mapping { Plane p[2]; };
constexpr uint32_t fourcc(char a,char b,char c,char d) {
    return uint32_t(a)|(uint32_t(b)<<8)|(uint32_t(c)<<16)|(uint32_t(d)<<24);
}
bool synchronize(int fd,uint64_t flags) {
    dma_buf_sync s{flags};
    for(int i=0;i<5;++i){
        if(ioctl(fd,DMA_BUF_IOCTL_SYNC,&s)==0)return true;
        if(errno!=EAGAIN&&errno!=EINTR)return false;
    }
    return false;
}
bool release(Mapping &m) {
    bool ok=true;
    for(auto &p:m.p){
        if(p.sync&&!synchronize(p.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE))ok=false;
        if(p.addr&&munmap(p.addr,p.size))ok=false;
    }
    return ok;
}
int mapPlane(const cros_gralloc_handle &h,unsigned i,size_t bytes,Plane &p) {
    const uint64_t end=uint64_t(h.offsets[i])+bytes;
    got_plane=i;got_bytes=bytes;got_end=end;got_declared=h.sizes[i];
    if(h.fds[i]<0||!bytes||end>64*1024*1024)return 31;
    struct stat st{};
    if(fstat(h.fds[i],&st)||st.st_size<0)return 32;
    got_fstat=st.st_size;
    uint64_t verified_size=uint64_t(st.st_size);
    got_seek=0;
    if(verified_size<end) {
        const off_t n=lseek(h.fds[i],0,SEEK_END);
        if(n>=0) {
            got_seek=uint64_t(n);
            lseek(h.fds[i],0,SEEK_SET);
            if(uint64_t(n)>verified_size)verified_size=uint64_t(n);
        }
    }
    if(verified_size<end)return 33;
    if(h.sizes[i] && bytes>h.sizes[i])return 34;
    p.fd=h.fds[i];p.size=end;
    // A successful DMA-BUF sync also rejects arbitrary regular files.
    if(!synchronize(p.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE))return E_SYNC;
    p.sync=true;
    void *s=mmap(nullptr,p.size,PROT_READ|PROT_WRITE,MAP_SHARED,p.fd,0);
    if(s==MAP_FAILED)return E_MAP;
    p.addr=s;return 0;
}
}
extern "C" int tb_buffer_error(){return last_error.load();}
extern "C" bool tb_lock(const void *raw,unsigned w,unsigned h,bool blob,TbBuffer *out) {
    auto fail=[](int e){last_error.store(e);got_errno.store(errno);return false;};
    if(!raw||!out||w<2||h<2||w>4096||h>4096)return fail(E_HANDLE);
    auto *g=static_cast<const cros_gralloc_handle *>(raw);
    got_version=g->version;got_fds=g->numFds;got_ints=g->numInts;
    const int words=(sizeof(cros_gralloc_handle)-sizeof(native_handle_t))/sizeof(int);
    if(g->version!=sizeof(native_handle_t)||g->numFds<1||g->numFds>5||
       g->numInts!=words-g->numFds||g->magic!=0xABCDDCBA)return fail(E_HANDLE);
    got_fmt=g->format;got_w=g->width;got_h=g->height;got_planes=g->num_planes;got_modifier=g->format_modifier;
    if(g->format_modifier!=0||!g->num_planes||g->num_planes>2||int(g->num_planes)>g->numFds)return fail(E_FMT);
    const bool nv=g->format==fourcc('N','V','1','2')||g->format==fourcc('N','V','2','1');
    const bool rgb=g->format==fourcc('A','B','2','4')||g->format==fourcc('X','B','2','4');
    size_t sizes[2]{};
    if(blob) {
        if(g->num_planes!=1||g->droid_format!=0x21||g->height!=1||
           g->width<2048||g->width>32*1024*1024)return fail(E_FMT);
        sizes[0]=g->width;
    } else {
        if(g->width!=w||g->height!=h)return fail(E_FMT);
        if(nv) {
            if(((w|h)&1)||g->num_planes!=2||g->strides[0]<w||g->strides[1]<w)return fail(E_FMT);
            sizes[0]=size_t(g->strides[0])*(h-1)+w;
            sizes[1]=size_t(g->strides[1])*(h/2-1)+w;
        } else if(rgb) {
            if(g->num_planes!=1||g->strides[0]<w*4)return fail(E_FMT);
            sizes[0]=size_t(g->strides[0])*(h-1)+w*4;
        } else return fail(E_FMT);
    }
    auto *m=new(std::nothrow) Mapping;
    if(!m)return fail(E_MAP);
    for(unsigned i=0;i<g->num_planes;++i){
        const int rc=mapPlane(*g,i,sizes[i],m->p[i]);
        if(rc){release(*m);delete m;return fail(rc);}
    }
    *out={m,static_cast<unsigned char *>(m->p[0].addr)+g->offsets[0],
        !blob&&nv?static_cast<unsigned char *>(m->p[1].addr)+g->offsets[1]:nullptr,
        g->strides[0],g->strides[1],blob?size_t(g->width):0,
        int(g->format==fourcc('N','V','2','1')),int(!blob&&rgb)};
    return true;
}
extern "C" bool tb_unlock(TbBuffer *out,int *releaseFence) {
    if(!out||!out->token||!releaseFence)return false;
    auto *m=const_cast<Mapping *>(static_cast<const Mapping *>(out->token));
    *releaseFence=-1;out->token=nullptr;
    const bool ok=release(*m);delete m;return ok;
}


#include <stdio.h>
extern "C" void tb_dump_buffer_diag(int fd) {
    dprintf(fd,"TB371FC_BUFFER_DIAG error=%d errno=%d native-version=%d fd-count=%d int-count=%d fourcc=%#x width=%u height=%u planes=%u modifier=%llx\n",
            last_error.load(),got_errno.load(),got_version.load(),got_fds.load(),got_ints.load(),got_fmt.load(),got_w.load(),got_h.load(),got_planes.load(),
            (unsigned long long)got_modifier.load());
    dprintf(fd,"TB371FC_PLANE_DIAG plane=%llu bytes=%llu end=%llu declared=%llu fstat=%llu seek=%llu\n",
            (unsigned long long)got_plane.load(),(unsigned long long)got_bytes.load(),(unsigned long long)got_end.load(),
            (unsigned long long)got_declared.load(),(unsigned long long)got_fstat.load(),(unsigned long long)got_seek.load());
}
