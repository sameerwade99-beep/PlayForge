/* PF379 standalone direct Vulkan synthetic occlusion/readback diagnostic.
 * No EGL, Zink, game data, filesystem writes, network, or capability overrides.
 * Compile generated vk_occlusion_spv.h from the reviewed GLSL sources.
 * Return 1 PASS, 0 stopped/failure (no capability claim), -1 submitted work
 * not known complete; caller must stop further GPU work, flush report,
 * and end the isolated probe process rather than destroying pending objects.
 */
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include "vk_occlusion_spv.h"

typedef void (*pf379_emit_fn)(const char *, ...);
enum { WIDTH379=16, HEIGHT379=16, PIXEL_BYTES379=4,
       PLANE_BYTES379=WIDTH379*HEIGHT379*PIXEL_BYTES379, CASES379=3 };
#define FENCE_NS379 UINT64_C(5000000000)
#define MAX_ALLOC379 UINT64_C(16777216)

static uint32_t choose_type379(const VkPhysicalDeviceMemoryProperties *p,
                               uint32_t compatible,VkMemoryPropertyFlags required,
                               VkMemoryPropertyFlags preferred) {
    uint32_t fallback=UINT32_MAX;
    for(uint32_t i=0;i<p->memoryTypeCount && i<VK_MAX_MEMORY_TYPES;i++){
        VkMemoryPropertyFlags f=p->memoryTypes[i].propertyFlags;
        if(!(compatible&(UINT32_C(1)<<i)) || (f&required)!=required)continue;
        if((f&preferred)==preferred)return i;
        if(fallback==UINT32_MAX)fallback=i;
    }
    return fallback;
}
static void clean_name379(char dst[VK_MAX_PHYSICAL_DEVICE_NAME_SIZE],
                          const char src[VK_MAX_PHYSICAL_DEVICE_NAME_SIZE]) {
    size_t i=0;
    for(;i+1<VK_MAX_PHYSICAL_DEVICE_NAME_SIZE && src[i];i++){
        unsigned char v=(unsigned char)src[i];dst[i]=v>=32&&v<=126?(char)v:'?';
    }
    dst[i]=0;
}
static int equals_pixel379(const uint8_t *p,uint8_t r,uint8_t g,uint8_t b,uint8_t a){
    return p[0]==r&&p[1]==g&&p[2]==b&&p[3]==a;
}
static void count_pixels379(const uint8_t *p,unsigned *red,unsigned *green,unsigned *other) {
    *red=*green=*other=0;
    for(unsigned i=0;i<WIDTH379*HEIGHT379;i++,p+=PIXEL_BYTES379){
        if(equals_pixel379(p,255,0,0,255))++*red;
        else if(equals_pixel379(p,0,255,0,255))++*green;
        else ++*other;
    }
}

