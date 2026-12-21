/* Standalone, no display surface or UI. Capability query and deterministic GPU readbacks. */
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define CK(x) do{if(!(x)){fprintf(stderr,"failed line %d: %s\n",__LINE__,#x); exit(1);}}while(0)
#define VK(x) do{VkResult r=(x);if(r!=VK_SUCCESS){fprintf(stderr,"VkResult %d at %s\n",r,#x);exit(2);}}while(0)
#define VER(x) VK_VERSION_MAJOR(x),VK_VERSION_MINOR(x),VK_VERSION_PATCH(x)
enum {S=128,N=S*S};
static void gles(void) {
 EGLDisplay e=eglGetDisplay(EGL_DEFAULT_DISPLAY);
 CK(e!=EGL_NO_DISPLAY && eglInitialize(e,NULL,NULL));
 EGLint a[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RED_SIZE,8,EGL_BLUE_SIZE,8,EGL_GREEN_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
 EGLConfig c; EGLint n;
 CK(eglChooseConfig(e,a,&c,1,&n)&&n==1);
 EGLint attrs[]={EGL_WIDTH,S,EGL_HEIGHT,S,EGL_NONE};
 EGLSurface s=eglCreatePbufferSurface(e,c,attrs); CK(s!=EGL_NO_SURFACE);
 EGLint ctxattrs[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
 EGLContext ctx=eglCreateContext(e,c,EGL_NO_CONTEXT,ctxattrs);
 CK(ctx!=EGL_NO_CONTEXT && eglMakeCurrent(e,s,s,ctx));
 printf("GL %s %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
 glDisable(GL_DITHER);glEnable(GL_SCISSOR_TEST);
 uint8_t *buf=malloc(N*4);CK(buf);
 for(int k=0;k<4;k++){
  for(int i=0;i<16;i++){
   int b=i+k;
   glScissor(i%4*32,i/4*32,32,32);
   glClearColor(b&1,(b>>1)&1,(b>>2)&1,1);glClear(GL_COLOR_BUFFER_BIT);
  }
  glReadPixels(0,0,S,S,GL_RGBA,GL_UNSIGNED_BYTE,buf);CK(glGetError()==GL_NO_ERROR);
  for(int y=0;y<S;y++)for(int x=0;x<S;x++){
   int b=x/32+4*(y/32)+k; int j=4*(x+S*y);
   for(int z=0;z<4;z++)CK(buf[j+z]==(z==3||((b>>z)&1)?255:0));
  }
 }
 free(buf);CK(eglMakeCurrent(e,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT));
 CK(eglDestroyContext(e,ctx)&&eglDestroySurface(e,s)&&eglTerminate(e));
 puts("PASS GLES pbuffer 65536 pixels");
}
static unsigned memtype(VkPhysicalDevice p,unsigned mask,unsigned flags) {
 VkPhysicalDeviceMemoryProperties prop;
 vkGetPhysicalDeviceMemoryProperties(p,&prop);
 for(unsigned i=0;i<prop.memoryTypeCount;i++)
  if((mask&(1U<<i))&&(prop.memoryTypes[i].propertyFlags&flags)==flags)return i;
 exit(3);
}
static void vulkan(void) {
 uint32_t ver,count=1,index=~0u;
 VK(vkEnumerateInstanceVersion(&ver));
 VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="TB17Probe",.apiVersion=VK_API_VERSION_1_1};
 VkInstanceCreateInfo ic={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
 VkInstance inst;VK(vkCreateInstance(&ic,NULL,&inst));
 VkPhysicalDevice p;VK(vkEnumeratePhysicalDevices(inst,&count,&p));CK(count==1);
 VkPhysicalDeviceProperties pp;vkGetPhysicalDeviceProperties(p,&pp);
 VK(vkEnumerateDeviceExtensionProperties(p,NULL,&count,NULL));
 printf("Vulkan loader %u.%u.%u GPU %s API %u.%u.%u extensions %u\n",VER(ver),pp.deviceName,VER(pp.apiVersion),count);
 int fs[]={37,44,58,64,97,126,1000156003,1000156013};
 for(int i=0;i<8;i++){VkFormatProperties f;vkGetPhysicalDeviceFormatProperties(p,(VkFormat)fs[i],&f);
 printf("fmt %d %u %u %u\n",fs[i],f.bufferFeatures,f.linearTilingFeatures,f.optimalTilingFeatures);}
 VkQueueFamilyProperties q[32];count=32;vkGetPhysicalDeviceQueueFamilyProperties(p,&count,q);
 for(unsigned i=0;i<count;i++)if(q[i].queueFlags&VK_QUEUE_GRAPHICS_BIT){index=i;break;}
 CK(index!=~0u);
 float priority=0.25f;
 VkDeviceQueueCreateInfo qc={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=index,.queueCount=1,.pQueuePriorities=&priority};
 VkDeviceCreateInfo dc={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qc};
 VkDevice dev;VK(vkCreateDevice(p,&dc,NULL,&dev));VkQueue queue;vkGetDeviceQueue(dev,index,0,&queue);
 VkImageCreateInfo ii={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,.imageType=VK_IMAGE_TYPE_2D,.format=VK_FORMAT_R8G8B8A8_UNORM,.extent={S,S,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,.tiling=VK_IMAGE_TILING_OPTIMAL,.usage=VK_IMAGE_USAGE_TRANSFER_SRC_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
 VkImage im;VK(vkCreateImage(dev,&ii,NULL,&im));
 VkMemoryRequirements req;vkGetImageMemoryRequirements(dev,im,&req);
 VkMemoryAllocateInfo mi={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=memtype(p,req.memoryTypeBits,0)};
 VkDeviceMemory m,bm;VK(vkAllocateMemory(dev,&mi,NULL,&m));VK(vkBindImageMemory(dev,im,m,0));
 VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=N*4,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
 VkBuffer b;VK(vkCreateBuffer(dev,&bi,NULL,&b));vkGetBufferMemoryRequirements(dev,b,&req);
 mi.allocationSize=req.size;mi.memoryTypeIndex=memtype(p,req.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
 VK(vkAllocateMemory(dev,&mi,NULL,&bm));VK(vkBindBufferMemory(dev,b,bm,0));
 VkCommandPoolCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=index};
 VkCommandPool pool;VK(vkCreateCommandPool(dev,&pci,NULL,&pool));
 VkCommandBufferAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.commandBufferCount=1};
 VkCommandBuffer cb;VK(vkAllocateCommandBuffers(dev,&ai,&cb));
 VkCommandBufferBeginInfo begin={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
 VK(vkBeginCommandBuffer(cb,&begin));
 VkImageMemoryBarrier tr={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED,.newLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=im,.subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
 vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&tr);
 VkClearColorValue rgb={.float32={0,1,1,1}};
 vkCmdClearColorImage(cb,im,VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&rgb,1,&tr.subresourceRange);
 tr.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;tr.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;tr.oldLayout=tr.newLayout;tr.newLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
 vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&tr);
 VkBufferImageCopy cp={.imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageExtent={S,S,1}};
 vkCmdCopyImageToBuffer(cb,im,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,b,1,&cp);
 VkMemoryBarrier mb={.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
 vkCmdPipelineBarrier(cb,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&mb,0,NULL,0,NULL);
 VK(vkEndCommandBuffer(cb));
 VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cb};
 VkFenceCreateInfo fc={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO}; VkFence fence;VK(vkCreateFence(dev,&fc,NULL,&fence));
 VK(vkQueueSubmit(queue,1,&submit,fence));VK(vkWaitForFences(dev,1,&fence,VK_TRUE,5000000000ULL));
 void *buf;VK(vkMapMemory(dev,bm,0,N*4,0,&buf));
 for(int i=0;i<N;i++)CK(((uint32_t *)buf)[i]==0xffffff00U);
 vkUnmapMemory(dev,bm);vkDestroyFence(dev,fence,NULL);vkDestroyCommandPool(dev,pool,NULL);
 vkDestroyBuffer(dev,b,NULL);vkFreeMemory(dev,bm,NULL);vkDestroyImage(dev,im,NULL);vkFreeMemory(dev,m,NULL);
 vkDestroyDevice(dev,NULL);vkDestroyInstance(inst,NULL);
 puts("PASS Vulkan GPU clear copy fence readback 16384 pixels");
}
int main(void){setbuf(stdout,NULL);vulkan();gles();return 0;}
