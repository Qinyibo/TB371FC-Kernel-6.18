/* Read only DRM properties and format IDs. No buffer access, commit, mode change or reprobe. */
#include <sys/ioctl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <drm/drm.h>
#include <drm/drm_fourcc.h>
#define CHECK(x) do { if(!(x)){perror(#x);return 1;} }while(0)
#define GET(q,r) CHECK(ioctl(fd,DRM_IOCTL_MODE_##q,&r)==0)
int main(void){
 FILE *s=fopen("/sys/class/drm/card0-DSI-1/connector_id","r");
 unsigned connector;CHECK(s);CHECK(fscanf(s,"%u",&connector)==1 && connector);fclose(s);
 int fd=open("/dev/dri/card0",O_RDONLY|O_CLOEXEC);CHECK(fd>=0);
 struct drm_set_client_cap cc={.capability=DRM_CLIENT_CAP_ATOMIC,.value=1};
 CHECK(ioctl(fd,DRM_IOCTL_SET_CLIENT_CAP,&cc)==0);
 uint32_t props[128];uint64_t vals[128];
 struct drm_mode_obj_get_properties req={.obj_type=DRM_MODE_OBJECT_CONNECTOR,.obj_id=connector,.props_ptr=(uintptr_t)props,.prop_values_ptr=(uintptr_t)vals,.count_props=128};
 GET(OBJ_GETPROPERTIES,req);CHECK(req.count_props && req.count_props<=128);
 printf("DSI-1 id=%u properties=%u\n",connector,req.count_props);
 unsigned nmax=0,nhdr=0,ncolor=0;
 for(unsigned j=0;j<req.count_props;j++){
  struct drm_mode_get_property item={.prop_id=props[j]};
  GET(GETPROPERTY,item);item.name[sizeof(item.name)-1]=0;
  printf("property %s",item.name);
  if(!strcasecmp(item.name,"max bpc")){
   nmax++; uint64_t lim[2]={0};
   if(item.count_values==2){item.values_ptr=(uintptr_t)lim; item.count_enum_blobs=0;GET(GETPROPERTY,item);
    printf(" range=%llu..%llu",(unsigned long long)lim[0],(unsigned long long)lim[1]);}
   printf(" current=%llu",(unsigned long long)vals[j]);
  }
  if(!strcasecmp(item.name,"HDR_OUTPUT_METADATA")){nhdr++;printf(" set=%d",vals[j]!=0);}
  if(!strcasecmp(item.name,"Colorspace")){ncolor++;printf(" enums=%u current=%llu",item.count_enum_blobs,(unsigned long long)vals[j]);}
  puts("");
 }
 printf("max_bpc=%u HDR_OUTPUT_METADATA=%u Colorspace=%u (presence)\n",nmax,nhdr,ncolor);
 uint32_t ids[128];
 struct drm_mode_get_plane_res planes={.plane_id_ptr=(uintptr_t)ids,.count_planes=128};
 GET(GETPLANERESOURCES,planes);CHECK(planes.count_planes>0 && planes.count_planes<=128);
 unsigned p=0,r=0,y=0;
 for(unsigned j=0;j<planes.count_planes;j++){
  uint32_t fmts[1024]; struct drm_mode_get_plane pl={.plane_id=ids[j],.count_format_types=1024,.format_type_ptr=(uintptr_t)fmts};
  GET(GETPLANE,pl);CHECK(pl.count_format_types<=1024);
  int pv=0,rv=0,yv=0;
  for(unsigned k=0;k<pl.count_format_types;k++){
   uint32_t f=fmts[k];
   pv|=f==DRM_FORMAT_P010;yv|=f==DRM_FORMAT_NV12;
   rv|=f==DRM_FORMAT_XRGB2101010||f==DRM_FORMAT_XBGR2101010||f==DRM_FORMAT_ARGB2101010||f==DRM_FORMAT_ABGR2101010;
  }
  p+=pv;r+=rv;y+=yv;
 }
 printf("All-card planes=%u P010=%u RGB10=%u NV12=%u\n",planes.count_planes,p,r,y);
 close(fd);return 0;
}
