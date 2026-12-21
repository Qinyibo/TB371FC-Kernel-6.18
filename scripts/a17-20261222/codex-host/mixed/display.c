// SPDX-License-Identifier: Apache-2.0
// Only query standard DRM properties. Atomic capability is per-file.
#include <android/log.h>
#include <android/api-level.h>
#include <drm/drm.h>
#include <drm/drm_fourcc.h>
#include <android/hardware_buffer.h>
#include <errno.h>
#include <fcntl.h>
#include <jni.h>
#include <stdint.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#define LOG(...) __android_log_print(ANDROID_LOG_INFO,"TurnipRun",__VA_ARGS__)
static int properties(int fd,uint32_t id,uint32_t type) {
    uint32_t props[96];
    uint64_t values[96];
    struct drm_mode_obj_get_properties q={.obj_id=id,.obj_type=type,.props_ptr=(uintptr_t)props,.prop_values_ptr=(uintptr_t)values,.count_props=96};
    if(ioctl(fd,DRM_IOCTL_MODE_OBJ_GETPROPERTIES,&q)<0)return errno;
    if(q.count_props>96)return EOVERFLOW;
    const char *names[]={"ACTIVE","GAMMA_LUT","GAMMA_LUT_SIZE","DEGAMMA_LUT","DEGAMMA_LUT_SIZE","CTM","HDR_OUTPUT_METADATA","Colorspace","max bpc","EDID","HDR_PANEL_METADATA","LOG_GAMMA_LUT","CRTC_ID","COLOR_PIPELINE","COLOR_ENCODING","COLOR_RANGE"};
    unsigned found=0;
    for(unsigned i=0;i<q.count_props;i++){
        struct drm_mode_get_property p={.prop_id=props[i]};
        if(ioctl(fd,DRM_IOCTL_MODE_GETPROPERTY,&p)<0)return errno;
        for(unsigned k=0;k<sizeof(names)/sizeof(names[0]);k++){
            if(!strcmp(p.name,names[k])){
                if(type!=DRM_MODE_OBJECT_PLANE || k==13)
                    LOG("KMS id=%u key=%s value=%llu",id,names[k],(unsigned long long)values[i]);
                found|=1u<<k;
            }
        }
    }
    LOG("KMS %s id=%u count=%u mask=%x",type==DRM_MODE_OBJECT_CRTC?"CRTC":type==DRM_MODE_OBJECT_PLANE?"plane":"connector",id,q.count_props,found);
    return 0;
}
JNIEXPORT jint JNICALL Java_org_example_tucheck_r6_DriverRun_display(JNIEnv *env,jclass cls) {
    (void)env;(void)cls;
    int fd=open("/dev/dri/card0",O_RDONLY|O_CLOEXEC);
    if(fd<0)return errno;
    int err=0;
    uint32_t crtc[16],conn[32];
    struct drm_set_client_cap cap={.capability=DRM_CLIENT_CAP_ATOMIC,.value=1};
    struct drm_mode_card_res res={.crtc_id_ptr=(uintptr_t)crtc,.count_crtcs=16,.connector_id_ptr=(uintptr_t)conn,.count_connectors=32};
    if(ioctl(fd,DRM_IOCTL_SET_CLIENT_CAP,&cap)<0||ioctl(fd,DRM_IOCTL_MODE_GETRESOURCES,&res)<0)err=errno;
    if(!err &&(res.count_crtcs>16||res.count_connectors>32))err=EOVERFLOW;
    for(unsigned i=0;!err&&i<res.count_crtcs;i++)err=properties(fd,crtc[i],DRM_MODE_OBJECT_CRTC);
    for(unsigned i=0;!err&&i<res.count_connectors;i++)err=properties(fd,conn[i],DRM_MODE_OBJECT_CONNECTOR);
    uint32_t plane[64];
    struct drm_mode_get_plane_res planes={.plane_id_ptr=(uintptr_t)plane,.count_planes=64};
    if(!err&&ioctl(fd,DRM_IOCTL_MODE_GETPLANERESOURCES,&planes)<0)err=errno;
    if(!err&&planes.count_planes>64)err=EOVERFLOW;
    for(unsigned i=0;!err&&i<planes.count_planes;i++){
        err=properties(fd,plane[i],DRM_MODE_OBJECT_PLANE);
        if(err)break;
        uint32_t formats[128];
        struct drm_mode_get_plane p={.plane_id=plane[i],.count_format_types=128,.format_type_ptr=(uintptr_t)formats};
        if(ioctl(fd,DRM_IOCTL_MODE_GETPLANE,&p)<0){err=errno;break;}
        if(p.count_format_types>128){err=EOVERFLOW;break;}
        const uint32_t types[]={DRM_FORMAT_ABGR8888, DRM_FORMAT_ABGR2101010, DRM_FORMAT_XBGR2101010,
            DRM_FORMAT_ARGB2101010,DRM_FORMAT_XRGB2101010,DRM_FORMAT_P010,DRM_FORMAT_NV12};
        int found[7]={0};
        for(unsigned j=0;j<p.count_format_types;j++)for(unsigned k=0;k<7;k++)if(formats[j]==types[k])found[k]=1;
        LOG("PLANE id=%u active=%d total=%u AB24=%d AB30=%d XB30=%d AR30=%d XR30=%d P010=%d NV12=%d",
            plane[i],!!p.crtc_id,p.count_format_types,found[0],found[1],found[2],found[3],found[4],found[5],found[6]);
    }
    AHardwareBuffer_Desc d={.width=1840,.height=2944,.layers=1,.format=AHARDWAREBUFFER_FORMAT_R10G10B10A2_UNORM,
        .usage=AHARDWAREBUFFER_USAGE_GPU_COLOR_OUTPUT|AHARDWAREBUFFER_USAGE_GPU_SAMPLED_IMAGE|AHARDWAREBUFFER_USAGE_COMPOSER_OVERLAY};
    AHardwareBuffer *buf=NULL;
    int alloc=AHardwareBuffer_allocate(&d,&buf);
    if(!alloc) { AHardwareBuffer_describe(buf,&d); AHardwareBuffer_release(buf); }
    LOG("ALLOC fmt=%u dimensions=%ux%u stride=%u result=%d",d.format,d.width,d.height,d.stride,alloc);
    if(!err) {
        cap.capability=DRM_CLIENT_CAP_PLANE_COLOR_PIPELINE;
        int ret=ioctl(fd,DRM_IOCTL_SET_CLIENT_CAP,&cap);
        LOG("KMS_COLOR_CAP result=%d errno=%d",ret,ret<0?errno:0);
        if(!ret)for(unsigned i=0;!err&&i<planes.count_planes;i++)err=properties(fd,plane[i],DRM_MODE_OBJECT_PLANE);
    }
    close(fd);
    return err;
}
