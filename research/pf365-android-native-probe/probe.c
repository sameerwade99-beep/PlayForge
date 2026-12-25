/* PF365: standalone native Android capability probe. No runtime/module or game access. */
#include <jni.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl32.h>
#include <GLES2/gl2ext.h>
#include <vulkan/vulkan.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#include <ctype.h>
static char report[65536]; static size_t used; static jmp_buf failure;
static void logline(const char *fmt,...){if(used>=sizeof(report)-1)return;va_list a;va_start(a,fmt);int n=vsnprintf(report+used,sizeof(report)-used,fmt,a);va_end(a);if(n>0){size_t k=(size_t)n;used+=k<sizeof(report)-used?k:sizeof(report)-used-1;}}
static void require(int ok,const char *what){if(!ok){logline("PF365_TEST_FAILED stage=%s\n",what);longjmp(failure,1);}}
static void glcheck(const char *what){GLenum e=glGetError();if(e){logline("PF365_GL_ERROR stage=%s code=0x%x\n",what,e);longjmp(failure,1);}}
static void safe_string(const char *key,const char *raw){char buf[256];size_t i=0;if(!raw)raw="(null)";while(raw[i]&&i<sizeof(buf)-1){unsigned char c=(unsigned char)raw[i];buf[i]=(c>=32&&c<=126)?c:'?';i++;}buf[i]=0;logline("%s=%s\n",key,buf);}
static int gl_has(const char *name){GLint n=0;glGetIntegerv(GL_NUM_EXTENSIONS,&n);require(n>=0&&n<=4096,"extension count");for(GLint i=0;i<n;i++){const char *s=(const char *)glGetStringi(GL_EXTENSIONS,i);if(s&&!strcmp(s,name))return 1;}return 0;}
static GLuint shader(GLenum type,const char *src){GLuint s=glCreateShader(type);glShaderSource(s,1,&src,NULL);glCompileShader(s);GLint ok;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);require(ok,"shader compile");return s;}
static void fence(void){GLsync s=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);require(s!=NULL,"fence create");GLenum v=glClientWaitSync(s,GL_SYNC_FLUSH_COMMANDS_BIT,1000000000ULL);require(v==GL_ALREADY_SIGNALED||v==GL_CONDITION_SATISFIED,"fence wait");glDeleteSync(s);glcheck("fence");}
static void pixel(int r,int g,int b){unsigned char p[4];glReadPixels(8,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);glcheck("pixel readback");if(abs(p[0]-r)>1||abs(p[1]-g)>1||abs(p[2]-b)>1){logline("PF365_PIXEL_MISMATCH expected=%d,%d,%d actual=%u,%u,%u,%u\n",r,g,b,p[0],p[1],p[2],p[3]);require(0,"pixel mismatch");}}
static void background(void){glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);}
static void draw(void){glDrawArrays(GL_TRIANGLES,0,3);}
static GLuint query(int visible,int ready){GLuint q,got=0;glGenQueries(1,&q);background();glColorMask(GL_FALSE,GL_FALSE,GL_FALSE,GL_FALSE);glBeginQuery(GL_ANY_SAMPLES_PASSED,q);if(visible)draw();glEndQuery(GL_ANY_SAMPLES_PASSED);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glcheck("query");if(ready){fence();glGetQueryObjectuiv(q,GL_QUERY_RESULT,&got);require((got!=0)==visible,"query result");}return q;}
typedef void (GL_APIENTRYP begin_fn)(GLuint,GLenum);typedef void (GL_APIENTRYP end_fn)(void);
static void mode(begin_fn begin,end_fn end,GLenum m,int visible,int clear,int ready){GLuint q=query(visible,ready);background();begin(q,m);if(clear){glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);}else draw();end();glcheck("conditional render");fence();pixel(visible?0:255,visible&&!clear?255:0,visible&&clear?255:0);glDeleteQueries(1,&q);glcheck("delete query");logline("PF365_CONDITIONAL_PIXEL_OK mode=0x%x query=%d clear=%d ready=%d\n",m,visible,clear,ready);}
static EGLDisplay display=EGL_NO_DISPLAY;static EGLContext context=EGL_NO_CONTEXT;static EGLSurface surface=EGL_NO_SURFACE;
static void egl_test(void){
    display=eglGetDisplay(EGL_DEFAULT_DISPLAY);require(display!=EGL_NO_DISPLAY,"egl display");
    EGLint major=0,minor=0;require(eglInitialize(display,&major,&minor),"egl initialize");logline("PF365_NATIVE_EGL_VERSION=%d.%d\n",major,minor);
    require(eglBindAPI(EGL_OPENGL_ES_API),"bind ES");
    EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig cfg;EGLint n;require(eglChooseConfig(display,ca,&cfg,1,&n)&&n==1,"RGBA pbuffer config");
    EGLint pa[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE};surface=eglCreatePbufferSurface(display,cfg,pa);require(surface!=EGL_NO_SURFACE,"pbuffer");
    /* Match reviewed engine's EGL client version 3, not a desktop/version override. */
    EGLint ea[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};context=eglCreateContext(display,cfg,EGL_NO_CONTEXT,ea);require(context!=EGL_NO_CONTEXT,"GLES client3 context");require(eglMakeCurrent(display,surface,surface,context),"make current");
    EGLint client=0;require(eglQueryContext(display,context,EGL_CONTEXT_CLIENT_VERSION,&client),"EGL client query");logline("PF365_EGL_CLIENT_VERSION=%d\n",client);
    safe_string("PF365_GL_VENDOR",(const char *)glGetString(GL_VENDOR));safe_string("PF365_GL_RENDERER",(const char *)glGetString(GL_RENDERER));safe_string("PF365_NATIVE_GL_VERSION",(const char *)glGetString(GL_VERSION));safe_string("PF365_NATIVE_GLSL_VERSION",(const char *)glGetString(GL_SHADING_LANGUAGE_VERSION));
    const char *renderer=(const char *)glGetString(GL_RENDERER);require(renderer&&strstr(renderer,"Adreno")!=NULL,"Adreno native context");require(client==3,"EGL client3");
    GLint gl_major,gl_minor;glGetIntegerv(GL_MAJOR_VERSION,&gl_major);glGetIntegerv(GL_MINOR_VERSION,&gl_minor);logline("PF365_NATIVE_GL_MAJOR_MINOR=%d.%d\n",gl_major,gl_minor);require(gl_major>=3,"GLES3");
    const char *keys[]={"GL_NV_conditional_render","GL_EXT_base_instance","GL_NV_viewport_array","GL_EXT_texture_query_lod","GL_EXT_disjoint_timer_query","GL_EXT_color_buffer_float","GL_EXT_shader_io_blocks","GL_EXT_draw_buffers_indexed","GL_EXT_gpu_shader5","GL_EXT_geometry_shader","GL_EXT_tessellation_shader","GL_KHR_debug","GL_NV_occlusion_query_samples"};
    for(size_t i=0;i<sizeof(keys)/sizeof(keys[0]);i++)logline("PF365_NATIVE_GL_EXTENSION %s=%d\n",keys[i],gl_has(keys[i]));
    GLint color,drawbuf,samples;glGetIntegerv(GL_MAX_COLOR_ATTACHMENTS,&color);glGetIntegerv(GL_MAX_DRAW_BUFFERS,&drawbuf);glGetIntegerv(GL_MAX_SAMPLES,&samples);logline("PF365_NATIVE_GL_LIMITS color=%d draw=%d samples=%d\n",color,drawbuf,samples);glcheck("native GL caps");
    GLint count=0;glGetIntegerv(GL_NUM_EXTENSIONS,&count);require(count>=0&&count<=512,"native extension list bound");
    logline("PF365_NATIVE_GL_EXTENSIONS_BEGIN count=%d\n",count);
    for(GLint i=0;i<count;i++)safe_string("EXT",(const char *)glGetStringi(GL_EXTENSIONS,i));
    logline("PF365_NATIVE_GL_EXTENSIONS_END\n");
    if(!gl_has("GL_NV_conditional_render")){logline("PF365_NATIVE_CONDITIONAL_UNAVAILABLE_NO_CALLS\n");return;}
    begin_fn begin=(begin_fn)eglGetProcAddress("glBeginConditionalRenderNV");end_fn end=(end_fn)eglGetProcAddress("glEndConditionalRenderNV");require(begin&&end,"NV conditional dispatch");
    const char *vs_src="#version 300 es\nvoid main(){const vec2 a[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));gl_Position=vec4(a[gl_VertexID],0,1);}";
    const char *fs_src="#version 300 es\nprecision highp float;out vec4 c;void main(){c=vec4(0,1,0,1);}";
    GLuint vs=shader(GL_VERTEX_SHADER,vs_src),fs=shader(GL_FRAGMENT_SHADER,fs_src),pr=glCreateProgram();glAttachShader(pr,vs);glAttachShader(pr,fs);glLinkProgram(pr);GLint ok;glGetProgramiv(pr,GL_LINK_STATUS,&ok);require(ok,"program link");glUseProgram(pr);
    GLuint vao;glGenVertexArrays(1,&vao);glBindVertexArray(vao);glViewport(0,0,16,16);glDisable(GL_DEPTH_TEST);glDisable(GL_SCISSOR_TEST);glcheck("program");background();draw();fence();pixel(0,255,0);
    for(GLenum m=0x8e13;m<=0x8e16;m++)for(int v=0;v<=1;v++)for(int k=0;k<=1;k++)mode(begin,end,m,v,k,1);
    for(int v=0;v<=1;v++)mode(begin,end,0x8e13,v,0,0);
    for(int v=0;v<=1;v++){GLuint q=query(v,0);background();GLuint avail=0;glGetQueryObjectuiv(q,GL_QUERY_RESULT_AVAILABLE,&avail);begin(q,0x8e14);draw();end();fence();unsigned char px[4];glReadPixels(8,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);glcheck("pending NO_WAIT");require((px[0]==255&&px[1]==0)||(px[0]==0&&px[1]==255),"NO_WAIT pixel");if(v||avail)require(px[1]==(v?255:0),"NO_WAIT available");logline("PF365_NOWAIT query=%d available_at_sample=%u pixel=%u,%u\n",v,avail,px[0],px[1]);glDeleteQueries(1,&q);}
    GLuint q=query(1,1);begin(q,0x8e13);begin(q,0x8e13);require(glGetError()==GL_INVALID_OPERATION,"nested begin rejected");end();end();require(glGetError()==GL_INVALID_OPERATION,"unpaired end rejected");glDeleteQueries(1,&q);glcheck("query lifecycle");glDeleteVertexArrays(1,&vao);glDeleteProgram(pr);glDeleteShader(vs);glDeleteShader(fs);
    logline("PF365_NATIVE_CONDITIONAL_BOUNDED_PIXEL_SEMANTICS_PASS cases=18 pending_nowait=2 inverted=NOT_TESTED_UNSUPPORTED\n");
}
static void egl_cleanup(void){if(display!=EGL_NO_DISPLAY){eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);if(context!=EGL_NO_CONTEXT)eglDestroyContext(display,context);if(surface!=EGL_NO_SURFACE)eglDestroySurface(display,surface);eglTerminate(display);eglReleaseThread();}display=EGL_NO_DISPLAY;context=EGL_NO_CONTEXT;surface=EGL_NO_SURFACE;}
static int vk_has(const VkExtensionProperties *p,uint32_t n,const char *name){for(uint32_t i=0;i<n;i++)if(!strcmp(p[i].extensionName,name))return 1;return 0;}
static void vk_test(void){
    uint32_t loader=VK_API_VERSION_1_0;PFN_vkEnumerateInstanceVersion ev=(PFN_vkEnumerateInstanceVersion)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceVersion");if(ev&&ev(&loader)!=VK_SUCCESS){logline("PF365_VK_LOADER_FAILED\n");return;}
    logline("PF365_VK_LOADER_VERSION=%u.%u.%u\n",VK_API_VERSION_MAJOR(loader),VK_API_VERSION_MINOR(loader),VK_API_VERSION_PATCH(loader));
    VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="PF365 fixed capability probe",.apiVersion=loader>=VK_API_VERSION_1_1?VK_API_VERSION_1_1:VK_API_VERSION_1_0};
    VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai};VkInstance inst;
    if(vkCreateInstance(&ci,NULL,&inst)!=VK_SUCCESS){logline("PF365_VK_INSTANCE_UNAVAILABLE\n");return;}
    uint32_t n=0;VkPhysicalDevice ds[8];if(vkEnumeratePhysicalDevices(inst,&n,NULL)!=VK_SUCCESS||n==0||n>8||vkEnumeratePhysicalDevices(inst,&n,ds)!=VK_SUCCESS){logline("PF365_VK_DEVICES_UNAVAILABLE\n");goto out;}
    for(uint32_t i=0;i<n;i++){VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(ds[i],&props);if(props.vendorID!=0x5143)continue;
        safe_string("PF365_VK_DEVICE",props.deviceName);logline("PF365_VK_API=%u.%u.%u vendor=0x%x driver=0x%x\n",VK_API_VERSION_MAJOR(props.apiVersion),VK_API_VERSION_MINOR(props.apiVersion),VK_API_VERSION_PATCH(props.apiVersion),props.vendorID,props.driverVersion);
        VkPhysicalDeviceFeatures f;vkGetPhysicalDeviceFeatures(ds[i],&f);
        logline("PF365_VK_CORE_FEATURES logicOp=%u independentBlend=%u dualSrcBlend=%u shaderClipDistance=%u geometryShader=%u tessellationShader=%u depthClamp=%u shaderFloat64=%u fillModeNonSolid=%u alphaToOne=%u\n",f.logicOp,f.independentBlend,f.dualSrcBlend,f.shaderClipDistance,f.geometryShader,f.tessellationShader,f.depthClamp,f.shaderFloat64,f.fillModeNonSolid,f.alphaToOne);
        logline("PF365_VK_LIMITS samplers=%u uniformBuffers=%u timestampComputeAndGraphics=%u\n",props.limits.maxPerStageDescriptorSamplers,props.limits.maxPerStageDescriptorUniformBuffers,props.limits.timestampComputeAndGraphics);
        uint32_t ne=0;VkExtensionProperties ep[512];if(vkEnumerateDeviceExtensionProperties(ds[i],NULL,&ne,NULL)!=VK_SUCCESS||ne>512||vkEnumerateDeviceExtensionProperties(ds[i],NULL,&ne,ep)!=VK_SUCCESS){logline("PF365_VK_EXTENSIONS_UNAVAILABLE\n");goto out;}
        const char *ext[]={"VK_EXT_conditional_rendering","VK_EXT_transform_feedback","VK_EXT_depth_clip_enable","VK_EXT_provoking_vertex","VK_EXT_vertex_attribute_divisor","VK_KHR_vertex_attribute_divisor","VK_EXT_external_memory_dma_buf","VK_EXT_image_drm_format_modifier","VK_ANDROID_external_memory_android_hardware_buffer","VK_KHR_external_memory","VK_KHR_maintenance1","VK_KHR_maintenance5","VK_KHR_timeline_semaphore","VK_KHR_dynamic_rendering","VK_EXT_robustness2","VK_EXT_custom_border_color","VK_EXT_line_rasterization","VK_EXT_border_color_swizzle","VK_KHR_swapchain_mutable_format","VK_KHR_descriptor_update_template"};
        for(size_t j=0;j<sizeof(ext)/sizeof(ext[0]);j++)logline("PF365_VK_EXTENSION %s=%d\n",ext[j],vk_has(ep,ne,ext[j]));
        if(props.apiVersion>=VK_API_VERSION_1_1&&vk_has(ep,ne,"VK_EXT_conditional_rendering")){
            VkPhysicalDeviceConditionalRenderingFeaturesEXT cf={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_CONDITIONAL_RENDERING_FEATURES_EXT};VkPhysicalDeviceFeatures2 f2={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,.pNext=&cf};vkGetPhysicalDeviceFeatures2(ds[i],&f2);logline("PF365_VK_CONDITIONAL_FEATURE conditionalRendering=%u inheritedConditionalRendering=%u\n",cf.conditionalRendering,cf.inheritedConditionalRendering);
        }else logline("PF365_VK_CONDITIONAL_FEATURE NOT_QUERIED_EXTENSION_ABSENT_OR_API_UNSUPPORTED\n");
        logline("PF365_VK_CAPABILITY_QUERY_ONLY_NO_DEVICE_OR_RENDERING\n");goto out;
    }logline("PF365_VK_QUALCOMM_DEVICE_NOT_FOUND\n");
out:vkDestroyInstance(inst,NULL);
}
JNIEXPORT jstring JNICALL Java_com_playforge_diagnostics_graphics365_MainActivity_nativeProbe(JNIEnv *env,jclass cls){(void)cls;used=0;report[0]=0;logline("PF365_NATIVE_ADRENO_CAPABILITY_ONLY no game, no runtime modification, no network\n");
    if(setjmp(failure)==0)egl_test();else logline("PF365_GL_TEST_STOPPED_NO_CAPABILITY_CLAIM\n");
    egl_cleanup();vk_test();logline("PF365_REPORT_END\n");return (*env)->NewStringUTF(env,report);}
