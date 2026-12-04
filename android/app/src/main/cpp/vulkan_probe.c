// Fixed, bounded Android Vulkan diagnostic. No guest process, network or external driver.
#include <vulkan/vulkan.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(call) do { VkResult r=(call); if(r!=VK_SUCCESS) { printf("FAILED %s: %d\n",#call,(int)r); goto cleanup; } } while(0)
#include "triangle_probe.h"
static void report_capabilities(VkPhysicalDevice physical, const VkPhysicalDeviceProperties *properties) {
    const char *names[]={"VK_EXT_depth_clip_enable","VK_KHR_maintenance5","VK_KHR_maintenance6","VK_KHR_load_store_op_none","VK_EXT_robustness2","VK_EXT_transform_feedback","VK_KHR_swapchain","VK_EXT_memory_budget","VK_EXT_graphics_pipeline_library"};
    uint32_t count=0;
    if(vkEnumerateDeviceExtensionProperties(physical,NULL,&count,NULL)==VK_SUCCESS && count<=4096) {
        VkExtensionProperties *ext=calloc(count ? count : 1,sizeof(*ext));
        if(ext && vkEnumerateDeviceExtensionProperties(physical,NULL,&count,ext)==VK_SUCCESS) {
            for(size_t k=0;k<sizeof(names)/sizeof(names[0]);k++) {
                int present=0;
                for(uint32_t j=0;j<count;j++) if(!strcmp(ext[j].extensionName,names[k])) present=1;
                printf("Extension %s: %s\n",names[k],present?"YES":"NO");
            }
        }
        free(ext);
    }
    VkPhysicalDeviceFeatures features;
    vkGetPhysicalDeviceFeatures(physical,&features);
    printf("Push constants bytes: %u\nshaderInt16: %u\nshaderInt64: %u\ngeometryShader: %u\ntessellationShader: %u\n",
        properties->limits.maxPushConstantsSize,features.shaderInt16,features.shaderInt64,features.geometryShader,features.tessellationShader);
    puts("Selected native capability inventory only; no Wine Vulkan bridge or DXVK execution tested.");
}
int main(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
    VkInstance instance=VK_NULL_HANDLE;
    VkDevice device=VK_NULL_HANDLE;
    VkBuffer buffer=VK_NULL_HANDLE;
    VkDeviceMemory memory=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE;
    VkFence fence=VK_NULL_HANDLE;
    VkPhysicalDevice *devices=NULL;
    VkQueueFamilyProperties *families=NULL;
    void *mapped=NULL;
    int result=1, pending=0;
    uint32_t n=0, family=UINT32_MAX, mem=UINT32_MAX;
    VkPhysicalDevice physical=VK_NULL_HANDLE;
    VkPhysicalDeviceProperties properties;
    VkPhysicalDeviceMemoryProperties mp;
    puts("ANDROID VULKAN BASELINE — no guest execution");
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="PlayForge Vulkan probe",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ici={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
    CHECK(vkCreateInstance(&ici,NULL,&instance));
    puts("Vulkan instance created");
    CHECK(vkEnumeratePhysicalDevices(instance,&n,NULL));
    if(!n || n>64) { puts("No usable Vulkan device"); goto cleanup; }
    devices=calloc(n,sizeof(*devices));
    if(!devices) goto cleanup;
    CHECK(vkEnumeratePhysicalDevices(instance,&n,devices));
    for(uint32_t i=0;i<n;i++) {
        uint32_t count=0;
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,NULL);
        if(!count || count>256) continue;
        families=calloc(count,sizeof(*families));
        if(!families) goto cleanup;
        vkGetPhysicalDeviceQueueFamilyProperties(devices[i],&count,families);
        for(uint32_t q=0;q<count;q++) {
            if(families[q].queueCount && (families[q].queueFlags&VK_QUEUE_GRAPHICS_BIT)) {
                physical=devices[i]; family=q; break;
            }
        }
        free(families); families=NULL;
        if(physical) break;
    }
    if(!physical) { puts("No graphics queue"); goto cleanup; }
    vkGetPhysicalDeviceProperties(physical,&properties);
    printf("Vulkan device: %s\nVendor ID: 0x%x\nDevice type: %u\nAPI version: %u.%u.%u\nGraphics queue family: %u\n",
           properties.deviceName,properties.vendorID,(unsigned)properties.deviceType,
           VK_VERSION_MAJOR(properties.apiVersion),VK_VERSION_MINOR(properties.apiVersion),VK_VERSION_PATCH(properties.apiVersion),family);
    report_capabilities(physical,&properties);
    float priority=1.0f;
    VkDeviceQueueCreateInfo qci={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    VkDeviceCreateInfo dci={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qci};
    CHECK(vkCreateDevice(physical,&dci,NULL,&device));
    puts("Vulkan logical device created");
    VkQueue queue; vkGetDeviceQueue(device,family,0,&queue);
    const VkDeviceSize size=256;
    const uint32_t pattern=0x51A7C0DEu;
    VkBufferCreateInfo bci={.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=1024,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    CHECK(vkCreateBuffer(device,&bci,NULL,&buffer));
    VkMemoryRequirements req; vkGetBufferMemoryRequirements(device,buffer,&req);
    vkGetPhysicalDeviceMemoryProperties(physical,&mp);
    for(uint32_t i=0;i<mp.memoryTypeCount;i++) {
        if((req.memoryTypeBits&(1u<<i)) && (mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)) {
            mem=i;
            if(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT) break;
        }
    }
    if(mem==UINT32_MAX || req.size>16777216u) { puts("No bounded host-visible buffer memory"); goto cleanup; }
    VkMemoryAllocateInfo mai={.sType=VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,.allocationSize=req.size,.memoryTypeIndex=mem};
    CHECK(vkAllocateMemory(device,&mai,NULL,&memory));
    CHECK(vkBindBufferMemory(device,buffer,memory,0));
    VkCommandPoolCreateInfo pci={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.queueFamilyIndex=family,.flags=VK_COMMAND_POOL_CREATE_TRANSIENT_BIT};
    CHECK(vkCreateCommandPool(device,&pci,NULL,&pool));
    VkCommandBuffer cmd;
    VkCommandBufferAllocateInfo cai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=1};
    CHECK(vkAllocateCommandBuffers(device,&cai,&cmd));
    VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
    CHECK(vkBeginCommandBuffer(cmd,&bi));
    vkCmdFillBuffer(cmd,buffer,0,size,pattern);
    VkBufferMemoryBarrier barrier={.sType=VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER,.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.dstAccessMask=VK_ACCESS_HOST_READ_BIT,
        .srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.buffer=buffer,.offset=0,.size=size};
    vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,0,NULL,1,&barrier,0,NULL);
    CHECK(vkEndCommandBuffer(cmd));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    CHECK(vkCreateFence(device,&fi,NULL,&fence));
    VkSubmitInfo si={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.commandBufferCount=1,.pCommandBuffers=&cmd};
    CHECK(vkQueueSubmit(queue,1,&si,fence));
    pending=1;
    CHECK(vkWaitForFences(device,1,&fence,VK_TRUE,3000000000ULL));
    pending=0;
    CHECK(vkMapMemory(device,memory,0,VK_WHOLE_SIZE,0,&mapped));
    if(!(mp.memoryTypes[mem].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)) {
        VkMappedMemoryRange range={.sType=VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,.memory=memory,.offset=0,.size=VK_WHOLE_SIZE};
        CHECK(vkInvalidateMappedMemoryRanges(device,1,&range));
    }
    for(unsigned i=0;i<size/4;i++) {
        uint32_t actual; memcpy(&actual,(char*)mapped+i*4,4);
        if(actual!=pattern) { printf("Readback mismatch at word %u: 0x%08x\n",i,actual); goto cleanup; }
    }
    printf("GPU buffer readback: 64/64 words match 0x%08x\n",pattern);
    puts("PLAYFORGE_ANDROID_VULKAN_OK");
    vkUnmapMemory(device,memory);
    mapped=NULL;
    if(triangle_probe(device,queue,pool,&mp,buffer,memory,mem)!=0) goto cleanup;
    result=0;
cleanup:
    // On an uncompleted submission, never destroy in-use resources. This dedicated
    // process exits immediately; the parent also applies an external deadline.
    if(pending) { puts("Submission incomplete; ending dedicated probe"); _Exit(1); }
    if(mapped) vkUnmapMemory(device,memory);
    if(fence) vkDestroyFence(device,fence,NULL);
    if(pool) vkDestroyCommandPool(device,pool,NULL);
    if(buffer) vkDestroyBuffer(device,buffer,NULL);
    if(memory) vkFreeMemory(device,memory,NULL);
    if(device) vkDestroyDevice(device,NULL);
    if(instance) vkDestroyInstance(instance,NULL);
    free(families); free(devices);
    return result;
}
