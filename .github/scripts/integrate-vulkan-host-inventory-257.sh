#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/src/main/cpp/vulkan_probe.c")
s=p.read_text()
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
s=one(s,'static void report_capabilities(VkPhysicalDevice physical, const VkPhysicalDeviceProperties *properties) {',r'''static void report_external_buffer(VkInstance instance, VkPhysicalDevice physical, VkExternalMemoryHandleTypeFlagBits type, const char *name) {
    PFN_vkGetPhysicalDeviceExternalBufferProperties fn=(PFN_vkGetPhysicalDeviceExternalBufferProperties)vkGetInstanceProcAddr(instance,"vkGetPhysicalDeviceExternalBufferProperties");
    if(!fn) { printf("PF257_BUFFER %s query=unavailable\n",name); return; }
    VkPhysicalDeviceExternalBufferInfo info={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_BUFFER_INFO,.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT,.handleType=type};
    VkExternalBufferProperties out={.sType=VK_STRUCTURE_TYPE_EXTERNAL_BUFFER_PROPERTIES};
    fn(physical,&info,&out);
    VkExternalMemoryProperties v=out.externalMemoryProperties;
    printf("PF257_BUFFER %s export=%u import=%u dedicated_only=%u compatible=0x%x\n",name,
        !!(v.externalMemoryFeatures&VK_EXTERNAL_MEMORY_FEATURE_EXPORTABLE_BIT),
        !!(v.externalMemoryFeatures&VK_EXTERNAL_MEMORY_FEATURE_IMPORTABLE_BIT),
        !!(v.externalMemoryFeatures&VK_EXTERNAL_MEMORY_FEATURE_DEDICATED_ONLY_BIT),(unsigned)v.compatibleHandleTypes);
}
static void report_capabilities(VkInstance instance, uint32_t instance_api, VkPhysicalDevice physical, const VkPhysicalDeviceProperties *properties) {''')
s=one(s,'"VK_EXT_graphics_pipeline_library"};', '''"VK_EXT_graphics_pipeline_library",
        "VK_KHR_external_memory_fd","VK_EXT_external_memory_dma_buf","VK_EXT_image_drm_format_modifier",
        "VK_EXT_queue_family_foreign","VK_KHR_external_semaphore_fd","VK_KHR_external_fence_fd",
        "VK_ANDROID_external_memory_android_hardware_buffer","VK_EXT_external_memory_host",
        "VK_KHR_timeline_semaphore","VK_KHR_synchronization2","VK_KHR_dynamic_rendering"};''')
s=one(s,'uint32_t count=0;\n    if(vkEnumerateDeviceExtensionProperties', 'int dma=0,opaque=0,ahb=0,modifier=0,foreign=0;\n    uint32_t count=0;\n    if(vkEnumerateDeviceExtensionProperties')
s=one(s,'            for(size_t k=0;k<sizeof(names)/sizeof(names[0]);k++) {',r'''            printf("PF257_DEVICE_EXTENSION_COUNT=%u\n",count);
            for(uint32_t j=0;j<count;j++) {
                const char *n=ext[j].extensionName;
                if(count<=512) printf("PF257_EXT %s %u\n",n,ext[j].specVersion);
                dma|=!strcmp(n,"VK_EXT_external_memory_dma_buf");
                opaque|=!strcmp(n,"VK_KHR_external_memory_fd");
                ahb|=!strcmp(n,"VK_ANDROID_external_memory_android_hardware_buffer");
                modifier|=!strcmp(n,"VK_EXT_image_drm_format_modifier");
                foreign|=!strcmp(n,"VK_EXT_queue_family_foreign");
            }
            printf("PF257_EXTENSION_LIST_COMPLETE=%u\n",count<=512);
            for(size_t k=0;k<sizeof(names)/sizeof(names[0]);k++) {''')
