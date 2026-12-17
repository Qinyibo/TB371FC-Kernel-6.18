// Bounded rear-chart RAW10 capture to private tmpfs.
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
#include <sys/mman.h>
#include <stdint.h>
#include <limits.h>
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
 if(argc!=3 && argc!=9){fprintf(stderr,"usage: %s /dev/mediaX [exact-video-entity]\n",argv[0]);return 2;}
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
 REQUIRE(count<N && sensor>=0,"no unique front sensor");
 for(int i=0;i<count;i++){
  struct media_pad_desc pads[N]={0};
  struct media_links_enum le={.entity=es[i].id,.pads=pads,.links=ls[i]};
  REQUIRE(es[i].pads<=N&&es[i].links<=L,"links limit");
  REQUIRE(!ioctl(m,MEDIA_IOC_ENUM_LINKS,&le),"enum links");
 }
 double x0=.46,y0=.46,x1=.54,y1=.54;
 int nx=1,ny=1;
 if(argc==9){
   x0=strtod(argv[3],NULL); y0=strtod(argv[4],NULL);
   x1=strtod(argv[5],NULL); y1=strtod(argv[6],NULL);
   nx=atoi(argv[7]); ny=atoi(argv[8]);
 }
 REQUIRE(x0>=0 && y0>=0 && x1<=1 && y1<=1 && x1>x0 && y1>y0 &&
         nx>=1&&nx<=10&&ny>=1&&ny<=10,"unsafe normalized chart ROI");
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
   if(h>=0 && strstr(es[h].name,"msm_csid") && strcmp(es[h].name,"msm_csid0"))continue;
   if(h>=0&&prev[h]<0){prev[h]=k;via[h]=j;q[b++]=h;}
  }
 }
 REQUIRE(prev[dest]>=0,"no physical sensor-to-video route");
 int chain[N],len=0;
 for(int i=dest;i!=sensor;i=prev[i])chain[len++]=i;
 int front_phy=0;
 for(int i=0;i<len;i++) if(strstr(es[chain[i]].name,"csiphy0"))front_phy=1;
 REQUIRE(front_phy,"expected CSIPHY0");
 int sf=open_entity(sensor,0);REQUIRE(sf>=0,"open front subdev");
 struct v4l2_subdev_format fmt={.which=V4L2_SUBDEV_FORMAT_ACTIVE,
  .pad=ls[sensor][via[chain[len-1]]].source.index};
 REQUIRE(!ioctl(sf,VIDIOC_SUBDEV_G_FMT,&fmt),"front G_FMT");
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
 printf("BAYER_BUS_CODE %x\n",pixel.code); unsigned prevseq=0;
 unsigned stride=vf.fmt.pix_mp.plane_fmt[0].bytesperline;
 printf("STRIDE %u\n",stride);
 for(int i=0;i<3;i++){
  struct pollfd fd={.fd=v,.events=POLLIN};
  REQUIRE(poll(&fd,1,2500)>0&&(fd.revents&POLLIN),"frame poll");
  struct v4l2_plane plane={0};
  struct v4l2_buffer vb={.type=type,.memory=V4L2_MEMORY_MMAP,.length=1,.m.planes=&plane};
  REQUIRE(!ioctl(v,VIDIOC_DQBUF,&vb),"dqbuf");
  REQUIRE(!(vb.flags&V4L2_BUF_FLAG_ERROR)&&plane.bytesused&&(i==0||vb.sequence>prevseq),"frame integrity");
  prevseq=vb.sequence;
  printf("frame %u bytes=%u\n",vb.sequence,plane.bytesused);
  struct v4l2_plane qp={0};
  struct v4l2_buffer qb={.type=type,.memory=V4L2_MEMORY_MMAP,.index=vb.index,.length=1,.m.planes=&qp};
  REQUIRE(!ioctl(v,VIDIOC_QUERYBUF,&qb),"query sample buffer");
  REQUIRE(stride >= pixel.width * 5 / 4 && (uint64_t)stride * pixel.height <= qp.length,"invalid sample bounds");
  uint8_t *p=mmap(NULL,qp.length,PROT_READ,MAP_SHARED,v,qp.m.mem_offset);
  REQUIRE(p!=MAP_FAILED,"sample map");
  if(i==2)for(int row=0;row<ny;row++)for(int col=0;col<nx;col++){
    double cw=(x1-x0)/nx, ch=(y1-y0)/ny;
    unsigned gx0=(unsigned)((x0+(col+0.32)*cw)*pixel.width)/4;
    unsigned gx1=(unsigned)((x0+(col+0.68)*cw)*pixel.width)/4;
    unsigned sy0=(unsigned)((y0+(row+0.32)*ch)*pixel.height)&~1U;
    unsigned sy1=(unsigned)((y0+(row+0.68)*ch)*pixel.height)&~1U;
    uint64_t sums[4]={0}, counts[4]={0}, clips[4]={0};
    for(unsigned y=sy0;y<sy1;y+=2)for(unsigned gx=gx0;gx<gx1;gx++)
      for(unsigned k=0;k<2;k++){
        const uint8_t *u=p+(size_t)(y+k)*stride+gx*5;
        for(unsigned j=0;j<4;j++){
          unsigned site=k*2+(j&1), val=(u[j]<<2)|((u[4]>>(2*j))&3);
          sums[site]+=val;counts[site]++;clips[site]+=val>=1000;
        }
      }
    REQUIRE(counts[0]>=64,"chart area too small");
    printf("PATCH row=%d col=%d G0=%.3f R=%.3f B=%.3f G1=%.3f clips=%llu samples=%llu\n",
       row,col,(double)sums[0]/counts[0],(double)sums[1]/counts[1],
       (double)sums[2]/counts[2],(double)sums[3]/counts[3],
       (unsigned long long)(clips[0]+clips[1]+clips[2]+clips[3]),(unsigned long long)counts[0]);
  }
  if(i==2){
    REQUIRE(plane.data_offset==0 && plane.bytesused >= (uint64_t)stride * pixel.height,"invalid raw payload");
    int out=open("/dev/tb371fc-rear-chart-current.raw10",O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
    REQUIRE(out>=0,"open private raw tmpfs");
    size_t total=(size_t)stride*pixel.height, off=0;
    while(off<total){ssize_t n=write(out,p+off,total-off);if(n<0&&errno==EINTR)continue; REQUIRE(n>0,"write RAW");off+=n;}
    REQUIRE(!close(out),"close RAW");
    printf("RAW10_DUMP %ux%u stride=%u bytes=%zu fourcc=%x\n",pixel.width,pixel.height,stride,total,fourcc);
  }
  munmap(p,qp.length);

  REQUIRE(!ioctl(v,VIDIOC_QBUF,&vb),"requeue");
 }
 REQUIRE(!ioctl(v,VIDIOC_STREAMOFF,&type),"streamoff");
 close(v);close(m);
 printf("REAR_3_RAW10_FRAMES_OK %ux%u\n",pixel.width,pixel.height);
 return 0;
}