int pf379_vk_occlusion(pf379_emit_fn emit) {
    if(!emit)return 0;
    VkResult rc=VK_SUCCESS;
    const char *stage="loader";
    int outcome=0,submitted=0;
    VkInstance instance=VK_NULL_HANDLE;
    VkPhysicalDevice phys=VK_NULL_HANDLE;
    VkDevice device=VK_NULL_HANDLE;
    VkQueue queue=VK_NULL_HANDLE;
    VkImage image=VK_NULL_HANDLE;
    VkDeviceMemory image_memory=VK_NULL_HANDLE,buffer_memory=VK_NULL_HANDLE;
    VkImageView view=VK_NULL_HANDLE;
    VkBuffer buffer=VK_NULL_HANDLE;
    VkRenderPass render=VK_NULL_HANDLE;
    VkFramebuffer fb=VK_NULL_HANDLE;
    VkShaderModule vert=VK_NULL_HANDLE,frag=VK_NULL_HANDLE;
    VkPipelineLayout layout=VK_NULL_HANDLE;
    VkPipeline pipes[2]={VK_NULL_HANDLE,VK_NULL_HANDLE}; /* mask OFF, ON */
    VkQueryPool query=VK_NULL_HANDLE;
    VkCommandPool cmd_pool=VK_NULL_HANDLE;
    VkCommandBuffer cmd=VK_NULL_HANDLE;
    VkFence fence=VK_NULL_HANDLE;
    void *mapped=NULL;
    uint32_t family=UINT32_MAX,loader=VK_API_VERSION_1_0;
    VkPhysicalDeviceProperties props={0};
    VkPhysicalDeviceMemoryProperties mem={0};
    VkMemoryPropertyFlags buffer_flags=0;
    VkDeviceSize buffer_allocation=0;

#define REQUIRE379(cond,name) do { if(!(cond)){stage=(name);goto out;} } while(0)
#define VK379(call,name) do { stage=(name); rc=(call); if(rc!=VK_SUCCESS)goto out; } while(0)
    emit("PF379_VK_OCCLUSION_BEGIN offscreen=16x16 api=1.1\n");
    PFN_vkEnumerateInstanceVersion ev=(PFN_vkEnumerateInstanceVersion)
        vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceVersion");
    REQUIRE379(ev!=NULL,"loader1.1 entrypoint");
    VK379(ev(&loader),"loader version");
    REQUIRE379(loader>=VK_API_VERSION_1_1,"loader below Vulkan1.1");
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,
        .pApplicationName="PF379 synthetic occlusion query probe",.apiVersion=VK_API_VERSION_1_1};
    VkInstanceCreateInfo ii={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    VK379(vkCreateInstance(&ii,NULL,&instance),"create instance");
    uint32_t n=0;
    VK379(vkEnumeratePhysicalDevices(instance,&n,NULL),"enumerate count");
    REQUIRE379(n>0&&n<=8,"physical device count bound");
    VkPhysicalDevice candidates[8]={0};
    VK379(vkEnumeratePhysicalDevices(instance,&n,candidates),"enumerate devices");
    REQUIRE379(n>0&&n<=8,"physical device list bound");
    unsigned matches=0;
    for(uint32_t i=0;i<n;i++){
        VkPhysicalDeviceProperties p;vkGetPhysicalDeviceProperties(candidates[i],&p);
        if(p.vendorID==0x5143 && p.deviceType!=VK_PHYSICAL_DEVICE_TYPE_CPU &&
           p.deviceType!=VK_PHYSICAL_DEVICE_TYPE_VIRTUAL_GPU &&
           p.apiVersion>=VK_API_VERSION_1_1 &&
           memchr(p.deviceName,0,sizeof(p.deviceName)) &&
           strstr(p.deviceName,"Adreno")){
            phys=candidates[i];props=p;matches++;
        }
    }
    REQUIRE379(matches==1,"unique actual non-CPU Qualcomm Adreno Vulkan1.1");
    char name[VK_MAX_PHYSICAL_DEVICE_NAME_SIZE];clean_name379(name,props.deviceName);
    emit("PF379_VK_DEVICE=%s vendor=0x%x device=0x%x type=%u api=%u.%u.%u driver=0x%x\n",
         name,props.vendorID,props.deviceID,(unsigned)props.deviceType,
         VK_API_VERSION_MAJOR(props.apiVersion),VK_API_VERSION_MINOR(props.apiVersion),
         VK_API_VERSION_PATCH(props.apiVersion),props.driverVersion);
    VkPhysicalDeviceFeatures features;
    vkGetPhysicalDeviceFeatures(phys,&features);
    emit("PF379_VK_OCclusion_FEATURE precise_available=%u enabled=0 query_flags=0\n",
         features.occlusionQueryPrecise);
    VkQueueFamilyProperties queues[64];
    uint32_t qn=0;vkGetPhysicalDeviceQueueFamilyProperties(phys,&qn,NULL);
    REQUIRE379(qn>0&&qn<=64,"queue count bound");
    vkGetPhysicalDeviceQueueFamilyProperties(phys,&qn,queues);
    for(uint32_t i=0;i<qn;i++)if(queues[i].queueCount&&(queues[i].queueFlags&VK_QUEUE_GRAPHICS_BIT)){family=i;break;}
    REQUIRE379(family!=UINT32_MAX,"graphics queue unavailable");
    vkGetPhysicalDeviceMemoryProperties(phys,&mem);
    VkFormatProperties format;
    const VkFormat fmt=VK_FORMAT_R8G8B8A8_UNORM;
    vkGetPhysicalDeviceFormatProperties(phys,fmt,&format);
    VkFormatFeatureFlags needed=VK_FORMAT_FEATURE_COLOR_ATTACHMENT_BIT|VK_FORMAT_FEATURE_TRANSFER_SRC_BIT;
    REQUIRE379((format.optimalTilingFeatures&needed)==needed,"RGBA8 optimal color+transfer format unavailable");
    VkImageFormatProperties image_props;
    VK379(vkGetPhysicalDeviceImageFormatProperties(phys,fmt,VK_IMAGE_TYPE_2D,
          VK_IMAGE_TILING_OPTIMAL,VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,
          0,&image_props),"RGBA8 image format");
    REQUIRE379(image_props.maxExtent.width>=WIDTH379 && image_props.maxExtent.height>=HEIGHT379 &&
               image_props.maxMipLevels>=1 && image_props.maxArrayLayers>=1 &&
               (image_props.sampleCounts&VK_SAMPLE_COUNT_1_BIT),"RGBA8 image limits");
    float priority=1.0f;
    VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
        .queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    /* No optional core features or extension dependencies are enabled. */
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
        .queueCreateInfoCount=1,.pQueueCreateInfos=&qi};
    VK379(vkCreateDevice(phys,&di,NULL,&device),"create graphics device");
    vkGetDeviceQueue(device,family,0,&queue);
    REQUIRE379(queue!=VK_NULL_HANDLE,"get graphics queue");

    VkImageCreateInfo im={.sType=VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,
        .imageType=VK_IMAGE_TYPE_2D,.format=fmt,.extent={WIDTH379,HEIGHT379,1},
        .mipLevels=1,.arrayLayers=1,.samples=VK_SAMPLE_COUNT_1_BIT,
        .tiling=VK_IMAGE_TILING_OPTIMAL,.usage=VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT|VK_IMAGE_USAGE_TRANSFER_SRC_BIT,
        .sharingMode=VK_SHARING_MODE_EXCLUSIVE,.initialLayout=VK_IMAGE_LAYOUT_UNDEFINED};
    VK379(vkCreateImage(device,&im,NULL,&image),"create optimal image");
    VkMemoryRequirements mr;
    vkGetImageMemoryRequirements(device,image,&mr);
    REQUIRE379(mr.size>0&&mr.size<=MAX_ALLOC379,"image allocation bound");
    uint32_t mt=choose_type379(&mem,mr.memoryTypeBits,0,VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
    REQUIRE379(mt!=UINT32_MAX,"image compatible memory type");
    VkMemoryAllocateInfo ma={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=mr.size,.memoryTypeIndex=mt};
    VK379(vkAllocateMemory(device,&ma,NULL,&image_memory),"allocate image memory");
    VK379(vkBindImageMemory(device,image,image_memory,0),"bind image memory");
    emit("PF379_VK_IMAGE_MEMORY bytes=%llu flags=0x%x\n",(unsigned long long)mr.size,mem.memoryTypes[mt].propertyFlags);
    VkImageViewCreateInfo iv={.sType=VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,.image=image,
        .viewType=VK_IMAGE_VIEW_TYPE_2D,.format=fmt,
        .components={VK_COMPONENT_SWIZZLE_IDENTITY,VK_COMPONENT_SWIZZLE_IDENTITY,
            VK_COMPONENT_SWIZZLE_IDENTITY,VK_COMPONENT_SWIZZLE_IDENTITY},
        .subresourceRange={VK_IMAGE_ASPECT_COLOR_BIT,0,1,0,1}};
    VK379(vkCreateImageView(device,&iv,NULL,&view),"create color image view");
    VkBufferCreateInfo bi={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
        .size=PLANE_BYTES379*CASES379,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,
        .sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    VK379(vkCreateBuffer(device,&bi,NULL,&buffer),"create readback buffer");
    vkGetBufferMemoryRequirements(device,buffer,&mr);
    REQUIRE379(mr.size>=PLANE_BYTES379*CASES379&&mr.size<=MAX_ALLOC379,"readback allocation bound");
    mt=choose_type379(&mem,mr.memoryTypeBits,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT,VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
    REQUIRE379(mt!=UINT32_MAX,"host-visible readback memory type");
    buffer_flags=mem.memoryTypes[mt].propertyFlags;buffer_allocation=mr.size;
    ma.allocationSize=mr.size;ma.memoryTypeIndex=mt;
    VK379(vkAllocateMemory(device,&ma,NULL,&buffer_memory),"allocate readback memory");
    VK379(vkBindBufferMemory(device,buffer,buffer_memory,0),"bind readback memory");
    emit("PF379_VK_READBACK_MEMORY bytes=%llu flags=0x%x\n",(unsigned long long)buffer_allocation,buffer_flags);

    VkAttachmentDescription color={.format=fmt,.samples=VK_SAMPLE_COUNT_1_BIT,
        .loadOp=VK_ATTACHMENT_LOAD_OP_CLEAR,.storeOp=VK_ATTACHMENT_STORE_OP_STORE,
        .stencilLoadOp=VK_ATTACHMENT_LOAD_OP_DONT_CARE,.stencilStoreOp=VK_ATTACHMENT_STORE_OP_DONT_CARE,
        .initialLayout=VK_IMAGE_LAYOUT_UNDEFINED,.finalLayout=VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL};
    VkAttachmentReference ref={.attachment=0,.layout=VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL};
    VkSubpassDescription sub={.pipelineBindPoint=VK_PIPELINE_BIND_POINT_GRAPHICS,
        .colorAttachmentCount=1,.pColorAttachments=&ref};
    VkSubpassDependency deps[2]={
        {.srcSubpass=VK_SUBPASS_EXTERNAL,.dstSubpass=0,
         .srcStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT,.dstStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,
         .srcAccessMask=VK_ACCESS_TRANSFER_READ_BIT,.dstAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT},
        {.srcSubpass=0,.dstSubpass=VK_SUBPASS_EXTERNAL,
         .srcStageMask=VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT,.dstStageMask=VK_PIPELINE_STAGE_TRANSFER_BIT,
         .srcAccessMask=VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT}
    };
    VkRenderPassCreateInfo ri={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,
        .attachmentCount=1,.pAttachments=&color,.subpassCount=1,.pSubpasses=&sub,
        .dependencyCount=2,.pDependencies=deps};
    VK379(vkCreateRenderPass(device,&ri,NULL,&render),"create renderpass");
    VkFramebufferCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,
        .renderPass=render,.attachmentCount=1,.pAttachments=&view,.width=WIDTH379,.height=HEIGHT379,.layers=1};
    VK379(vkCreateFramebuffer(device,&fi,NULL,&fb),"create framebuffer");
    VkShaderModuleCreateInfo si={.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
        .codeSize=sizeof(pf379_vert_spv),.pCode=pf379_vert_spv};
    VK379(vkCreateShaderModule(device,&si,NULL,&vert),"vertex SPIR-V module");
    si.codeSize=sizeof(pf379_frag_spv);si.pCode=pf379_frag_spv;
    VK379(vkCreateShaderModule(device,&si,NULL,&frag),"fragment SPIR-V module");
    VkPipelineShaderStageCreateInfo stages[2]={
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_VERTEX_BIT,.module=vert,.pName="main"},
        {.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,.stage=VK_SHADER_STAGE_FRAGMENT_BIT,.module=frag,.pName="main"}
    };
    VkPipelineVertexInputStateCreateInfo vi={.sType=VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO};
    VkPipelineInputAssemblyStateCreateInfo ia={.sType=VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
        .topology=VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST};
    VkViewport viewport={.x=0,.y=0,.width=WIDTH379,.height=HEIGHT379,.minDepth=0,.maxDepth=1};
    VkRect2D full={{0,0},{WIDTH379,HEIGHT379}};
    VkPipelineViewportStateCreateInfo vp={.sType=VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,
        .viewportCount=1,.pViewports=&viewport,.scissorCount=1,.pScissors=&full};
    VkPipelineRasterizationStateCreateInfo rs={.sType=VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,
        .polygonMode=VK_POLYGON_MODE_FILL,.cullMode=VK_CULL_MODE_NONE,
        .frontFace=VK_FRONT_FACE_COUNTER_CLOCKWISE,.lineWidth=1.0f};
    VkPipelineMultisampleStateCreateInfo ms={.sType=VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,
        .rasterizationSamples=VK_SAMPLE_COUNT_1_BIT};
    VkPipelineColorBlendAttachmentState blend={.blendEnable=VK_FALSE,.colorWriteMask=0};
    VkPipelineColorBlendStateCreateInfo cb={.sType=VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
        .logicOpEnable=VK_FALSE,.attachmentCount=1,.pAttachments=&blend};
    VkDynamicState dynamic=VK_DYNAMIC_STATE_SCISSOR;
    VkPipelineDynamicStateCreateInfo dy={.sType=VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO,
        .dynamicStateCount=1,.pDynamicStates=&dynamic};
    VkPipelineLayoutCreateInfo li={.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
    VK379(vkCreatePipelineLayout(device,&li,NULL,&layout),"create pipeline layout");
    VkGraphicsPipelineCreateInfo pi={.sType=VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,
        .stageCount=2,.pStages=stages,.pVertexInputState=&vi,.pInputAssemblyState=&ia,
        .pViewportState=&vp,.pRasterizationState=&rs,.pMultisampleState=&ms,
        .pColorBlendState=&cb,.pDynamicState=&dy,.layout=layout,.renderPass=render,.subpass=0};
    VK379(vkCreateGraphicsPipelines(device,VK_NULL_HANDLE,1,&pi,NULL,&pipes[0]),"mask OFF pipeline");
    blend.colorWriteMask=VK_COLOR_COMPONENT_R_BIT|VK_COLOR_COMPONENT_G_BIT|VK_COLOR_COMPONENT_B_BIT|VK_COLOR_COMPONENT_A_BIT;
    VK379(vkCreateGraphicsPipelines(device,VK_NULL_HANDLE,1,&pi,NULL,&pipes[1]),"mask ON pipeline");
    VkQueryPoolCreateInfo qpi={.sType=VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO,
        .queryType=VK_QUERY_TYPE_OCCLUSION,.queryCount=CASES379};
    VK379(vkCreateQueryPool(device,&qpi,NULL,&query),"create core occlusion query pool");
    VkCommandPoolCreateInfo cpi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family};
    VK379(vkCreateCommandPool(device,&cpi,NULL,&cmd_pool),"create command pool");
    VkCommandBufferAllocateInfo cai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
        .commandPool=cmd_pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    VK379(vkAllocateCommandBuffers(device,&cai,&cmd),"allocate command buffer");
    VkCommandBufferBeginInfo cbi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
        .flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    VK379(vkBeginCommandBuffer(cmd,&cbi),"begin command buffer");
    vkCmdResetQueryPool(cmd,query,0,CASES379);
    VkClearValue red={.color={{1.0f,0.0f,0.0f,1.0f}}};
    VkRenderPassBeginInfo rbi={.sType=VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,
        .renderPass=render,.framebuffer=fb,.renderArea=full,.clearValueCount=1,.pClearValues=&red};
    VkRect2D corner={{0,0},{1,1}};
    for(uint32_t i=0;i<CASES379;i++){
        /* All cases submit the same genuine triangle. Corner scissor is
         * outside geometry for query0; query1 has full scissor/mask OFF;
         * query2 full scissor/mask ON. No PRECISE flag or feature override. */
        vkCmdBeginRenderPass(cmd,&rbi,VK_SUBPASS_CONTENTS_INLINE);
        vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_GRAPHICS,pipes[i==1?0:1]);
        vkCmdSetScissor(cmd,0,1,i==0?&corner:&full);
        vkCmdBeginQuery(cmd,query,i,0);
        vkCmdDraw(cmd,3,1,0,0);
        vkCmdEndQuery(cmd,query,i);
        vkCmdEndRenderPass(cmd);
        VkBufferImageCopy copy={.bufferOffset=(VkDeviceSize)i*PLANE_BYTES379,
            .imageSubresource={VK_IMAGE_ASPECT_COLOR_BIT,0,0,1},.imageExtent={WIDTH379,HEIGHT379,1}};
        vkCmdCopyImageToBuffer(cmd,image,VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,buffer,1,&copy);
    }
    VkBufferMemoryBarrier hb={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,
        .srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT,
        .srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,
        .buffer=buffer,.offset=0,.size=VK_WHOLE_SIZE};
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,
        0,0,NULL,1,&hb,0,NULL);
    VK379(vkEndCommandBuffer(cmd),"end command buffer");
    VkFenceCreateInfo fc={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VK379(vkCreateFence(device,&fc,NULL,&fence),"create fence");
    VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
    VK379(vkQueueSubmit(queue,1,&submit,fence),"submit triangle/query commands");
    submitted=1;
    stage="bounded fence wait";rc=vkWaitForFences(device,1,&fence,VK_TRUE,FENCE_NS379);
    if(rc!=VK_SUCCESS){
        /* Never destroy resources of work whose completion is unknown.
         * No unbounded vkDeviceWaitIdle here. End the isolated probe process. */
        emit("PF379_VK_OCCLUSION_PENDING_STOP result=%d timeout_ns=%llu\n",(int)rc,(unsigned long long)FENCE_NS379);
        return -1;
    }
    submitted=0;
    emit("PF379_VK_FENCE_SIGNALED timeout_ns=%llu\n",(unsigned long long)FENCE_NS379);
    uint64_t qr[CASES379][2]={{0}}; /* [count][availability] */
    VK379(vkGetQueryPoolResults(device,query,0,CASES379,sizeof(qr),qr,sizeof(qr[0]),
        VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WITH_AVAILABILITY_BIT),"read completed query results");
    for(unsigned i=0;i<CASES379;i++)
        emit("PF379_VK_QUERY case=%u count=%llu availability=%llu\n",i,
             (unsigned long long)qr[i][0],(unsigned long long)qr[i][1]);
    REQUIRE379(qr[0][1]!=0&&qr[1][1]!=0&&qr[2][1]!=0,"query availability incomplete");
    VK379(vkMapMemory(device,buffer_memory,0,buffer_allocation,0,&mapped),"map readback");
    if(!(buffer_flags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)){
        VkMappedMemoryRange range={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,
            .memory=buffer_memory,.offset=0,.size=VK_WHOLE_SIZE};
        VK379(vkInvalidateMappedMemoryRanges(device,1,&range),"invalidate noncoherent readback");
    }
    unsigned counts[CASES379][3]={{0}};
    const uint8_t *pixels=(const uint8_t*)mapped;
    for(unsigned i=0;i<CASES379;i++){
        const uint8_t *p=pixels+i*PLANE_BYTES379;
        count_pixels379(p,&counts[i][0],&counts[i][1],&counts[i][2]);
        const uint8_t *center=p+(8*WIDTH379+8)*PIXEL_BYTES379;
        emit("PF379_VK_PIXELS case=%u red=%u green=%u other=%u center=%u,%u,%u,%u corner=%u,%u,%u,%u\n",
             i,counts[i][0],counts[i][1],counts[i][2],
             (unsigned)center[0],(unsigned)center[1],(unsigned)center[2],(unsigned)center[3],
             (unsigned)p[0],(unsigned)p[1],(unsigned)p[2],(unsigned)p[3]);
    }
    REQUIRE379(qr[0][0]==0 && qr[1][0]>0 && qr[2][0]>0,"zero/positive actual occlusion mismatch");
    REQUIRE379(counts[0][0]==WIDTH379*HEIGHT379 && counts[1][0]==WIDTH379*HEIGHT379,
               "zero/masked draw changed clear pixels");
    REQUIRE379(counts[2][0]>0 && counts[2][1]>0 && counts[2][2]==0,
               "color-write ON draw pixel mismatch");
    const uint8_t *last=pixels+2*PLANE_BYTES379;
    REQUIRE379(equals_pixel379(last,255,0,0,255)&&
               equals_pixel379(last+(8*WIDTH379+8)*PIXEL_BYTES379,0,255,0,255),
               "triangle center/corner reference mismatch");
    outcome=1;stage="complete";
out:
    if(!outcome)emit("PF379_VK_OCCLUSION_STOP stage=%s result=%d no_capability_claim\n",stage,(int)rc);
    if(submitted){emit("PF379_VK_OCCLUSION_PENDING_STOP result=%d\n",(int)rc);return -1;}
    if(device){
        if(mapped)vkUnmapMemory(device,buffer_memory);
        if(fence)vkDestroyFence(device,fence,NULL);
        if(cmd_pool)vkDestroyCommandPool(device,cmd_pool,NULL);
        if(query)vkDestroyQueryPool(device,query,NULL);
        if(pipes[1])vkDestroyPipeline(device,pipes[1],NULL);
        if(pipes[0])vkDestroyPipeline(device,pipes[0],NULL);
        if(layout)vkDestroyPipelineLayout(device,layout,NULL);
        if(frag)vkDestroyShaderModule(device,frag,NULL);
        if(vert)vkDestroyShaderModule(device,vert,NULL);
        if(fb)vkDestroyFramebuffer(device,fb,NULL);
        if(render)vkDestroyRenderPass(device,render,NULL);
        if(view)vkDestroyImageView(device,view,NULL);
        if(buffer)vkDestroyBuffer(device,buffer,NULL);
        if(buffer_memory)vkFreeMemory(device,buffer_memory,NULL);
        if(image)vkDestroyImage(device,image,NULL);
        if(image_memory)vkFreeMemory(device,image_memory,NULL);
        vkDestroyDevice(device,NULL);
    }
    if(instance)vkDestroyInstance(instance,NULL);
    if(outcome)emit("PF379_VK_OCCLUSION_PASS real Adreno zero+positive masked/unmasked triangle; not game/FPS certification\n");
    return outcome;
#undef VK379
#undef REQUIRE379
}
