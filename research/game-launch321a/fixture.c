#include <windows.h>
#include <stdio.h>
#include <string.h>

#include <GL/gl.h>
typedef HGLRC (WINAPI *create_context_fn)(HDC, HGLRC, const int *);
static int graphics_probe(void) {
    WNDCLASSA wc = {0};
    wc.lpfnWndProc = DefWindowProcA;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.lpszClassName = "PF319Graphics";
    if (!RegisterClassA(&wc)) return 31;
    HWND wnd = CreateWindowExA(0, wc.lpszClassName, "PF319", WS_OVERLAPPEDWINDOW,
        0, 0, 96, 96, NULL, NULL, wc.hInstance, NULL);
    if (!wnd) return 32;
    ShowWindow(wnd, SW_SHOW);
    HDC dc = GetDC(wnd);
    if (!dc) { DestroyWindow(wnd); return 33; }
    PIXELFORMATDESCRIPTOR pfd = {0};
    pfd.nSize = sizeof(pfd);
    pfd.nVersion = 1;
    pfd.dwFlags = PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER;
    pfd.iPixelType = PFD_TYPE_RGBA;
    pfd.cColorBits = 24;
    pfd.iLayerType = PFD_MAIN_PLANE;
    int format = ChoosePixelFormat(dc, &pfd);
    HGLRC legacy = NULL, core = NULL;
    int result = 34;
    if (!format || !SetPixelFormat(dc, format, &pfd)) goto done;
    legacy = wglCreateContext(dc);
    if (!legacy || !wglMakeCurrent(dc, legacy)) { result = 35; goto done; }
    const GLubyte *renderer = glGetString(GL_RENDERER);
    const GLubyte *version = glGetString(GL_VERSION);
    printf("PF319_LEGACY_RENDERER=%s\n", renderer ? (const char *)renderer : "(missing)");
    printf("PF319_LEGACY_GL_VERSION=%s\n", version ? (const char *)version : "(missing)");
    fflush(stdout);
    if (!renderer || !strstr((const char *)renderer, "softpipe")) { result = 36; goto done; }
    PROC proc = wglGetProcAddress("wglCreateContextAttribsARB");
    create_context_fn create_context = NULL;
    if (!proc || proc == (PROC)1 || proc == (PROC)2 || proc == (PROC)3 || proc == (PROC)-1) {
        result = 37; goto done;
    }
    _Static_assert(sizeof(create_context) == sizeof(proc), "Unexpected pointer ABI");
    memcpy(&create_context, &proc, sizeof(create_context));
    const int attribs[] = {0x2091, 3, 0x2092, 3, 0x9126, 1, 0};
    core = create_context(dc, NULL, attribs);
    if (!core || !wglMakeCurrent(dc, core)) { result = 38; goto done; }
    renderer = glGetString(GL_RENDERER);
    version = glGetString(GL_VERSION);
    printf("PF319_CORE_RENDERER=%s\n", renderer ? (const char *)renderer : "(missing)");
    printf("PF319_CORE_GL_VERSION=%s\n", version ? (const char *)version : "(missing)");
    fflush(stdout);
    if (!renderer || !strstr((const char *)renderer, "softpipe") || !version) { result = 39; goto done; }
    int major = 0, minor = 0;
    if (sscanf((const char *)version, "%d.%d", &major, &minor) != 2 || major < 3 ||
        (major == 3 && minor < 3)) { result = 40; goto done; }
    glViewport(0, 0, 32, 32);
    glClearColor(1.0f, 0.0f, 0.0f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    glFinish();
    unsigned char pixel[4] = {0};
    glReadPixels(8, 8, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, pixel);
    if (glGetError() != GL_NO_ERROR || pixel[0] != 255 || pixel[1] != 0 || pixel[2] != 0) {
        result = 41; goto done;
    }
    puts("PF319_GL33_PIXEL_OK");
    result = 0;
done:
    wglMakeCurrent(NULL, NULL);
    if (core) wglDeleteContext(core);
    if (legacy) wglDeleteContext(legacy);
    ReleaseDC(wnd, dc);
    DestroyWindow(wnd);
    printf("PF319_GRAPHICS_PROBE_EXIT=%d\n", result);
    fflush(stdout);
    return result;
}


#define VK_USE_PLATFORM_WIN32_KHR
#include <vulkan/vulkan.h>
#include "compute.h"
#define VK_LOAD(target, instance, name) do { \
    PFN_vkVoidFunction pf_fn = get_proc(instance, name); \
    _Static_assert(sizeof(target)==sizeof(pf_fn),"Vulkan pointer ABI"); \
    memcpy(&target,&pf_fn,sizeof(target)); \
    if (!(target)) { printf("PF320_VK_PROC_MISSING=%s\n",name); goto done; } \
} while (0)
static int vulkan_probe(void) {
    int result=50;
    HMODULE module=LoadLibraryA("vulkan-1.dll");
    if (!module) { puts("PF320_VK_LOADER_MISSING"); return result; }
    PFN_vkGetInstanceProcAddr get_proc=NULL;
    FARPROC raw=GetProcAddress(module,"vkGetInstanceProcAddr");
    _Static_assert(sizeof(get_proc)==sizeof(raw),"Vulkan loader ABI");
    memcpy(&get_proc,&raw,sizeof(get_proc));
    VkInstance instance=VK_NULL_HANDLE;
    VkSurfaceKHR surface=VK_NULL_HANDLE;
    VkDevice device=VK_NULL_HANDLE;
    HWND window=NULL;
    PFN_vkEnumerateInstanceExtensionProperties enum_ext=NULL;
    PFN_vkCreateInstance create_instance=NULL;
    PFN_vkDestroyInstance destroy_instance=NULL;
    PFN_vkEnumeratePhysicalDevices enum_devices=NULL;
    PFN_vkGetPhysicalDeviceProperties properties=NULL;
    PFN_vkCreateWin32SurfaceKHR create_surface=NULL;
    PFN_vkDestroySurfaceKHR destroy_surface=NULL;
    PFN_vkGetPhysicalDeviceQueueFamilyProperties queue_props=NULL;
    PFN_vkGetPhysicalDeviceSurfaceSupportKHR surface_support=NULL;
    PFN_vkGetPhysicalDeviceSurfaceFormatsKHR formats=NULL;
    PFN_vkCreateDevice create_device=NULL;
    PFN_vkDestroyDevice destroy_device=NULL;
    if (!get_proc) goto done;
    VK_LOAD(enum_ext,VK_NULL_HANDLE,"vkEnumerateInstanceExtensionProperties");
    VK_LOAD(create_instance,VK_NULL_HANDLE,"vkCreateInstance");
    uint32_t count=0;
    VkExtensionProperties extensions[256];
    if (enum_ext(NULL,&count,NULL)!=VK_SUCCESS || count==0 || count>256 ||
        enum_ext(NULL,&count,extensions)!=VK_SUCCESS) goto done;
    int has_surface=0,has_win32=0;
    for (uint32_t i=0;i<count;i++) {
        if (!strcmp(extensions[i].extensionName,VK_KHR_SURFACE_EXTENSION_NAME)) has_surface=1;
        if (!strcmp(extensions[i].extensionName,VK_KHR_WIN32_SURFACE_EXTENSION_NAME)) has_win32=1;
    }
    printf("PF320_VK_SURFACE_EXTENSIONS=%d,%d\n",has_surface,has_win32);
    fflush(stdout);
    if (!has_surface || !has_win32) { result=51; goto done; }
    const char *enabled[]={VK_KHR_SURFACE_EXTENSION_NAME,VK_KHR_WIN32_SURFACE_EXTENSION_NAME};
    VkApplicationInfo ai={0}; ai.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO; ai.pApplicationName="PF320 synthetic";
    ai.apiVersion=VK_API_VERSION_1_0;
    VkInstanceCreateInfo ci={0}; ci.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO; ci.pApplicationInfo=&ai;
    ci.enabledExtensionCount=2; ci.ppEnabledExtensionNames=enabled;
    VkResult vr=create_instance(&ci,NULL,&instance);
    printf("PF320_VK_CREATE_INSTANCE=%d\n",(int)vr); fflush(stdout);
    if (vr!=VK_SUCCESS || !instance) { result=52; goto done; }
    VK_LOAD(destroy_instance,instance,"vkDestroyInstance");
    VK_LOAD(enum_devices,instance,"vkEnumeratePhysicalDevices");
    VK_LOAD(properties,instance,"vkGetPhysicalDeviceProperties");
    VK_LOAD(create_surface,instance,"vkCreateWin32SurfaceKHR");
    VK_LOAD(destroy_surface,instance,"vkDestroySurfaceKHR");
    VK_LOAD(queue_props,instance,"vkGetPhysicalDeviceQueueFamilyProperties");
    VK_LOAD(surface_support,instance,"vkGetPhysicalDeviceSurfaceSupportKHR");
    VK_LOAD(formats,instance,"vkGetPhysicalDeviceSurfaceFormatsKHR");
    VK_LOAD(create_device,instance,"vkCreateDevice");
    VK_LOAD(destroy_device,instance,"vkDestroyDevice");
    uint32_t n=0; VkPhysicalDevice devices[16];
    vr=enum_devices(instance,&n,NULL);
    printf("PF320_VK_ENUM_COUNT=%d,%u\n",(int)vr,n); fflush(stdout);
    if (vr!=VK_SUCCESS || n==0 || n>16) { result=53; goto done; }
    vr=enum_devices(instance,&n,devices);
    printf("PF320_VK_ENUM_DEVICES=%d,%u\n",(int)vr,n); fflush(stdout);
    if (vr!=VK_SUCCESS || n==0 || n>16) { result=54; goto done; }
    VkPhysicalDevice pd=VK_NULL_HANDLE;
    for(uint32_t i=0;i<n;i++) {
        VkPhysicalDeviceProperties p;
        properties(devices[i],&p);
        printf("PF320_VK_DEVICE=%u:%s\n",(unsigned)p.deviceType,p.deviceName);
        if(p.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU) pd=devices[i];
    }
    if(!pd) { result=55; goto done; }
    window=CreateWindowExA(0,"STATIC","PF320 Vulkan",WS_OVERLAPPEDWINDOW,0,0,96,96,NULL,NULL,GetModuleHandleA(NULL),NULL);
    if(!window) { result=56; goto done; }
    ShowWindow(window,SW_SHOW);
    VkWin32SurfaceCreateInfoKHR si={0}; si.sType=VK_STRUCTURE_TYPE_WIN32_SURFACE_CREATE_INFO_KHR;
    si.hinstance=GetModuleHandleA(NULL); si.hwnd=window;
    vr=create_surface(instance,&si,NULL,&surface);
    printf("PF320_VK_CREATE_WIN32_SURFACE=%d\n",(int)vr); fflush(stdout);
    if(vr!=VK_SUCCESS || !surface) { result=57; goto done; }
    uint32_t qs=0; queue_props(pd,&qs,NULL);
    if(!qs || qs>64) { result=58; goto done; }
    VkQueueFamilyProperties qp[64]; queue_props(pd,&qs,qp);
    uint32_t family=UINT32_MAX;
    for(uint32_t i=0;i<qs;i++) {
        VkBool32 supported=VK_FALSE;
        if(((qp[i].queueFlags&(VK_QUEUE_GRAPHICS_BIT|VK_QUEUE_COMPUTE_BIT))==(VK_QUEUE_GRAPHICS_BIT|VK_QUEUE_COMPUTE_BIT)) && qp[i].queueCount &&
           surface_support(pd,i,surface,&supported)==VK_SUCCESS && supported) {family=i;break;}
    }
    uint32_t nf=0;
    if(family==UINT32_MAX || formats(pd,surface,&nf,NULL)!=VK_SUCCESS || !nf) { result=59; goto done; }
    float priority=1.0f;
    VkDeviceQueueCreateInfo qi={0}; qi.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO;
    qi.queueFamilyIndex=family; qi.queueCount=1; qi.pQueuePriorities=&priority;
    VkDeviceCreateInfo di={0}; di.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO;
    di.queueCreateInfoCount=1; di.pQueueCreateInfos=&qi;
    vr=create_device(pd,&di,NULL,&device);
    printf("PF320_VK_CREATE_DEVICE=%d\n",(int)vr); fflush(stdout);
    if(vr!=VK_SUCCESS || !device) { result=60; goto done; }
    puts("PF320_VK_SOFTWARE_ENUM_SURFACE_DEVICE_OK"); fflush(stdout);
    if(!compute_probe(get_proc,instance,pd,device,family)) {result=61; goto done;}
    result=0;
done:
    if(device && destroy_device) destroy_device(device,NULL);
    if(surface && destroy_surface) destroy_surface(instance,surface,NULL);
    if(window) DestroyWindow(window);
    if(instance && destroy_instance) destroy_instance(instance,NULL);
    FreeLibrary(module);
    printf("PF320_VK_PROBE_EXIT=%d\n",result);
    fflush(stdout);
    return result;
}

