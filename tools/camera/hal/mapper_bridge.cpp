// SPDX-License-Identifier: GPL-2.0-only
#include <stddef.h>
#include <android/hardware/graphics/mapper/IMapper.h>
#include <android/log.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <poll.h>
#include <sys/stat.h>
#include <unistd.h>
#include <array>
#include <cstring>

extern "C" {
struct TbBuffer {
    const void *token;
    unsigned char *y, *uv;
    size_t stride, uv_stride, blob_size;
    int vu, rgba;
};
}
namespace {
constexpr char ns[]="android.hardware.graphics.common.StandardMetadataType";
enum { WIDTH=3, HEIGHT=4, FOURCC=7, MODIFIER=8, ALLOCATION=10, PLANES=15 };
constexpr uint32_t fourcc(char a,char b,char c,char d) {
    return uint32_t(a)|(uint32_t(b)<<8)|(uint32_t(c)<<16)|(uint32_t(d)<<24);
}
AIMapper *mapper() {
    static AIMapper *m=[]{
        void *so=dlopen("/vendor/lib64/hw/mapper.minigbm.so",RTLD_NOW|RTLD_LOCAL);
        if(!so) { __android_log_print(ANDROID_LOG_ERROR,"tb371fc_mapper","dlopen: %s",dlerror()); return (AIMapper *)nullptr; }
        auto load=reinterpret_cast<decltype(&AIMapper_loadIMapper)>(dlsym(so,"AIMapper_loadIMapper"));
        AIMapper *out=nullptr;
        if(!load || load(&out)!=AIMAPPER_ERROR_NONE || !out || int(out->version)<5) return (AIMapper *)nullptr;
        return out;
    }();
    return m;
}
struct Reader {
    std::array<unsigned char,4096> buf{};
    size_t n=0,p=0;
    template<class T> bool read(T &v) {
        if(sizeof(T)>n-p) return false;
        memcpy(&v,buf.data()+p,sizeof(T)); p+=sizeof(T); return true;
    }
    bool skipString() {
        uint64_t l=0;
        if(!read(l)||l>n-p) return false;
        p+=l; return true;
    }
    bool get(AIMapper *m,buffer_handle_t h,int64_t tag) {
        const int rc=m->v5.getStandardMetadata(h,tag,buf.data(),buf.size());
        if(rc<0||size_t(rc)>buf.size()) return false;
        n=rc; p=0;
        uint64_t l=0;
        int64_t seen=0;
        if(!read(l)||l!=sizeof(ns)-1||l>n-p||memcmp(buf.data()+p,ns,l)) return false;
        p+=l;
        return read(seen)&&seen==tag;
    }
};
template<class T> bool scalar(AIMapper *m,buffer_handle_t h,int tag,T &v) {
    Reader r;return r.get(m,h,tag)&&r.read(v)&&r.p==r.n;
}
struct Plane { uint64_t off,bits,stride,w,h,len,sx,sy; };
bool planes(AIMapper *m,buffer_handle_t h,std::array<Plane,3> &out,uint64_t &count) {
    Reader r;
    if(!r.get(m,h,PLANES)||!r.read(count)||count==0||count>out.size())return false;
    for(size_t j=0;j<count;++j) {
        uint64_t count2=0,v=0;
        if(!r.read(count2)||count2>8)return false;
        for(size_t k=0;k<count2;++k) {
            if(!r.skipString()||!r.read(v)||!r.read(v)||!r.read(v))return false;
        }
        auto &a=out[j];
        if(!r.read(a.off)||!r.read(a.bits)||!r.read(a.stride)||!r.read(a.w)||
           !r.read(a.h)||!r.read(a.len)||!r.read(a.sx)||!r.read(a.sy))return false;
    }
    return r.p==r.n;
}
bool span(const Plane &p,uint64_t cap,uint64_t bytes,uint64_t lines) {
    return p.stride>=bytes&&p.stride<=65536&&lines>0&&lines<=4096&&p.h>=lines&&
           p.off<=cap&&p.len<=cap-p.off&&p.len>=p.stride*(lines-1)+bytes;
}
}
extern "C" bool tb_lock(const void *raw,unsigned w,unsigned h,bool blob,TbBuffer *out) {
    AIMapper *m=mapper();
    if(!m||!raw||!out||!w||!h||w>4096||h>4096)return false;
    buffer_handle_t token=nullptr;
    if(m->v5.importBuffer(static_cast<const native_handle_t *>(raw),&token)||!token)return false;
    uint64_t aw=0,ah=0,alloc=0,modifier=~0ULL,count=0;
    uint32_t f=0;
    std::array<Plane,3> p{};
    auto reject=[&] {
        __android_log_print(ANDROID_LOG_WARN,"tb371fc_mapper",
           "reject %ux%u blob=%d buffer=%llux%llu fmt=%#x mod=%llx planes=%llu",
           w,h,int(blob),(unsigned long long)aw,(unsigned long long)ah,f,
           (unsigned long long)modifier,(unsigned long long)count);
        m->v5.freeBuffer(token); return false;
    };
    if(!scalar(m,token,WIDTH,aw)||!scalar(m,token,HEIGHT,ah)||!scalar(m,token,ALLOCATION,alloc)||
       !scalar(m,token,MODIFIER,modifier)||modifier!=0||!scalar(m,token,FOURCC,f)||
       !planes(m,token,p,count)||!alloc||alloc>64*1024*1024||p[0].off)return reject();
    if(blob) {
        if(count!=1||ah!=1||aw<2048||aw>alloc||aw>p[0].len||aw>32*1024*1024)return reject();
    } else {
        if(aw!=w||ah!=h)return reject();
        const bool nv=(f==fourcc('N','V','1','2')||f==fourcc('N','V','2','1'));
        const bool rgb=(f==fourcc('A','B','2','4')||f==fourcc('X','B','2','4'));
        if(nv) {
            if(((w|h)&1)||count!=2||p[0].bits!=8||p[1].bits!=16||
               p[1].off<p[0].stride*(h-1)+w||!span(p[0],alloc,w,h)||!span(p[1],alloc,w,h/2))
                return reject();
        } else if(!rgb||count!=1||p[0].bits!=32||!span(p[0],alloc,w*4,h))return reject();
    }
    void *data=nullptr;
    ARect rect{0,0,int32_t(aw),int32_t(ah)};
    if(m->v5.lock(token,0x30,rect,-1,&data)||!data)return reject();
    auto *b=static_cast<unsigned char *>(data);
    *out={token,b,blob||count==1?nullptr:b+p[1].off,p[0].stride,p[1].stride,
          blob?aw:0,int(f==fourcc('N','V','2','1')),int(!blob&&count==1)};
    return true;
}
extern "C" bool tb_unlock(TbBuffer *buf,int *out_fence) {
    AIMapper *m=mapper();
    if(!m||!buf||!buf->token||!out_fence)return false;
    auto h=static_cast<buffer_handle_t>(buf->token);
    int fence=-1;
    int rc=m->v5.unlock(h,&fence);
    const int fr=m->v5.freeBuffer(h);
    buf->token=nullptr;
    *out_fence=fence;
    return !rc&&!fr;
}
