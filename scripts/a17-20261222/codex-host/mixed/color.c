// SPDX-License-Identifier: Apache-2.0
// Test-only shader readback. No audio, permissions, network or system settings.
#include <android/hardware_buffer.h>
#include <android/log.h>
#include <jni.h>
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "color.h"

#define LOG(...) __android_log_print(ANDROID_LOG_INFO,"TurnipRun",__VA_ARGS__)
#define TRY(expr) do { int r_=(expr); if (r_) { LOG("FAIL line=%d code=%d %s",__LINE__,r_,#expr); status=__LINE__; goto done; } } while(0)
#define REQUIRE(cond) do { if (!(cond)) { LOG("FAIL line=%d %s",__LINE__,#cond); status=__LINE__; goto done; } } while(0)
#define ST(t) .sType=VK_STRUCTURE_TYPE_##t
enum {W=128, H=32, N=W*H, RAW=N*3, RGBA=N*16};
static const VkFormat p010=VK_FORMAT_G10X6_B10X6R10X6_2PLANE_420_UNORM_3PACK16;
struct context {
    VkInstance instance;
    VkPhysicalDevice gpu;
    VkDevice d;
    uint32_t family;
    VkQueue q;
    VkCommandPool pool;
    VkCommandBuffer cmd;
    VkShaderModule shader;
    VkPhysicalDeviceMemoryProperties mem;
    VkBuffer buffer;
    VkDeviceMemory backing;
    uint8_t *ptr;
    FILE *out;
};
static int memory_type(struct context *c, uint32_t mask,VkMemoryPropertyFlags need) {
    for (uint32_t i=0;i<c->mem.memoryTypeCount;i++)
        if ((mask&(1u<<i)) && ((c->mem.memoryTypes[i].propertyFlags&need)==need))return (int)i;
    return -1;
}
static int begin(struct context *c) {
    VkCommandBufferBeginInfo b={ST(COMMAND_BUFFER_BEGIN_INFO),.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    return vkBeginCommandBuffer(c->cmd,&b);
}
static int submit(struct context *c) {
    VkSubmitInfo submit={ST(SUBMIT_INFO),.commandBufferCount=1,.pCommandBuffers=&c->cmd};
    int r=vkEndCommandBuffer(c->cmd);
    if (!r)r=vkQueueSubmit(c->q,1,&submit,VK_NULL_HANDLE);
    if (!r)r=vkQueueWaitIdle(c->q);
    return r;
}
static int init(struct context *c) {
    int status=0;
    VkApplicationInfo app={ST(APPLICATION_INFO),.pApplicationName="PlaneCheck",.apiVersion=VK_API_VERSION_1_3};
    VkInstanceCreateInfo ii={ST(INSTANCE_CREATE_INFO),.pApplicationInfo=&app};
    TRY(vkCreateInstance(&ii,0,&c->instance));
    uint32_t count=1;
    TRY(vkEnumeratePhysicalDevices(c->instance,&count,&c->gpu));
    REQUIRE(count==1);
    VkPhysicalDeviceProperties props;
    vkGetPhysicalDeviceProperties(c->gpu,&props);
    VkQueueFamilyProperties queues[32];
    count=32;
    vkGetPhysicalDeviceQueueFamilyProperties(c->gpu,&count,queues);
    while(c->family<count && !(queues[c->family].queueFlags&VK_QUEUE_COMPUTE_BIT))c->family++;
    REQUIRE(c->family<count);
    float pri=1;
    VkDeviceQueueCreateInfo qi={ST(DEVICE_QUEUE_CREATE_INFO),.queueFamilyIndex=c->family,.queueCount=1,.pQueuePriorities=&pri};
    VkPhysicalDeviceSamplerYcbcrConversionFeatures ycc={ST(PHYSICAL_DEVICE_SAMPLER_YCBCR_CONVERSION_FEATURES),.samplerYcbcrConversion=VK_TRUE};
    const char *extensions[]={VK_ANDROID_EXTERNAL_MEMORY_ANDROID_HARDWARE_BUFFER_EXTENSION_NAME,VK_EXT_QUEUE_FAMILY_FOREIGN_EXTENSION_NAME,VK_EXT_IMAGE_DRM_FORMAT_MODIFIER_EXTENSION_NAME};
    VkDeviceCreateInfo di={ST(DEVICE_CREATE_INFO),.pNext=&ycc,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.enabledExtensionCount=3,.ppEnabledExtensionNames=extensions};
    TRY(vkCreateDevice(c->gpu,&di,0,&c->d));
    vkGetDeviceQueue(c->d,c->family,0,&c->q);
    vkGetPhysicalDeviceMemoryProperties(c->gpu,&c->mem);
    VkDrmFormatModifierPropertiesEXT mod[16];
    VkDrmFormatModifierPropertiesListEXT list={ST(DRM_FORMAT_MODIFIER_PROPERTIES_LIST_EXT),.drmFormatModifierCount=16,.pDrmFormatModifierProperties=mod};
    VkFormatProperties2 fmt={ST(FORMAT_PROPERTIES_2),.pNext=&list};
    vkGetPhysicalDeviceFormatProperties2(c->gpu,p010,&fmt);
    LOG("CAP gpu=%s linear=%x optimal=%x buffer=%x modifiers=%u",props.deviceName,fmt.formatProperties.linearTilingFeatures,fmt.formatProperties.optimalTilingFeatures,fmt.formatProperties.bufferFeatures,list.drmFormatModifierCount);
    for(uint32_t i=0;i<list.drmFormatModifierCount;i++)
        LOG("MOD type=%llx planes=%u features=%x",(unsigned long long)mod[i].drmFormatModifier,mod[i].drmFormatModifierPlaneCount,mod[i].drmFormatModifierTilingFeatures);
    REQUIRE(fmt.formatProperties.optimalTilingFeatures&VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT);
    REQUIRE(fmt.formatProperties.optimalTilingFeatures&fmt.formatProperties.linearTilingFeatures&
            VK_FORMAT_FEATURE_SAMPLED_IMAGE_YCBCR_CONVERSION_SEPARATE_RECONSTRUCTION_FILTER_BIT);
    LOG("CHROMA_FILTER independent=1 luma=opposite");
    VkCommandPoolCreateInfo pi={ST(COMMAND_POOL_CREATE_INFO),.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=c->family};
    TRY(vkCreateCommandPool(c->d,&pi,0,&c->pool));
    VkCommandBufferAllocateInfo ai={ST(COMMAND_BUFFER_ALLOCATE_INFO),.commandPool=c->pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    TRY(vkAllocateCommandBuffers(c->d,&ai,&c->cmd));
    VkShaderModuleCreateInfo sci={ST(SHADER_MODULE_CREATE_INFO),.codeSize=sizeof(color_spv),.pCode=color_spv};
    TRY(vkCreateShaderModule(c->d,&sci,0,&c->shader));
    VkBufferCreateInfo bi={ST(BUFFER_CREATE_INFO),.size=RGBA+2*RAW,.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT};
    TRY(vkCreateBuffer(c->d,&bi,0,&c->buffer));
    VkMemoryRequirements mr;
    vkGetBufferMemoryRequirements(c->d,c->buffer,&mr);
    int type=memory_type(c,mr.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    REQUIRE(type>=0);
    VkMemoryAllocateInfo mi={ST(MEMORY_ALLOCATE_INFO),.allocationSize=mr.size,.memoryTypeIndex=type};
    TRY(vkAllocateMemory(c->d,&mi,0,&c->backing));
    TRY(vkBindBufferMemory(c->d,c->buffer,c->backing,0));
    TRY(vkMapMemory(c->d,c->backing,0,VK_WHOLE_SIZE,0,(void**)&c->ptr));
done:
    return status;
}
static void destroy(struct context *c) {
    if (c->ptr)vkUnmapMemory(c->d,c->backing);
    if (c->d) {
        vkDestroyBuffer(c->d,c->buffer,0);
        vkFreeMemory(c->d,c->backing,0);
        vkDestroyCommandPool(c->d,c->pool,0);
        vkDestroyShaderModule(c->d,c->shader,0);
        vkDestroyDevice(c->d,0);
    }
    if(c->instance)vkDestroyInstance(c->instance,0);
}
static void pattern(uint16_t *p) {
    for(int y=0;y<H;y++) for(int x=0;x<W;x++) {
        int code=y<8 ? y*W+x : y<12 ? 64+((x/2)*876+31)/63 : 502;
        p[y*W+x]=code<<6;
    }
    static const int colors[][2]={{512,512},{688,512},{512,688},{350,512},{512,350},{640,448},{416,664},{640,640}};
    for(int y=0;y<H/2;y++) for(int x=0;x<W/2;x++) {
        int cb=512,cr=512;
        if(y>=6 && y<12){cb=colors[x/8][0];cr=colors[x/8][1];}
        if(y>=12){cb=(x&1)?656:368;cr=(y&1)?616:408;}
        p[N+y*W+2*x]=cb<<6;
        p[N+y*W+2*x+1]=cr<<6;
    }
}

struct source {
    VkImage image;
    VkDeviceMemory mem;
    AHardwareBuffer *ahb;
    VkExternalFormatANDROID external;
    VkFormat format;
    int kind;
};
static const VkImageSubresourceRange all={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1};
static int sample(struct context *c,struct source *s,VkSamplerYcbcrModelConversion model,VkSamplerYcbcrRange range,VkFilter filter,VkChromaLocation xoff,VkChromaLocation yoff) {
    int status=0;
    VkDevice d=c->d;
    VkSamplerYcbcrConversion conversion=0;
    VkSampler sampler=0;
    VkImageView view=0;
    VkDescriptorSetLayout layout=0;
    VkDescriptorPool pool=0;
    VkPipelineLayout pl=0;
    VkPipeline pipeline=0;
    VkSamplerYcbcrConversionCreateInfo ci={ST(SAMPLER_YCBCR_CONVERSION_CREATE_INFO),
        .pNext=s->external.externalFormat?&s->external:NULL,.format=s->format,.ycbcrModel=model,.ycbcrRange=range,
        .xChromaOffset=xoff,.yChromaOffset=yoff,.chromaFilter=filter};
    TRY(vkCreateSamplerYcbcrConversion(d,&ci,0,&conversion));
    VkSamplerYcbcrConversionInfo cv={ST(SAMPLER_YCBCR_CONVERSION_INFO),.conversion=conversion};
    VkImageViewCreateInfo vi={ST(IMAGE_VIEW_CREATE_INFO),.pNext=&cv,.image=s->image,.viewType=VK_IMAGE_VIEW_TYPE_2D,.format=s->format,.subresourceRange=all};
    TRY(vkCreateImageView(d,&vi,0,&view));
    VkFilter luma=filter==VK_FILTER_NEAREST?VK_FILTER_LINEAR:VK_FILTER_NEAREST;
    VkSamplerCreateInfo si={ST(SAMPLER_CREATE_INFO),.pNext=&cv,.magFilter=luma,.minFilter=luma,.mipmapMode=VK_SAMPLER_MIPMAP_MODE_NEAREST,
        .addressModeU=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeV=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE,.addressModeW=VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE};
    TRY(vkCreateSampler(d,&si,0,&sampler));
    VkDescriptorSetLayoutBinding binds[]={
        {0,VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,1,VK_SHADER_STAGE_COMPUTE_BIT,&sampler},
        {1,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT,0}};
    VkDescriptorSetLayoutCreateInfo li={ST(DESCRIPTOR_SET_LAYOUT_CREATE_INFO),.bindingCount=2,.pBindings=binds};
    TRY(vkCreateDescriptorSetLayout(d,&li,0,&layout));
    VkDescriptorPoolSize sizes[]={{VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,3},{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1}};
    VkDescriptorPoolCreateInfo pi={ST(DESCRIPTOR_POOL_CREATE_INFO),.maxSets=1,.poolSizeCount=2,.pPoolSizes=sizes};
    TRY(vkCreateDescriptorPool(d,&pi,0,&pool));
    VkDescriptorSetAllocateInfo ai={ST(DESCRIPTOR_SET_ALLOCATE_INFO),.descriptorPool=pool,.descriptorSetCount=1,.pSetLayouts=&layout};
    VkDescriptorSet set;
    TRY(vkAllocateDescriptorSets(d,&ai,&set));
    VkDescriptorImageInfo image={sampler,view,VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL};
    VkDescriptorBufferInfo buffer={c->buffer,0,RGBA};
    VkWriteDescriptorSet wr[]={
        {ST(WRITE_DESCRIPTOR_SET),.dstSet=set,.dstBinding=0,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,.pImageInfo=&image},
        {ST(WRITE_DESCRIPTOR_SET),.dstSet=set,.dstBinding=1,.descriptorCount=1,.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,.pBufferInfo=&buffer}};
    vkUpdateDescriptorSets(d,2,wr,0,0);
    VkPipelineLayoutCreateInfo pli={ST(PIPELINE_LAYOUT_CREATE_INFO),.setLayoutCount=1,.pSetLayouts=&layout};
    TRY(vkCreatePipelineLayout(d,&pli,0,&pl));
    VkComputePipelineCreateInfo pci={ST(COMPUTE_PIPELINE_CREATE_INFO),.layout=pl,
        .stage={ST(PIPELINE_SHADER_STAGE_CREATE_INFO),.stage=VK_SHADER_STAGE_COMPUTE_BIT,.module=c->shader,.pName="main"}};
    TRY(vkCreateComputePipelines(d,0,1,&pci,0,&pipeline));
    memset(c->ptr,0xff,RGBA);
    TRY(begin(c));
    vkCmdBindPipeline(c->cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
    vkCmdBindDescriptorSets(c->cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&set,0,NULL);
    vkCmdDispatch(c->cmd,W/8,H/8,1);
    VkMemoryBarrier host={ST(MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
    vkCmdPipelineBarrier(c->cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&host,0,NULL,0,NULL);
    TRY(submit(c));
    uint32_t record[]={s->kind,model,range,filter,xoff,yoff,W,H};
    REQUIRE(fwrite(record,sizeof(record),1,c->out)==1 && fwrite(c->ptr,RGBA,1,c->out)==1);
done:
    vkDestroyPipeline(d,pipeline,0);
    vkDestroyPipelineLayout(d,pl,0);
    vkDestroyDescriptorPool(d,pool,0);
    vkDestroyDescriptorSetLayout(d,layout,0);
    vkDestroyImageView(d,view,0);
    vkDestroySampler(d,sampler,0);
    vkDestroySamplerYcbcrConversion(d,conversion,0);
    return status;
}

static int upload(struct context *c,struct source *s) {
    int status=0;
    VkBufferImageCopy spans[2]={
        {.bufferOffset=RGBA,.imageSubresource={VK_IMAGE_ASPECT_PLANE_0_BIT,0,0,1},.imageExtent={W,H,1}},
        {.bufferOffset=RGBA+2*N,.imageSubresource={VK_IMAGE_ASPECT_PLANE_1_BIT,0,0,1},.imageExtent={W/2,H/2,1}}};
    VkImageMemoryBarrier ib={ST(IMAGE_MEMORY_BARRIER),.image=s->image,.subresourceRange=all,.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED,
        .srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED};
    TRY(begin(c));
    if(!s->ahb) {
        ib.newLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
        ib.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;
        vkCmdPipelineBarrier(c->cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&ib);
        vkCmdCopyBufferToImage(c->cmd,c->buffer,s->image,ib.newLayout,2,spans);
        ib.oldLayout=ib.newLayout;
        ib.newLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
        ib.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;
        ib.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT;
        vkCmdPipelineBarrier(c->cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&ib);
        for(int i=0;i<2;i++)spans[i].bufferOffset+=RAW;
        vkCmdCopyImageToBuffer(c->cmd,s->image,ib.newLayout,c->buffer,2,spans);
        VkMemoryBarrier host={ST(MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT};
        vkCmdPipelineBarrier(c->cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&host,0,NULL,0,NULL);
        ib.oldLayout=ib.newLayout;
        ib.srcAccessMask=VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT;
    } else {
        ib.srcQueueFamilyIndex=VK_QUEUE_FAMILY_FOREIGN_EXT;
        ib.dstQueueFamilyIndex=c->family;
    }
    ib.newLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
    ib.dstAccessMask=VK_ACCESS_SHADER_READ_BIT;
    vkCmdPipelineBarrier(c->cmd,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,0,0,NULL,0,NULL,1,&ib);
    TRY(submit(c));
    if(!s->ahb) {
        int ny=0,nuv=0;
        for(int j=0;j<RAW;j++)if(c->ptr[RGBA+j]!=c->ptr[RGBA+RAW+j]){if(j<N*2)ny++;else nuv++;}
        LOG("COPY kind=%d bytes=%d yDiff=%d uvDiff=%d",s->kind,RAW,ny,nuv);
    }
done:
    return status;
}
static int mk_ahb(struct context *c,struct source *s,VkAndroidHardwareBufferPropertiesANDROID *props) {
    int status=0,locked=0;
    AHardwareBuffer_Desc desc={.width=W,.height=H,.layers=1,.format=AHARDWAREBUFFER_FORMAT_YCbCr_P010,
        .usage=AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN|AHARDWAREBUFFER_USAGE_GPU_SAMPLED_IMAGE};
    TRY(AHardwareBuffer_allocate(&desc,&s->ahb));
    AHardwareBuffer_Planes planes;
    TRY(AHardwareBuffer_lockPlanes(s->ahb,AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN,-1,NULL,&planes));
    locked=1;
    AHardwareBuffer_Plane *p=planes.planes;
    LOG("AHB count=%d Y=%u/%u UV=%u/%u delta=%lld",planes.planeCount,p[0].rowStride,p[0].pixelStride,p[1].rowStride,p[1].pixelStride,(long long)((uintptr_t)p[1].data-(uintptr_t)p[0].data));
    REQUIRE(planes.planeCount==3 && p[0].pixelStride==2 && p[1].pixelStride==4 && p[2].pixelStride==4);
    uint16_t *codes=(uint16_t*)(c->ptr+RGBA);
    for(int y=0;y<H;y++)memcpy((uint8_t*)p[0].data+y*p[0].rowStride,codes+y*W,W*2);
    for(int ch=1;ch<3;ch++)for(int y=0;y<H/2;y++)for(int x=0;x<W/2;x++)
        memcpy((uint8_t*)p[ch].data+y*p[ch].rowStride+x*p[ch].pixelStride,codes+N+y*W+2*x+ch-1,2);
    locked=0;
    TRY(AHardwareBuffer_unlock(s->ahb,NULL));
    PFN_vkGetAndroidHardwareBufferPropertiesANDROID get=(PFN_vkGetAndroidHardwareBufferPropertiesANDROID)vkGetDeviceProcAddr(c->d,"vkGetAndroidHardwareBufferPropertiesANDROID");
    REQUIRE(get);
    TRY(get(c->d,s->ahb,props));
    VkAndroidHardwareBufferFormatPropertiesANDROID *fmt=props->pNext;
    s->format=fmt->format;
    s->external.externalFormat=fmt->externalFormat;
    LOG("AHB format=%u external=%llu features=%x bytes=%llu",s->format,(unsigned long long)s->external.externalFormat,fmt->formatFeatures,(unsigned long long)props->allocationSize);
    REQUIRE(fmt->formatFeatures&VK_FORMAT_FEATURE_SAMPLED_IMAGE_BIT);
done:
    if(locked)AHardwareBuffer_unlock(s->ahb,NULL);
    return status;
}

static int run_image(struct context *c,int kind) {
    int status=0;
    struct source s={.kind=kind,.external={ST(EXTERNAL_FORMAT_ANDROID)},.format=p010};
    VkAndroidHardwareBufferFormatPropertiesANDROID fmt={ST(ANDROID_HARDWARE_BUFFER_FORMAT_PROPERTIES_ANDROID)};
    VkAndroidHardwareBufferPropertiesANDROID props={ST(ANDROID_HARDWARE_BUFFER_PROPERTIES_ANDROID),.pNext=&fmt};
    VkExternalMemoryImageCreateInfo ext={ST(EXTERNAL_MEMORY_IMAGE_CREATE_INFO),.handleTypes=VK_EXTERNAL_MEMORY_HANDLE_TYPE_ANDROID_HARDWARE_BUFFER_BIT_ANDROID};
    VkImageCreateInfo ii={ST(IMAGE_CREATE_INFO),.imageType=VK_IMAGE_TYPE_2D,.extent={W,H,1},.mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
        .tiling=kind==1?VK_IMAGE_TILING_LINEAR:VK_IMAGE_TILING_OPTIMAL,.usage=VK_IMAGE_USAGE_SAMPLED_BIT};
    VkMemoryAllocateInfo mi={ST(MEMORY_ALLOCATE_INFO)};
    VkImportAndroidHardwareBufferInfoANDROID import={ST(IMPORT_ANDROID_HARDWARE_BUFFER_INFO_ANDROID)};
    VkMemoryDedicatedAllocateInfo dedicated={ST(MEMORY_DEDICATED_ALLOCATE_INFO),.pNext=&import};
    pattern((uint16_t*)(c->ptr+RGBA));
    memset(c->ptr+RGBA+RAW,0x55,RAW);
    if(kind==2) {
        TRY(mk_ahb(c,&s,&props));
        ii.pNext=&ext;
        if(s.external.externalFormat)ext.pNext=&s.external;
    } else {
        ii.usage|=VK_IMAGE_USAGE_TRANSFER_DST_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT;
        VkImageFormatProperties fm;
        TRY(vkGetPhysicalDeviceImageFormatProperties(c->gpu,p010,ii.imageType,ii.tiling,ii.usage,0,&fm));
    }
    ii.format=s.format;
    TRY(vkCreateImage(c->d,&ii,NULL,&s.image));
    if(s.ahb) {
        import.buffer=s.ahb;
        dedicated.image=s.image;
        mi.pNext=&dedicated;
        mi.memoryTypeIndex=memory_type(c,props.memoryTypeBits,0);
        mi.allocationSize=props.allocationSize;
    } else {
        VkMemoryRequirements mr;
        vkGetImageMemoryRequirements(c->d,s.image,&mr);
        mi.allocationSize=mr.size;
        mi.memoryTypeIndex=memory_type(c,mr.memoryTypeBits,0);
    }
    REQUIRE(mi.memoryTypeIndex<c->mem.memoryTypeCount);
    TRY(vkAllocateMemory(c->d,&mi,NULL,&s.mem));
    TRY(vkBindImageMemory(c->d,s.image,s.mem,0));
    if(ii.tiling==VK_IMAGE_TILING_LINEAR)for(int i=0;i<2;i++) {
        VkImageSubresource sub={i?VK_IMAGE_ASPECT_PLANE_1_BIT:VK_IMAGE_ASPECT_PLANE_0_BIT,0,0};
        VkSubresourceLayout layout;
        vkGetImageSubresourceLayout(c->d,s.image,&sub,&layout);
        LOG("LINEAR plane=%d offset=%llu row=%llu size=%llu",i,(unsigned long long)layout.offset,(unsigned long long)layout.rowPitch,(unsigned long long)layout.size);
    }
    TRY(upload(c,&s));
    TRY(sample(c,&s,VK_SAMPLER_YCBCR_MODEL_CONVERSION_RGB_IDENTITY,VK_SAMPLER_YCBCR_RANGE_ITU_FULL,VK_FILTER_NEAREST,VK_CHROMA_LOCATION_MIDPOINT,VK_CHROMA_LOCATION_MIDPOINT));
    const VkSamplerYcbcrModelConversion matrices[]={VK_SAMPLER_YCBCR_MODEL_CONVERSION_YCBCR_709,VK_SAMPLER_YCBCR_MODEL_CONVERSION_YCBCR_2020};
    for (int i=0;i<2;i++)for(int range=0;range<2;range++){
        TRY(sample(c,&s,matrices[i],range,VK_FILTER_NEAREST,VK_CHROMA_LOCATION_MIDPOINT,VK_CHROMA_LOCATION_MIDPOINT));
        for(int x=0;x<2;x++)for(int y=0;y<2;y++)
            TRY(sample(c,&s,matrices[i],range,VK_FILTER_LINEAR,x,y));
    }
    if (s.ahb) {
        TRY(begin(c));
        VkImageMemoryBarrier release={ST(IMAGE_MEMORY_BARRIER),.srcAccessMask=VK_ACCESS_SHADER_READ_BIT,.image=s.image,.subresourceRange=all,
            .oldLayout=VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL,.newLayout=VK_IMAGE_LAYOUT_GENERAL,.srcQueueFamilyIndex=c->family,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_FOREIGN_EXT};
        vkCmdPipelineBarrier(c->cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,0,0,NULL,0,NULL,1,&release);
        TRY(submit(c));
    }
    LOG("SAMPLED kind=%d count=21",kind);
done:
    vkDestroyImage(c->d,s.image,NULL);
    vkFreeMemory(c->d,s.mem,NULL);
    if(s.ahb)AHardwareBuffer_release(s.ahb);
    return status;
}
JNIEXPORT jint JNICALL Java_org_example_tucheck_r6_DriverRun_doColor(JNIEnv *env,jclass cls,jstring path,jint route) {
    (void)cls;
    struct context ctx={0};
    const char *target=(*env)->GetStringUTFChars(env,path,NULL);
    ctx.out=fopen(target,"wb");
    (*env)->ReleaseStringUTFChars(env,path,target);
    if (!ctx.out)return -1;
    int rc=init(&ctx);
    if(!rc)for(int kind=0;kind<3;kind++)if(route==3||kind==route) {
        rc=run_image(&ctx,kind);
        if(rc)break;
    }
    destroy(&ctx);
    if(fclose(ctx.out))return -2;
    return rc;
}