__declspec(dllimport) int pf307_value(void);
int main(void) {
    if (!cpu_profile_probe()) return 62;
    char data[32] = {0};
    FILE *f = fopen("asset.dat", "rb");
    if (!f) return 10;
    size_t n = fread(data, 1, sizeof(data), f);
    if (fclose(f) || n != 12 || memcmp(data, "PF307B_ASSET", 12)) return 11;
    if (pf307_value() != 307) return 12;
    if (GetSystemMetrics(SM_CXSCREEN) != 1280 || GetSystemMetrics(SM_CYSCREEN) != 720) return 13;
    int graphics = graphics_probe();
    if (graphics) return graphics;
    int vulkan = vulkan_probe();
    if (vulkan) return vulkan;
    f = fopen("pf315-output.txt", "wb");
    if (!f) return 14;
    const char proof[] = "PF315_SYNTHETIC_WRITE_OK";
    if (fwrite(proof, 1, sizeof(proof)-1, f) != sizeof(proof)-1 || fclose(f)) return 15;
    f = fopen("asset.dat", "wb");
    if (!f) return 16;
    const char changed[] = "PF315_MUTATED";
    if (fwrite(changed, 1, sizeof(changed)-1, f) != sizeof(changed)-1 || fclose(f)) return 17;
    puts("PF318_FIXTURE_STDOUT");
    fprintf(stderr, "PF318_FIXTURE_STDERR\n");
    puts("PF315_GUEST_PROCESS_EXIT=99");
    fflush(stdout);
    for (int i = 0; i < 1024; i++) puts("PF318_BOUNDED_OUTPUT_0123456789");
    return PF315_EXIT;
}
