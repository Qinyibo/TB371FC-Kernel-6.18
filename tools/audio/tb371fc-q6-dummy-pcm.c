// SPDX-License-Identifier: Apache-2.0
/* Digital TB371FC bridge only; single caller must serialize the stream lifecycle.
 * Requires the dummy card and all four physical codec DT nodes to be disabled.
 * Not an Android HAL or a physical-speaker implementation.
 */
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
struct pcm;
struct mixer;
struct mixer_ctl;
struct q6_config {
 unsigned channels, rate, period_size, period_count;
 int format;
 unsigned start_threshold, stop_threshold, silence_threshold, silence_size, avail_min;
 unsigned reserved[8];
};
struct tb_q6 {
 void *tiny;
 struct pcm *pcm;
 struct mixer *mixer;
 struct mixer_ctl *route;
 int (*close_pcm)(struct pcm *);
 int (*write_pcm)(struct pcm *,const void *,unsigned);
 void (*close_mixer)(struct mixer *);
 int (*set_value)(struct mixer_ctl *,unsigned,int);
 bool switched;
};
static int equal_file(const char *name,const char *expect) {
 char b[80]={0};
 int fd=open(name,O_RDONLY|O_CLOEXEC);
 if(fd<0)return 0;
 ssize_t n=read(fd,b,sizeof(b)-1);
 close(fd);
 if(n<=0)return 0;
 if(b[n-1]=='\n') b[n-1]=0;
 return strcmp(b,expect)==0;
}
static int guarded_dummy(void) {
 char p[160];
 if(!equal_file("/proc/asound/card0/id","TB371FCTDMDiagn")) return 0;
 for(unsigned a=0x34;a<=0x37;a++){
  snprintf(p,sizeof p,"/sys/firmware/devicetree/base/soc@0/geniqup@8c0000/i2c@884000/tfa98xx@%x/status",a);
  if(!equal_file(p,"disabled"))return 0;
 }
 return 1;
}
void tb_q6_pack_s16(const int16_t *src,int16_t *dst,size_t frames) {
 for(size_t i=0;i<frames;i++){
  dst[4*i]=dst[4*i+2]=src[2*i];
  dst[4*i+1]=dst[4*i+3]=src[2*i+1];
 }
}
void tb_q6_close(struct tb_q6 *h){
 if(!h)return;
 if(h->pcm)h->close_pcm(h->pcm);
 if(h->switched)h->set_value(h->route,0,0);
 if(h->mixer)h->close_mixer(h->mixer);
 if(h->tiny)dlclose(h->tiny);
 free(h);
}
int tb_q6_open_dummy(struct tb_q6 **out) {
 struct mixer *(*mo)(unsigned);
 struct mixer_ctl *(*get)(struct mixer *,const char *);
 int (*old)(struct mixer_ctl *,unsigned);
 struct pcm *(*po)(unsigned,unsigned,unsigned,const struct q6_config *);
 int (*ready)(const struct pcm *);
 const struct q6_config cfg={.channels=4,.rate=48000,.period_size=1440,.period_count=4,.format=0};
 if(!out) return -EINVAL;
 *out=NULL;
 if(!guarded_dummy()) return -EPERM;
 struct tb_q6 *h=calloc(1,sizeof(*h));
 if(!h)return -ENOMEM;
 h->tiny=dlopen("libtinyalsa.so",RTLD_NOW|RTLD_LOCAL);
 if(!h->tiny)goto fail;
 mo=dlsym(h->tiny,"mixer_open");
 get=dlsym(h->tiny,"mixer_get_ctl_by_name");
 old=dlsym(h->tiny,"mixer_ctl_get_value");
 h->set_value=dlsym(h->tiny,"mixer_ctl_set_value");
 h->close_mixer=dlsym(h->tiny,"mixer_close");
 po=dlsym(h->tiny,"pcm_open");
 ready=dlsym(h->tiny,"pcm_is_ready");
 h->close_pcm=dlsym(h->tiny,"pcm_close");
 h->write_pcm=dlsym(h->tiny,"pcm_write");
 if(!mo||!get||!old||!h->set_value||!h->close_mixer||!po||!ready||!h->close_pcm||!h->write_pcm)goto fail;
 h->mixer=mo(0);
 if(!h->mixer)goto fail;
 h->route=get(h->mixer,"PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1");
 if(!h->route||old(h->route,0)!=0||h->set_value(h->route,0,1)!=0)goto fail;
 h->switched=true;
 h->pcm=po(0,0,0,&cfg);
 if(!h->pcm||!ready(h->pcm))goto fail;
 *out=h;return 0;
fail:
 tb_q6_close(h);
 return -EIO;
}
int tb_q6_write_stereo(struct tb_q6 *h,const int16_t *src,size_t frames) {
 int16_t m[480*4];
 if(!h||!h->pcm||(!src&&frames))return -EINVAL;
 if(!guarded_dummy())return -EPERM;
 while(frames){
  unsigned n=(unsigned)(frames>480?480:frames);
  tb_q6_pack_s16(src,m,n);
  if(h->write_pcm(h->pcm,m,n*4*sizeof(*m)))return -EIO;
  frames-=n;src+=2*n;
 }
 return 0;
}
