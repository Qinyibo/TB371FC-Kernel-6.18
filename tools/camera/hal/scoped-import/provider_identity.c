// SPDX-License-Identifier: GPL-2.0-only
#define _GNU_SOURCE
#include <grp.h>
#include <sys/types.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
int main(int argc,char **argv){
 const int check=argc==2&&!strcmp(argv[1],"--probe");
 if(argc>1&&!check)return 2;
 const gid_t groups[]={1005,1006,1004,1026,2907};
 if(getuid()!=0||setgroups(sizeof(groups)/sizeof(*groups),groups)||
    setresgid(1047,1047,1047)||setresuid(1047,1047,1047)){
    perror("camera provider credentials"); return 3;
 }
 if(check){
   char *const a[]={(char *)"/system/bin/id",NULL};
   execv(a[0],a);
   perror("id");return 4;
 }
 static const char path[]="/vendor/bin/hw/android.hardware.camera.provider@2.4-service_64";
 if(setenv("LD_PRELOAD","/vendor/lib64/hw/camera.qcom.so",1))return 5;
 char *const a[]={(char *)path,NULL};
 execv(path,a);
 perror("camera provider");return 6;
}
