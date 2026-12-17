// A bounded rear-camera health check. No pixels are read or persisted.
#include <errno.h>
#include <fcntl.h>
#include <linux/media.h>
#include <linux/v4l2-subdev.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <unistd.h>
#define N 128
#define L 128
#define REQUIRE(c,msg) do {if(!(c)){fprintf(stderr,"%s (errno=%d)\n",msg,errno); return 1;}}while(0)
static struct media_entity_desc es[N];
static struct media_link_desc ls[N][L];
static int count;
static int open_entity(int i,int video) {
 char path[80]; struct stat st;
 for(int j=0;j<128;j++){
  snprintf(path,sizeof path,video?"/dev/video%d":"/dev/v4l-subdev%d",j);
  if(!stat(path,&st)&&major(st.st_rdev)==es[i].dev.major&&minor(st.st_rdev)==es[i].dev.minor)
   return open(path,O_RDWR|O_NONBLOCK|O_CLOEXEC);
 }
 return -1;
}
static int idx(unsigned id){for(int i=0;i<count;i++)if(es[i].id==id)return i;return -1;}
int main(int argc,char **argv){
 if(argc<2||argc>3){fprintf(stderr,"usage: %s /dev/mediaX [exact-video-entity]\n",argv[0]);return 2;}
 int m=open(argv[1],O_RDWR|O_CLOEXEC),sensor=-1;
 REQUIRE(m>=0,"open media");
 unsigned last=0;
 for(;count<N;count++){
  es[count].id=last|MEDIA_ENT_ID_FLAG_NEXT;
  if(ioctl(m,MEDIA_IOC_ENUM_ENTITIES,&es[count])<0){REQUIRE(errno==EINVAL,"enum entity");break;}
  last=es[count].id;
  printf("entity %u %s %u:%u\n",last,es[count].name,es[count].dev.major,es[count].dev.minor);
  if(strstr(es[count].name,"s5k4h7")){REQUIRE(sensor<0,"multiple s5k4h7");sensor=count;}
 }
 REQUIRE(count<N && sensor>=0,"no unique rear sensor");
 for(int i=0;i<count;i++){
  struct media_pad_desc pads[N]={0};
  struct media_links_enum le={.entity=es[i].id,.pads=pads,.links=ls[i]};
  REQUIRE(es[i].pads<=N&&es[i].links<=L,"links limit");
  REQUIRE(!ioctl(m,MEDIA_IOC_ENUM_LINKS,&le),"enum links");
 }
 if(argc==2)return 0;
 int dest=-1;
 for(int i=0;i<count;i++)if(!strcmp(es[i].name,argv[2]))dest=i;
 REQUIRE(dest>=0&&dest!=sensor,"missing requested video");
 int prev[N],via[N],q[N],a=0,b=0;
 for(int i=0;i<count;i++)prev[i]=-1;
 prev[sensor]=sensor;q[b++]=sensor;
 while(a<b){
  int k=q[a++];
  for(int j=0;j<es[k].links;j++){
   struct media_link_desc *e=&ls[k][j];
   if(e->source.entity!=es[k].id)continue;
   int h=idx(e->sink.entity);
   if(h>=0&&prev[h]<0){prev[h]=k;via[h]=j;q[b++]=h;}
  }
 }
 REQUIRE(prev[dest]>=0,"no physical sensor-to-video route");
 int chain[N],len=0;
 for(int i=dest;i!=sensor;i=prev[i])chain[len++]=i;
 int sf=open_entity(sensor,0);REQUIRE(sf>=0,"open rear subdev");
 struct v4l2_subdev_format fmt={.which=V4L2_SUBDEV_FORMAT_ACTIVE,
  .pad=ls[sensor][via[chain[len-1]]].source.index};
 REQUIRE(!ioctl(sf,VIDIOC_SUBDEV_G_FMT,&fmt),"rear G_FMT");
 struct v4l2_mbus_framefmt pixel=fmt.format;
 close(sf);
 for(int p=len-1;p>=0;p--){
  int k=chain[p],j=prev[k];
  struct media_link_desc link=ls[j][via[k]];
  printf("route %s:%u -> %s:%u\n",es[j].name,link.source.index,es[k].name,link.sink.index);
  if(!(link.flags&MEDIA_LNK_FL_ENABLED)){
   link.flags|=MEDIA_LNK_FL_ENABLED;
   REQUIRE(!ioctl(m,MEDIA_IOC_SETUP_LINK,&link),"setup link");
  }
  if(k==dest)continue;
  int h=open_entity(k,0);REQUIRE(h>=0,"open pipeline subdev");
  fmt.pad=link.sink.index;fmt.format=pixel;
  REQUIRE(!ioctl(h,VIDIOC_SUBDEV_S_FMT,&fmt),"pipeline sink S_FMT");
  REQUIRE(fmt.format.code==pixel.code&&fmt.format.width==pixel.width&&fmt.format.height==pixel.height,"pipeline sink changed Bayer format");
  fmt.pad=ls[k][via[chain[p-1]]].source.index;fmt.format=pixel;
  REQUIRE(!ioctl(h,VIDIOC_SUBDEV_S_FMT,&fmt),"pipeline source S_FMT");
  REQUIRE(fmt.format.code==pixel.code&&fmt.format.width==pixel.width&&fmt.format.height==pixel.height,"pipeline source changed Bayer format");
  close(h);
 }
 unsigned fourcc;
 switch(pixel.code){
 case MEDIA_BUS_FMT_SBGGR10_1X10:fourcc=V4L2_PIX_FMT_SBGGR10P;break;
 case MEDIA_BUS_FMT_SGBRG10_1X10:fourcc=V4L2_PIX_FMT_SGBRG10P;break;
 case MEDIA_BUS_FMT_SGRBG10_1X10:fourcc=V4L2_PIX_FMT_SGRBG10P;break;
 case MEDIA_BUS_FMT_SRGGB10_1X10:fourcc=V4L2_PIX_FMT_SRGGB10P;break;
 default: fprintf(stderr,"unknown Bayer code %x\n",pixel.code);return 1;
 }
 int v=open_entity(dest,1);REQUIRE(v>=0,"open VFE video");
 enum v4l2_buf_type type=V4L2_BUF_TYPE_VIDEO_CAPTURE_MPLANE;
 struct v4l2_format vf={.type=type,.fmt.pix_mp={.width=pixel.width,.height=pixel.height,.pixelformat=fourcc,.field=V4L2_FIELD_NONE}};
 REQUIRE(!ioctl(v,VIDIOC_S_FMT,&vf),"video S_FMT");
 REQUIRE(vf.fmt.pix_mp.pixelformat==fourcc&&vf.fmt.pix_mp.width==pixel.width&&vf.fmt.pix_mp.height==pixel.height&&vf.fmt.pix_mp.num_planes==1,"unexpected video format");
 struct v4l2_requestbuffers req={.count=4,.type=type,.memory=V4L2_MEMORY_MMAP};
 REQUIRE(!ioctl(v,VIDIOC_REQBUFS,&req)&&req.count>=3&&req.count<=4,"reqbufs");
 for(unsigned i=0;i<req.count;i++){
  struct v4l2_plane plane={0};
  struct v4l2_buffer vb={.type=type,.memory=V4L2_MEMORY_MMAP,.index=i,.length=1,.m.planes=&plane};
  REQUIRE(!ioctl(v,VIDIOC_QBUF,&vb),"qbuf");
 }
 REQUIRE(!ioctl(v,VIDIOC_STREAMON,&type),"streamon");
 unsigned prevseq=0;
 for(int i=0;i<3;i++){
  struct pollfd fd={.fd=v,.events=POLLIN};
  REQUIRE(poll(&fd,1,2500)>0&&(fd.revents&POLLIN),"frame poll");
  struct v4l2_plane plane={0};
  struct v4l2_buffer vb={.type=type,.memory=V4L2_MEMORY_MMAP,.length=1,.m.planes=&plane};
  REQUIRE(!ioctl(v,VIDIOC_DQBUF,&vb),"dqbuf");
  REQUIRE(!(vb.flags&V4L2_BUF_FLAG_ERROR)&&plane.bytesused&&(i==0||vb.sequence>prevseq),"frame integrity");
  prevseq=vb.sequence;
  printf("frame %u bytes=%u\n",vb.sequence,plane.bytesused);
  REQUIRE(!ioctl(v,VIDIOC_QBUF,&vb),"requeue");
 }
 REQUIRE(!ioctl(v,VIDIOC_STREAMOFF,&type),"streamoff");
 close(v);close(m);
 printf("REAR_3_RAW10_FRAMES_OK %ux%u\n",pixel.width,pixel.height);
 return 0;
}
