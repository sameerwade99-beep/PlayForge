/* Original bounded Vulkan shader execution fixture. Included by the Wine PE64 probe. */
#include "shader_spv.h"
#include <cpuid.h>
static int cpu_profile_probe(void) {
    unsigned a,b,c,d;
    char vendor[13]={0};
    __cpuid(0,a,b,c,d);
    memcpy(vendor,&b,4); memcpy(vendor+4,&d,4); memcpy(vendor+8,&c,4);
    __cpuid(1,a,b,c,d);
    unsigned family=(a>>8)&15u, model=((a>>4)&15u)|((a>>12)&0xf0u);
    unsigned sse2=(d>>26)&1u;
    if (__get_cpuid_max(0x80000000u,NULL)<0x80000001u) return 0;
    __cpuid(0x80000001u,a,b,c,d);
    unsigned lm=(d>>29)&1u;
    printf("PF321_CPU vendor=%s family=%u model=%u sse2=%u lm=%u\n",vendor,family,model,sse2,lm);
    fflush(stdout);
    return !strcmp(vendor,"GenuineIntel") && family==6 && model==26 && sse2 && lm;
}

#define PF_FN(name) PFN_##name p_##name=NULL; do { \
    PFN_vkVoidFunction f=get_proc(instance,#name); \
    _Static_assert(sizeof(p_##name)==sizeof(f),"Vulkan function ABI"); \
    memcpy(&p_##name,&f,sizeof(f)); \
    if (!p_##name) { printf("PF321_MISSING=%s\n",#name); return 0; } \
} while (0)
#define PF_OK(call) do { VkResult rc=(call); if(rc!=VK_SUCCESS) { \
    printf("PF321_VK_FAILURE=%s:%d\n",#call,(int)rc); goto cleanup; } } while (0)
static int compute_probe(PFN_vkGetInstanceProcAddr get_proc, VkInstance instance,
                         VkPhysicalDevice pd,VkDevice device,uint32_t family) {
    PF_FN(vkGetPhysicalDeviceMemoryProperties);
    PF_FN(vkGetDeviceQueue);
    PF_FN(vkCreateBuffer); PF_FN(vkDestroyBuffer);
    PF_FN(vkGetBufferMemoryRequirements);
    PF_FN(vkAllocateMemory); PF_FN(vkFreeMemory); PF_FN(vkBindBufferMemory);
    PF_FN(vkMapMemory); PF_FN(vkUnmapMemory);
    PF_FN(vkCreateDescriptorSetLayout); PF_FN(vkDestroyDescriptorSetLayout);
    PF_FN(vkCreateDescriptorPool); PF_FN(vkDestroyDescriptorPool);
    PF_FN(vkAllocateDescriptorSets); PF_FN(vkUpdateDescriptorSets);
    PF_FN(vkCreatePipelineLayout); PF_FN(vkDestroyPipelineLayout);
    PF_FN(vkCreateShaderModule); PF_FN(vkDestroyShaderModule);
    PF_FN(vkCreateComputePipelines); PF_FN(vkDestroyPipeline);
    PF_FN(vkCreateCommandPool); PF_FN(vkDestroyCommandPool);
    PF_FN(vkAllocateCommandBuffers); PF_FN(vkBeginCommandBuffer); PF_FN(vkEndCommandBuffer);
    PF_FN(vkCmdBindPipeline); PF_FN(vkCmdBindDescriptorSets); PF_FN(vkCmdDispatch);
    PF_FN(vkCmdPipelineBarrier);
    PF_FN(vkQueueSubmit); PF_FN(vkQueueWaitIdle);
    VkBuffer buffer=VK_NULL_HANDLE;
    VkDeviceMemory memory=VK_NULL_HANDLE;
    VkDescriptorSetLayout set_layout=VK_NULL_HANDLE;
    VkDescriptorPool pool=VK_NULL_HANDLE;
    VkPipelineLayout layout=VK_NULL_HANDLE;
    VkShaderModule module=VK_NULL_HANDLE;
    VkPipeline pipeline=VK_NULL_HANDLE;
    VkCommandPool command_pool=VK_NULL_HANDLE;
    VkDescriptorSet set=VK_NULL_HANDLE;
    VkCommandBuffer command=VK_NULL_HANDLE;
    VkQueue queue=VK_NULL_HANDLE;
    void *mapped=NULL;
    int ok=0,submitted=0;
    const VkDeviceSize size=64*sizeof(uint32_t);
    VkBufferCreateInfo bi={0};
    bi.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO; bi.size=size;
    bi.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT; bi.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
    PF_OK(p_vkCreateBuffer(device,&bi,NULL,&buffer));
    VkMemoryRequirements req; p_vkGetBufferMemoryRequirements(device,buffer,&req);
    VkPhysicalDeviceMemoryProperties mp; p_vkGetPhysicalDeviceMemoryProperties(pd,&mp);
    uint32_t mt=UINT32_MAX;
    const VkMemoryPropertyFlags flags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    for(uint32_t i=0;i<mp.memoryTypeCount;i++)
        if((req.memoryTypeBits&(1u<<i)) && (mp.memoryTypes[i].propertyFlags&flags)==flags) {mt=i;break;}
    if(mt==UINT32_MAX) goto cleanup;
    VkMemoryAllocateInfo ma={0};
    ma.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO; ma.allocationSize=req.size; ma.memoryTypeIndex=mt;
    PF_OK(p_vkAllocateMemory(device,&ma,NULL,&memory));
    PF_OK(p_vkBindBufferMemory(device,buffer,memory,0));
    PF_OK(p_vkMapMemory(device,memory,0,size,0,&mapped));
    memset(mapped,0,(size_t)size); p_vkUnmapMemory(device,memory); mapped=NULL;
    VkDescriptorSetLayoutBinding binding={0};
    binding.binding=0; binding.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;
    binding.descriptorCount=1; binding.stageFlags=VK_SHADER_STAGE_COMPUTE_BIT;
    VkDescriptorSetLayoutCreateInfo sli={0};
    sli.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO; sli.bindingCount=1; sli.pBindings=&binding;
    PF_OK(p_vkCreateDescriptorSetLayout(device,&sli,NULL,&set_layout));
    VkDescriptorPoolSize ps={VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};
    VkDescriptorPoolCreateInfo dpi={0};
    dpi.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO; dpi.maxSets=1; dpi.poolSizeCount=1; dpi.pPoolSizes=&ps;
    PF_OK(p_vkCreateDescriptorPool(device,&dpi,NULL,&pool));
    VkDescriptorSetAllocateInfo sai={0};
    sai.sType=VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO; sai.descriptorPool=pool;
    sai.descriptorSetCount=1; sai.pSetLayouts=&set_layout;
    PF_OK(p_vkAllocateDescriptorSets(device,&sai,&set));
    VkDescriptorBufferInfo dbi={buffer,0,size};
    VkWriteDescriptorSet write={0};
    write.sType=VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; write.dstSet=set;
    write.descriptorCount=1; write.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER; write.pBufferInfo=&dbi;
    p_vkUpdateDescriptorSets(device,1,&write,0,NULL);
    VkPipelineLayoutCreateInfo pli={0};
    pli.sType=VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO; pli.setLayoutCount=1; pli.pSetLayouts=&set_layout;
    PF_OK(p_vkCreatePipelineLayout(device,&pli,NULL,&layout));
    VkShaderModuleCreateInfo smi={0};
    smi.sType=VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO; smi.codeSize=sizeof(pf321_spv); smi.pCode=pf321_spv;
    PF_OK(p_vkCreateShaderModule(device,&smi,NULL,&module));
    puts("PF321_VK_SHADER_MODULE_OK"); fflush(stdout);
    VkComputePipelineCreateInfo cpi={0};
    cpi.sType=VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO; cpi.layout=layout;
    cpi.stage.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;
    cpi.stage.stage=VK_SHADER_STAGE_COMPUTE_BIT; cpi.stage.module=module; cpi.stage.pName="main";
    PF_OK(p_vkCreateComputePipelines(device,VK_NULL_HANDLE,1,&cpi,NULL,&pipeline));
    puts("PF321_VK_COMPUTE_PIPELINE_OK"); fflush(stdout);
    VkCommandPoolCreateInfo pci={0};
    pci.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO; pci.queueFamilyIndex=family;
    PF_OK(p_vkCreateCommandPool(device,&pci,NULL,&command_pool));
    VkCommandBufferAllocateInfo cai={0};
    cai.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO; cai.commandPool=command_pool;
    cai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY; cai.commandBufferCount=1;
    PF_OK(p_vkAllocateCommandBuffers(device,&cai,&command));
    VkCommandBufferBeginInfo cbi={0}; cbi.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO;
    PF_OK(p_vkBeginCommandBuffer(command,&cbi));
    p_vkCmdBindPipeline(command,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);
    p_vkCmdBindDescriptorSets(command,VK_PIPELINE_BIND_POINT_COMPUTE,layout,0,1,&set,0,NULL);
    p_vkCmdDispatch(command,2,1,1);
    VkMemoryBarrier barrier={0}; barrier.sType=VK_STRUCTURE_TYPE_MEMORY_BARRIER;
    barrier.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT; barrier.dstAccessMask=VK_ACCESS_HOST_READ_BIT;
    p_vkCmdPipelineBarrier(command,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&barrier,0,NULL,0,NULL);
    PF_OK(p_vkEndCommandBuffer(command));
    p_vkGetDeviceQueue(device,family,0,&queue); if(!queue) goto cleanup;
    VkSubmitInfo submit={0}; submit.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO; submit.commandBufferCount=1; submit.pCommandBuffers=&command;
    PF_OK(p_vkQueueSubmit(queue,1,&submit,VK_NULL_HANDLE)); submitted=1;
    PF_OK(p_vkQueueWaitIdle(queue)); submitted=0;
    PF_OK(p_vkMapMemory(device,memory,0,size,0,&mapped));
    for(uint32_t i=0;i<64;i++) {
        uint32_t expected=(i*17u+123u)^0x5a5a1234u;
        if(((uint32_t*)mapped)[i]!=expected) {
            printf("PF321_VK_READBACK_MISMATCH=%u:%08x\n",i,(unsigned)((uint32_t*)mapped)[i]);
            goto cleanup;
        }
    }
    puts("PF321_VK_COMPUTE_READBACK_OK=64/64"); fflush(stdout); ok=1;
cleanup:
    if(submitted && queue) (void)p_vkQueueWaitIdle(queue);
    if(mapped) p_vkUnmapMemory(device,memory);
    if(command_pool) p_vkDestroyCommandPool(device,command_pool,NULL);
    if(pipeline) p_vkDestroyPipeline(device,pipeline,NULL);
    if(module) p_vkDestroyShaderModule(device,module,NULL);
    if(pool) p_vkDestroyDescriptorPool(device,pool,NULL);
    if(layout) p_vkDestroyPipelineLayout(device,layout,NULL);
    if(set_layout) p_vkDestroyDescriptorSetLayout(device,set_layout,NULL);
    if(buffer) p_vkDestroyBuffer(device,buffer,NULL);
    if(memory) p_vkFreeMemory(device,memory,NULL);
    return ok;
}
#undef PF_FN
#undef PF_OK