s=one(s,'    VkPhysicalDeviceFeatures features;',r'''    if(instance_api>=VK_API_VERSION_1_1 && properties->apiVersion>=VK_API_VERSION_1_1) {
        if(dma) report_external_buffer(instance,physical,VK_EXTERNAL_MEMORY_HANDLE_TYPE_DMA_BUF_BIT_EXT,"DMA_BUF");
        else puts("PF257_BUFFER DMA_BUF extension_absent");
        if(opaque) report_external_buffer(instance,physical,VK_EXTERNAL_MEMORY_HANDLE_TYPE_OPAQUE_FD_BIT,"OPAQUE_FD");
        else puts("PF257_BUFFER OPAQUE_FD extension_absent");
        if(ahb) report_external_buffer(instance,physical,(VkExternalMemoryHandleTypeFlagBits)0x00000400,"ANDROID_HARDWARE_BUFFER");
        else puts("PF257_BUFFER ANDROID_HARDWARE_BUFFER extension_absent");
    } else puts("PF257_EXTERNAL_BUFFER_QUERY=unavailable_api");
    VkPhysicalDeviceMemoryProperties memprops;
    vkGetPhysicalDeviceMemoryProperties(physical,&memprops);
    for(uint32_t i=0;i<memprops.memoryTypeCount;i++) {
        printf("PF257_MEMORY_TYPE %u flags=0x%x heap=%u\n",i,(unsigned)memprops.memoryTypes[i].propertyFlags,memprops.memoryTypes[i].heapIndex);
    }
    printf("PF257_ANDROID_VENUS_ADVERTISED_REQUIREMENTS=%u\n",
        properties->apiVersion>=VK_API_VERSION_1_1 && dma && modifier && foreign);
    puts("PF257_INVENTORY_SCOPE=advertised_features_and_buffer_queries_only_no_export_or_guest_mapping");
    puts("PF257_HOST_INVENTORY_COMPLETE");
    VkPhysicalDeviceFeatures features;''')
s=one(s,'    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="PlayForge Vulkan probe",.apiVersion=VK_API_VERSION_1_0};',r'''    uint32_t loader_api=VK_API_VERSION_1_0;
    PFN_vkEnumerateInstanceVersion query_version=(PFN_vkEnumerateInstanceVersion)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceVersion");
    if(query_version && query_version(&loader_api)!=VK_SUCCESS) loader_api=VK_API_VERSION_1_0;
    uint32_t instance_api=loader_api>=VK_API_VERSION_1_1?VK_API_VERSION_1_1:VK_API_VERSION_1_0;
    printf("PF257_LOADER_API=%u.%u.%u\n",VK_VERSION_MAJOR(loader_api),VK_VERSION_MINOR(loader_api),VK_VERSION_PATCH(loader_api));
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="PlayForge Vulkan probe",.apiVersion=instance_api};''')
s=one(s,'    report_capabilities(physical,&properties);','    report_capabilities(instance,instance_api,physical,&properties);')
p.write_text(s)
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
a=s.index('    private fun testAndroidVulkan():')
b=s.index('\n    // Static presence inventory',a)
part=s[a:b]
part=one(part,'''                val bytes = ByteArray(16384)
                val count = input.read(bytes)
                if (count > 0) String(bytes, 0, count, Charsets.UTF_8) else ""''','''                check(output.length() <= 65536L) { "Vulkan inventory output exceeds 64 KiB" }
                input.readBytes().toString(Charsets.UTF_8)''')
part=one(part,'''                report.lineSequence().any { it.trim() == "PLAYFORGE_VULKAN_TRIANGLE_OK" }''','''                report.lineSequence().any { it.trim() == "PLAYFORGE_VULKAN_TRIANGLE_OK" } &&
                report.lineSequence().any { it.trim() == "PF257_HOST_INVENTORY_COMPLETE" } &&
                report.lineSequence().any { it.trim() == "PF257_EXTENSION_LIST_COMPLETE=1" }''')
p.write_text(s[:a]+part+s[b:])
PY
git diff --check
echo PLAYFORGE_257_HOST_INVENTORY_PREPARED
