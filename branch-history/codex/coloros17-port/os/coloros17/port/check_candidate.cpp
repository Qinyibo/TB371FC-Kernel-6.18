// Standalone arm64 diagnostic for the pinned C17 libvintf. Uses the exported
// VintfObject builder with a read-only FileSystem rooted at ./candidate.
// The host's partial NDK has no sysroot. Restrict the ABI surface to libc++'s
// arm64 string, C17 FileSystem virtuals, and owning return value convention.
using Size = unsigned long;
extern "C" {
int getuid();
int setgroups(Size,const unsigned*);
int setgid(unsigned);
int setuid(unsigned);
int dprintf(int, const char*, ...);
void _exit(int) __attribute__((noreturn));
void *dlopen(const char*,int);
void *dlsym(void*,const char*);
const char *dlerror();
Size strlen(const char*);
char *strstr(const char*,const char*);
}
static void *lib;
template<class T> T symbol(const char *name) {
    auto p = dlsym(lib,name);
    if (!p) {dprintf(2,"%s\n",dlerror()); _exit(2);}
    return reinterpret_cast<T>(p);
}
struct Text {
    Size words[3]{};
    const char *view() const {
        return words[0]&1 ? reinterpret_cast<const char*>(words[2])
                          : reinterpret_cast<const char*>(words)+1;
    }
};
extern "C" void initText(Text*,const char*,Size) asm("_ZNSt3__112basic_stringIcNS_11char_traitsIcEENS_9allocatorIcEEE6__initEPKcm");
extern "C" void appendText(Text*,const char*) asm("_ZNSt3__112basic_stringIcNS_11char_traitsIcEENS_9allocatorIcEEE6appendEPKc");
extern "C" void destroyText(Text*) asm("_ZNSt3__112basic_stringIcNS_11char_traitsIcEENS_9allocatorIcEEED1Ev");
using Op = int(*)(const void*,const Text&,void*,Text*);
static Op fetchFile, listDir, modified;
static unsigned reads;
struct CandidateFS {
    virtual ~CandidateFS() = default;
    virtual int fetch(const Text& path,void* out,Text* error) const {return call(fetchFile,path,out,error);}
    virtual int list(const Text& path,void* out,Text* error) const {return call(listDir,path,out,error);}
    virtual int time(const Text& path,void* out,Text* error) const {return call(modified,path,out,error);}
    int call(Op op,const Text& path,void *out,Text* error) const {
        auto p = path.view();
        if(!p || *p!='/' || strstr(p,"..")) return -22;
        Text mapped;
        initText(&mapped,"./candidate",11);
        appendText(&mapped,p);
        int status = op(this,mapped,out,error);
        if (!status && op==fetchFile) ++reads;
        dprintf(1,"FS %d %s\n",status,p);
        destroyText(&mapped);
        return status;
    }
};
// Non-trivial destructors select the indirect C++ return convention on AArch64.
// Short-lived process retains the object until exit.
struct Owner { void* ptr; ~Owner(){} };
extern "C" void _start() {
    if(getuid()==0 && (setgroups(0,nullptr)||setgid(2000)||setuid(2000))) _exit(4);
    if(getuid()!=2000) _exit(4);
    dprintf(1,"probe_uid=%d\n",getuid());
    lib=dlopen("./libvintf.so",2);
    if(!lib){dprintf(2,"%s\n",dlerror());_exit(2);}
    fetchFile=symbol<Op>("_ZNK7android5vintf7details14FileSystemImpl5fetchERKNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEEPS9_SC_");
    listDir=symbol<Op>("_ZNK7android5vintf7details14FileSystemImpl9listFilesERKNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEEPNS3_6vectorIS9_NS7_IS9_EEEEPS9_");
    modified=symbol<Op>("_ZNK7android5vintf7details14FileSystemImpl12modifiedTimeERKNSt3__112basic_stringIcNS3_11char_traitsIcEENS3_9allocatorIcEEEEP8timespecPS9_");
    auto ctor=symbol<void(*)(void*)>("_ZN7android5vintf11VintfObject7BuilderC1Ev");
    auto setfs=symbol<void*(*)(void*,Owner&&)>("_ZN7android5vintf7details18VintfObjectBuilder13setFileSystemEONSt3__110unique_ptrINS0_10FileSystemENS3_14default_deleteIS5_EEEE");
    auto build=symbol<Owner(*)(void*)>("_ZN7android5vintf7details18VintfObjectBuilder13buildInternalEv");
    auto check=symbol<int(*)(void*,Text*,int)>("_ZN7android5vintf11VintfObject18checkCompatibilityEPNSt3__112basic_stringIcNS2_11char_traitsIcEENS2_9allocatorIcEEEENS0_10CheckFlags4TypeE");
    alignas(16) unsigned char builder[128]{};
    ctor(builder);
    setfs(builder,Owner{new CandidateFS});
    Owner obj=build(builder);
    if(!obj.ptr) _exit(3);
#ifdef C17_JNI_ONLY
    // Exact flags from this donor's libvintf_jni, checked on the host.
    Text jni;
    int rc=check(obj.ptr,&jni,-6);
    dprintf(1,"jni_status=%d %s\nreads=%u\n",rc,jni.view(),reads);
    _exit(rc||!reads?1:0);
#else
    Text first,second;
    int base=check(obj.ptr,&first,0);
    dprintf(1,"manifest_status=%d %s\n",base,first.view());
    int full=check(obj.ptr,&second,~1);
    dprintf(1,"runtime_status=%d %s\nreads=%u\n",full,second.view(),reads);
    Text third;
    int all=check(obj.ptr,&third,~0);
    dprintf(1,"all_flags_status=%d %s\n",all,third.view());
    _exit(base||full||all||!reads?1:0);
#endif
}
