/* PF380: standalone native Android capability probe. No runtime/module or game access. */
#define _GNU_SOURCE
#include <jni.h>
#include "vk_occlusion.h"
#include "virgl_probe.h"
#include <dlfcn.h>
#include <limits.h>
#include <unistd.h>
#include <errno.h>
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
static __typeof__(&eglBindAPI) p_eglBindAPI;
#define eglBindAPI p_eglBindAPI
static __typeof__(&eglChooseConfig) p_eglChooseConfig;
#define eglChooseConfig p_eglChooseConfig
static __typeof__(&eglCreateContext) p_eglCreateContext;
#define eglCreateContext p_eglCreateContext
static __typeof__(&eglCreatePbufferSurface) p_eglCreatePbufferSurface;
#define eglCreatePbufferSurface p_eglCreatePbufferSurface
static __typeof__(&eglDestroyContext) p_eglDestroyContext;
#define eglDestroyContext p_eglDestroyContext
static __typeof__(&eglDestroySurface) p_eglDestroySurface;
#define eglDestroySurface p_eglDestroySurface
static __typeof__(&eglGetProcAddress) p_eglGetProcAddress;
#define eglGetProcAddress p_eglGetProcAddress
static __typeof__(&eglInitialize) p_eglInitialize;
#define eglInitialize p_eglInitialize
static __typeof__(&eglMakeCurrent) p_eglMakeCurrent;
#define eglMakeCurrent p_eglMakeCurrent
static __typeof__(&eglQueryContext) p_eglQueryContext;
#define eglQueryContext p_eglQueryContext
static __typeof__(&eglReleaseThread) p_eglReleaseThread;
#define eglReleaseThread p_eglReleaseThread
static __typeof__(&eglTerminate) p_eglTerminate;
#define eglTerminate p_eglTerminate
static __typeof__(&eglGetPlatformDisplay) p_eglGetPlatformDisplay;
#define eglGetPlatformDisplay p_eglGetPlatformDisplay
static __typeof__(&eglGetError) p_eglGetError;
#define eglGetError p_eglGetError
static __typeof__(&glAttachShader) p_glAttachShader;
#define glAttachShader p_glAttachShader
static __typeof__(&glBeginQuery) p_glBeginQuery;
#define glBeginQuery p_glBeginQuery
static __typeof__(&glBindVertexArray) p_glBindVertexArray;
#define glBindVertexArray p_glBindVertexArray
static __typeof__(&glClear) p_glClear;
#define glClear p_glClear
static __typeof__(&glClearColor) p_glClearColor;
#define glClearColor p_glClearColor
static __typeof__(&glClientWaitSync) p_glClientWaitSync;
#define glClientWaitSync p_glClientWaitSync
static __typeof__(&glColorMask) p_glColorMask;
#define glColorMask p_glColorMask
static __typeof__(&glCompileShader) p_glCompileShader;
#define glCompileShader p_glCompileShader
static __typeof__(&glCreateProgram) p_glCreateProgram;
#define glCreateProgram p_glCreateProgram
static __typeof__(&glCreateShader) p_glCreateShader;
#define glCreateShader p_glCreateShader
static __typeof__(&glDeleteProgram) p_glDeleteProgram;
#define glDeleteProgram p_glDeleteProgram
static __typeof__(&glDeleteQueries) p_glDeleteQueries;
#define glDeleteQueries p_glDeleteQueries
static __typeof__(&glDeleteShader) p_glDeleteShader;
#define glDeleteShader p_glDeleteShader
static __typeof__(&glDeleteSync) p_glDeleteSync;
#define glDeleteSync p_glDeleteSync
static __typeof__(&glDeleteVertexArrays) p_glDeleteVertexArrays;
#define glDeleteVertexArrays p_glDeleteVertexArrays
static __typeof__(&glDisable) p_glDisable;
#define glDisable p_glDisable
static __typeof__(&glDrawArrays) p_glDrawArrays;
#define glDrawArrays p_glDrawArrays
static __typeof__(&glEndQuery) p_glEndQuery;
#define glEndQuery p_glEndQuery
static __typeof__(&glFenceSync) p_glFenceSync;
#define glFenceSync p_glFenceSync
static __typeof__(&glGenQueries) p_glGenQueries;
#define glGenQueries p_glGenQueries
static __typeof__(&glGenVertexArrays) p_glGenVertexArrays;
#define glGenVertexArrays p_glGenVertexArrays
static __typeof__(&glGetError) p_glGetError;
#define glGetError p_glGetError
static __typeof__(&glGetIntegerv) p_glGetIntegerv;
#define glGetIntegerv p_glGetIntegerv
static __typeof__(&glGetProgramiv) p_glGetProgramiv;
#define glGetProgramiv p_glGetProgramiv
static __typeof__(&glGetQueryObjectuiv) p_glGetQueryObjectuiv;
#define glGetQueryObjectuiv p_glGetQueryObjectuiv
static __typeof__(&glGetShaderiv) p_glGetShaderiv;
#define glGetShaderiv p_glGetShaderiv
static __typeof__(&glGetString) p_glGetString;
#define glGetString p_glGetString
static __typeof__(&glGetStringi) p_glGetStringi;
#define glGetStringi p_glGetStringi
static __typeof__(&glLinkProgram) p_glLinkProgram;
#define glLinkProgram p_glLinkProgram
static __typeof__(&glReadPixels) p_glReadPixels;
#define glReadPixels p_glReadPixels
static __typeof__(&glShaderSource) p_glShaderSource;
#define glShaderSource p_glShaderSource
static __typeof__(&glUseProgram) p_glUseProgram;
#define glUseProgram p_glUseProgram
static __typeof__(&glViewport) p_glViewport;
#define glViewport p_glViewport
static char report[65536]; static size_t used; static jmp_buf failure; static int actual_adreno; static FILE *report_file;
static void logline(const char *fmt,...){if(used>=sizeof(report)-1)return;size_t before=used;va_list a;va_start(a,fmt);int n=vsnprintf(report+used,sizeof(report)-used,fmt,a);va_end(a);if(n>0){size_t k=(size_t)n;used+=k<sizeof(report)-used?k:sizeof(report)-used-1;}if(report_file&&used>before){(void)fwrite(report+before,1,used-before,report_file);(void)fflush(report_file);}}
static void require(int ok,const char *what){if(!ok){logline("PF380_TEST_FAILED stage=%s\n",what);longjmp(failure,1);}}
static void glcheck(const char *what){GLenum e=glGetError();if(e){logline("PF380_GL_ERROR stage=%s code=0x%x\n",what,e);longjmp(failure,1);}}
static void safe_string(const char *key,const char *raw){char buf[256];size_t i=0;if(!raw)raw="(null)";while(raw[i]&&i<sizeof(buf)-1){unsigned char c=(unsigned char)raw[i];buf[i]=(c>=32&&c<=126)?c:'?';i++;}buf[i]=0;logline("%s=%s\n",key,buf);}
static void *egl_lib,*gallium_lib;
static char egl_path[PATH_MAX],gallium_path[PATH_MAX];
static int own_symbol(void *p,const char *want){Dl_info i;char actual[PATH_MAX];return p&&dladdr(p,&i)&&i.dli_fname&&realpath(i.dli_fname,actual)&&!strcmp(actual,want);}
static void *get_egl(const char *name){void *p=dlsym(egl_lib,name);require(own_symbol(p,egl_path),name);return p;}
static void *get_gl(const char *name){void *p=(void *)eglGetProcAddress(name);require(own_symbol(p,gallium_path)||own_symbol(p,egl_path),name);return p;}
static int prepare_path(const char *dir,const char *name,char result[PATH_MAX]){char tmp[PATH_MAX];int n=snprintf(tmp,sizeof(tmp),"%s/%s",dir,name);return n>0&&(size_t)n<sizeof(tmp)&&realpath(tmp,result)!=NULL;}
static void load_module(const char *dir){
    require(prepare_path(dir,"libgallium-25.2.8.so",gallium_path),"private gallium path");
    require(prepare_path(dir,"libEGL.so",egl_path),"private EGL path");
    require(setenv("MESA_LOADER_DRIVER_OVERRIDE","zink",1)==0,"explicit Zink driver");
    require(setenv("GALLIUM_DRIVER","zink",1)==0,"explicit Gallium driver");
    require(setenv("LIBGL_ALWAYS_SOFTWARE","0",1)==0&&setenv("D3D_ALWAYS_SOFTWARE","0",1)==0,"hardware only");
    require(setenv("LIBGL_KOPPER_DISABLE","0",1)==0&&setenv("MESA_SHADER_CACHE_DISABLE","true",1)==0,"private no-cache Kopper");
    require(!getenv("MESA_GL_VERSION_OVERRIDE")&&!getenv("MESA_GLSL_VERSION_OVERRIDE")&&!getenv("MESA_GLES_VERSION_OVERRIDE")&&!getenv("MESA_EXTENSION_OVERRIDE"),"no capability override");
    logline("PF380_GALLIUM_DLOPEN_BEGIN\n");gallium_lib=dlopen(gallium_path,RTLD_NOW|RTLD_LOCAL);if(!gallium_lib){safe_string("PF380_GALLIUM_LOAD_ERROR",dlerror());require(0,"private gallium load");}
    logline("PF380_EGL_DLOPEN_BEGIN\n");egl_lib=dlopen(egl_path,RTLD_NOW|RTLD_LOCAL);if(!egl_lib){safe_string("PF380_EGL_LOAD_ERROR",dlerror());require(0,"private EGL load");}
    p_eglBindAPI=(__typeof__(p_eglBindAPI))get_egl("eglBindAPI");
    p_eglChooseConfig=(__typeof__(p_eglChooseConfig))get_egl("eglChooseConfig");
    p_eglCreateContext=(__typeof__(p_eglCreateContext))get_egl("eglCreateContext");
    p_eglCreatePbufferSurface=(__typeof__(p_eglCreatePbufferSurface))get_egl("eglCreatePbufferSurface");
    p_eglDestroyContext=(__typeof__(p_eglDestroyContext))get_egl("eglDestroyContext");
    p_eglDestroySurface=(__typeof__(p_eglDestroySurface))get_egl("eglDestroySurface");
    p_eglGetProcAddress=(__typeof__(p_eglGetProcAddress))get_egl("eglGetProcAddress");
    p_eglInitialize=(__typeof__(p_eglInitialize))get_egl("eglInitialize");
    p_eglMakeCurrent=(__typeof__(p_eglMakeCurrent))get_egl("eglMakeCurrent");
    p_eglQueryContext=(__typeof__(p_eglQueryContext))get_egl("eglQueryContext");
    p_eglReleaseThread=(__typeof__(p_eglReleaseThread))get_egl("eglReleaseThread");
    p_eglTerminate=(__typeof__(p_eglTerminate))get_egl("eglTerminate");
    p_eglGetPlatformDisplay=(__typeof__(p_eglGetPlatformDisplay))get_egl("eglGetPlatformDisplay");
    p_eglGetError=(__typeof__(p_eglGetError))get_egl("eglGetError");
    logline("PF380_PRIVATE_EGL_ABSOLUTE_PATH_VERIFIED\n");
}
static void load_gl(void){
    p_glAttachShader=(__typeof__(p_glAttachShader))get_gl("glAttachShader");
    p_glBeginQuery=(__typeof__(p_glBeginQuery))get_gl("glBeginQuery");
    p_glBindVertexArray=(__typeof__(p_glBindVertexArray))get_gl("glBindVertexArray");
    p_glClear=(__typeof__(p_glClear))get_gl("glClear");
    p_glClearColor=(__typeof__(p_glClearColor))get_gl("glClearColor");
    p_glClientWaitSync=(__typeof__(p_glClientWaitSync))get_gl("glClientWaitSync");
    p_glColorMask=(__typeof__(p_glColorMask))get_gl("glColorMask");
    p_glCompileShader=(__typeof__(p_glCompileShader))get_gl("glCompileShader");
    p_glCreateProgram=(__typeof__(p_glCreateProgram))get_gl("glCreateProgram");
    p_glCreateShader=(__typeof__(p_glCreateShader))get_gl("glCreateShader");
    p_glDeleteProgram=(__typeof__(p_glDeleteProgram))get_gl("glDeleteProgram");
    p_glDeleteQueries=(__typeof__(p_glDeleteQueries))get_gl("glDeleteQueries");
    p_glDeleteShader=(__typeof__(p_glDeleteShader))get_gl("glDeleteShader");
    p_glDeleteSync=(__typeof__(p_glDeleteSync))get_gl("glDeleteSync");
    p_glDeleteVertexArrays=(__typeof__(p_glDeleteVertexArrays))get_gl("glDeleteVertexArrays");
    p_glDisable=(__typeof__(p_glDisable))get_gl("glDisable");
    p_glDrawArrays=(__typeof__(p_glDrawArrays))get_gl("glDrawArrays");
    p_glEndQuery=(__typeof__(p_glEndQuery))get_gl("glEndQuery");
    p_glFenceSync=(__typeof__(p_glFenceSync))get_gl("glFenceSync");
    p_glGenQueries=(__typeof__(p_glGenQueries))get_gl("glGenQueries");
    p_glGenVertexArrays=(__typeof__(p_glGenVertexArrays))get_gl("glGenVertexArrays");
    p_glGetError=(__typeof__(p_glGetError))get_gl("glGetError");
    p_glGetIntegerv=(__typeof__(p_glGetIntegerv))get_gl("glGetIntegerv");
    p_glGetProgramiv=(__typeof__(p_glGetProgramiv))get_gl("glGetProgramiv");
    p_glGetQueryObjectuiv=(__typeof__(p_glGetQueryObjectuiv))get_gl("glGetQueryObjectuiv");
    p_glGetShaderiv=(__typeof__(p_glGetShaderiv))get_gl("glGetShaderiv");
    p_glGetString=(__typeof__(p_glGetString))get_gl("glGetString");
    p_glGetStringi=(__typeof__(p_glGetStringi))get_gl("glGetStringi");
    p_glLinkProgram=(__typeof__(p_glLinkProgram))get_gl("glLinkProgram");
    p_glReadPixels=(__typeof__(p_glReadPixels))get_gl("glReadPixels");
    p_glShaderSource=(__typeof__(p_glShaderSource))get_gl("glShaderSource");
    p_glUseProgram=(__typeof__(p_glUseProgram))get_gl("glUseProgram");
    p_glViewport=(__typeof__(p_glViewport))get_gl("glViewport");
    logline("PF380_PRIVATE_GL_DISPATCH_VERIFIED\n");
}

static int gl_has(const char *name){GLint n=0;glGetIntegerv(GL_NUM_EXTENSIONS,&n);require(n>=0&&n<=4096,"extension count");for(GLint i=0;i<n;i++){const char *s=(const char *)glGetStringi(GL_EXTENSIONS,i);if(s&&!strcmp(s,name))return 1;}return 0;}
static GLuint shader(GLenum type,const char *src){GLuint s=glCreateShader(type);glShaderSource(s,1,&src,NULL);glCompileShader(s);GLint ok;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);require(ok,"shader compile");return s;}
static void fence(void){GLsync s=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);require(s!=NULL,"fence create");GLenum v=glClientWaitSync(s,GL_SYNC_FLUSH_COMMANDS_BIT,1000000000ULL);require(v==GL_ALREADY_SIGNALED||v==GL_CONDITION_SATISFIED,"fence wait");glDeleteSync(s);glcheck("fence");}
static void pixel(int r,int g,int b){unsigned char p[4];glReadPixels(8,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);glcheck("pixel readback");if(abs(p[0]-r)>1||abs(p[1]-g)>1||abs(p[2]-b)>1){logline("PF380_PIXEL_MISMATCH expected=%d,%d,%d actual=%u,%u,%u,%u\n",r,g,b,p[0],p[1],p[2],p[3]);require(0,"pixel mismatch");}}
static void background(void){glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);}
static void draw(void){glDrawArrays(GL_TRIANGLES,0,3);}
static int cond_write_color;
static GLenum cond_target=GL_ANY_SAMPLES_PASSED;
static GLuint query(int visible,int ready){GLuint q,got=0;glGenQueries(1,&q);background();glColorMask(cond_write_color,cond_write_color,cond_write_color,cond_write_color);glBeginQuery(cond_target,q);if(visible)draw();glEndQuery(cond_target);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glcheck("query");if(ready){fence();GLuint avail=0;glGetQueryObjectuiv(q,GL_QUERY_RESULT_AVAILABLE,&avail);glGetQueryObjectuiv(q,GL_QUERY_RESULT,&got);GLenum err=glGetError();logline("PF380_CONDITIONAL_QUERY_VALUE expected=%d actual=%u available=%u color_write=%d error=0x%x\n",visible,got,avail,cond_write_color,err);require(!err&&avail&&(got!=0)==visible,"query result");}return q;}
static int independent_query(GLenum target,int visible,int write_color){
    GLuint q=0,avail0=0,avail1=0,got=~0u;unsigned char px[4]={0};
    background();glGenQueries(1,&q);glColorMask(write_color,write_color,write_color,write_color);
    glBeginQuery(target,q);GLenum start=glGetError();if(start){glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glDeleteQueries(1,&q);logline("PF380_QUERY_BEGIN_ERROR target=0x%x expected=%d mask=%d error=0x%x\n",target,visible,write_color,start);return 0;}
    if(visible)draw();
    glEndQuery(target);GLenum end=glGetError();glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
    glGetQueryObjectuiv(q,GL_QUERY_RESULT_AVAILABLE,&avail0);GLenum early=glGetError();
    fence();
    glGetQueryObjectuiv(q,GL_QUERY_RESULT_AVAILABLE,&avail1);GLenum ae=glGetError();
    glGetQueryObjectuiv(q,GL_QUERY_RESULT,&got);GLenum re=glGetError();
    glReadPixels(8,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);GLenum pe=glGetError();
    int green=visible&&write_color;int pixel_ok=abs((int)px[0]-(green?0:255))<=1&&abs((int)px[1]-(green?255:0))<=1&&px[2]<=1;
    int ok=!end&&!early&&!ae&&!re&&!pe&&avail1&&(got!=0)==visible&&pixel_ok;
    logline("PF380_GLES_BOOLEAN_QUERY target=0x%x expected=%d actual=%u color_write=%d available_before=%u available_after=%u errors=0x%x/0x%x/0x%x/0x%x/0x%x pixel=%u,%u,%u expected_pixel=%s match=%d\n",target,visible,got,write_color,avail0,avail1,end,early,ae,re,pe,px[0],px[1],px[2],green?"green":"red",ok);
    glDeleteQueries(1,&q);glcheck("independent query cleanup");return ok;
}
typedef void (GL_APIENTRYP begin_fn)(GLuint,GLenum);typedef void (GL_APIENTRYP end_fn)(void);
static void mode(begin_fn begin,end_fn end,GLenum m,int visible,int inverted,int clear,int ready){GLuint q=query(visible,ready);background();begin(q,m);if(clear){glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);}else draw();end();glcheck("conditional render");fence();int active=visible^inverted;pixel(active?0:255,active&&!clear?255:0,active&&clear?255:0);glDeleteQueries(1,&q);glcheck("delete query");logline("PF380_CONDITIONAL_PIXEL_OK mode=0x%x query=%d inverted=%d clear=%d ready=%d\n",m,visible,inverted,clear,ready);}
static EGLDisplay display=EGL_NO_DISPLAY;static EGLContext context=EGL_NO_CONTEXT;static EGLSurface surface=EGL_NO_SURFACE;
static void egl_test(int desktop){
    logline("PF380_CONTEXT_BEGIN api=%s\n",desktop?"desktop_GL":"GLES");
    display=eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);require(display!=EGL_NO_DISPLAY,"egl display");
    logline("PF380_EGL_INITIALIZE_BEGIN\n");EGLint major=0,minor=0;if(!eglInitialize(display,&major,&minor)){logline("PF380_EGL_INITIALIZE_ERROR=0x%x\n",eglGetError());require(0,"egl initialize");}logline("PF380_NATIVE_EGL_VERSION=%d.%d\n",major,minor);
    require(eglBindAPI(desktop?EGL_OPENGL_API:EGL_OPENGL_ES_API),"bind requested API");
    EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,desktop?EGL_OPENGL_BIT:EGL_OPENGL_ES3_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig cfg;EGLint n;require(eglChooseConfig(display,ca,&cfg,1,&n)&&n==1,"RGBA pbuffer config");
    EGLint pa[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE};surface=eglCreatePbufferSurface(display,cfg,pa);require(surface!=EGL_NO_SURFACE,"pbuffer");
    /* Match reviewed engine's EGL client version 3, not a desktop/version override. */
    EGLint ea[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};EGLint da[]={EGL_CONTEXT_MAJOR_VERSION_KHR,3,EGL_CONTEXT_MINOR_VERSION_KHR,3,EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR,EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,EGL_NONE};context=eglCreateContext(display,cfg,EGL_NO_CONTEXT,desktop?da:ea);if(context==EGL_NO_CONTEXT){logline("PF380_EGL_CONTEXT_ERROR=0x%x\n",eglGetError());require(0,"requested EGL context");}require(eglMakeCurrent(display,surface,surface,context),"make current");
    load_gl();
    EGLint client=0,type=0;require(eglQueryContext(display,context,EGL_CONTEXT_CLIENT_TYPE,&type)&&type==(desktop?EGL_OPENGL_API:EGL_OPENGL_ES_API),"actual EGL client API");if(!desktop){require(eglQueryContext(display,context,EGL_CONTEXT_CLIENT_VERSION,&client),"EGL GLES client query");logline("PF380_EGL_CLIENT_VERSION=%d\n",client);require(client>=3,"EGL client3+");}
    safe_string("PF380_GL_VENDOR",(const char *)glGetString(GL_VENDOR));safe_string("PF380_GL_RENDERER",(const char *)glGetString(GL_RENDERER));safe_string("PF380_NATIVE_GL_VERSION",(const char *)glGetString(GL_VERSION));safe_string("PF380_NATIVE_GLSL_VERSION",(const char *)glGetString(GL_SHADING_LANGUAGE_VERSION));
    const char *renderer=(const char *)glGetString(GL_RENDERER);require(renderer&&strstr(renderer,"zink")&&strstr(renderer,"Adreno")&&!strstr(renderer,"llvmpipe")&&!strstr(renderer,"lavapipe"),"actual Zink Adreno non-CPU context");const char *ver=(const char *)glGetString(GL_VERSION);require(ver&&(desktop?strncmp(ver,"OpenGL ES",9)!=0:strncmp(ver,"OpenGL ES",9)==0),"actual GL vs GLES version");
    GLint gl_major,gl_minor;glGetIntegerv(GL_MAJOR_VERSION,&gl_major);glGetIntegerv(GL_MINOR_VERSION,&gl_minor);logline("PF380_NATIVE_GL_MAJOR_MINOR=%d.%d\n",gl_major,gl_minor);require(gl_major>=3&&(!desktop||gl_major>3||gl_minor>=3),"actual requested GL capability");
    const char *keys[]={"GL_NV_conditional_render","GL_EXT_base_instance","GL_NV_viewport_array","GL_EXT_texture_query_lod","GL_EXT_disjoint_timer_query","GL_EXT_color_buffer_float","GL_EXT_shader_io_blocks","GL_EXT_draw_buffers_indexed","GL_EXT_gpu_shader5","GL_EXT_geometry_shader","GL_EXT_tessellation_shader","GL_KHR_debug","GL_NV_occlusion_query_samples"};
    for(size_t i=0;i<sizeof(keys)/sizeof(keys[0]);i++)logline("PF380_NATIVE_GL_EXTENSION %s=%d\n",keys[i],gl_has(keys[i]));
    GLint color,drawbuf,samples;glGetIntegerv(GL_MAX_COLOR_ATTACHMENTS,&color);glGetIntegerv(GL_MAX_DRAW_BUFFERS,&drawbuf);glGetIntegerv(GL_MAX_SAMPLES,&samples);logline("PF380_NATIVE_GL_LIMITS color=%d draw=%d samples=%d\n",color,drawbuf,samples);glcheck("native GL caps");
    GLint count=0;glGetIntegerv(GL_NUM_EXTENSIONS,&count);require(count>=0&&count<=512,"native extension list bound");
    logline("PF380_NATIVE_GL_EXTENSIONS_BEGIN count=%d\n",count);
    for(GLint i=0;i<count;i++)safe_string("EXT",(const char *)glGetStringi(GL_EXTENSIONS,i));
    logline("PF380_NATIVE_GL_EXTENSIONS_END\n");
    int conditional=desktop||gl_has("GL_NV_conditional_render");
    int inverted=desktop&&gl_has("GL_ARB_conditional_render_inverted");
    const char *vs_src="#version 300 es\nvoid main(){const vec2 a[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));gl_Position=vec4(a[gl_VertexID],0,1);}";
    const char *fs_src="#version 300 es\nprecision highp float;out vec4 c;void main(){c=vec4(0,1,0,1);}";
    const char *vsg="#version 330 core\nvoid main(){const vec2 a[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));gl_Position=vec4(a[gl_VertexID],0,1);}";
    const char *fsg="#version 330 core\nout vec4 c;void main(){c=vec4(0,1,0,1);}";
    GLuint vs=shader(GL_VERTEX_SHADER,desktop?vsg:vs_src),fs=shader(GL_FRAGMENT_SHADER,desktop?fsg:fs_src),pr=glCreateProgram();glAttachShader(pr,vs);glAttachShader(pr,fs);glLinkProgram(pr);GLint ok;glGetProgramiv(pr,GL_LINK_STATUS,&ok);require(ok,"program link");glUseProgram(pr);
    GLuint vao;glGenVertexArrays(1,&vao);glBindVertexArray(vao);glViewport(0,0,16,16);glDisable(GL_DEPTH_TEST);glDisable(GL_SCISSOR_TEST);glcheck("program");background();fence();pixel(255,0,0);draw();fence();pixel(0,255,0);logline("PF380_CLEAR_TRIANGLE_READBACK_OK api=%s\n",desktop?"desktop_GL":"GLES");
    int on_ok=1,off_ok=1;
    for(int visible=0;visible<=1;visible++){int w=independent_query(GL_ANY_SAMPLES_PASSED,visible,1);on_ok&=w;int m=independent_query(GL_ANY_SAMPLES_PASSED,visible,0);off_ok&=m;}
    logline("PF380_BOOLEAN_QUERY_MATRIX_RESULT api=%s color_on=%d color_off=%d\n",desktop?"desktop_GL":"GLES",on_ok,off_ok);
    if(!desktop||gl_major>4||(gl_major==4&&gl_minor>=3)||gl_has("GL_ARB_ES3_compatibility"))for(int visible=0;visible<=1;visible++){independent_query(GL_ANY_SAMPLES_PASSED_CONSERVATIVE,visible,1);independent_query(GL_ANY_SAMPLES_PASSED_CONSERVATIVE,visible,0);}
    if(!conditional||(!on_ok&&!off_ok)){logline("PF380_CONDITIONAL_SKIPPED_UNAVAILABLE_OR_SOURCE_QUERY_FAILED\n");glDeleteVertexArrays(1,&vao);glDeleteProgram(pr);glDeleteShader(vs);glDeleteShader(fs);return;}
    cond_target=GL_ANY_SAMPLES_PASSED;cond_write_color=off_ok?0:1;
    logline("PF380_CONDITIONAL_SOURCE_QUERY_VERIFIED color_write=%d bounded_only=%d\n",cond_write_color,!off_ok||!on_ok);
    begin_fn begin=(begin_fn)get_gl(desktop?"glBeginConditionalRender":"glBeginConditionalRenderNV");end_fn end=(end_fn)get_gl(desktop?"glEndConditionalRender":"glEndConditionalRenderNV");
    for(GLenum m=0x8e13;m<=0x8e16;m++)for(int v=0;v<=1;v++)for(int k=0;k<=1;k++)mode(begin,end,m,v,0,k,1);
    if(inverted)for(GLenum m=0x8e17;m<=0x8e1a;m++)for(int v=0;v<=1;v++)for(int k=0;k<=1;k++)mode(begin,end,m,v,1,k,1);
    for(int v=0;v<=1;v++)mode(begin,end,0x8e13,v,0,0,0);
    for(int v=0;v<=1;v++){GLuint q=query(v,0);background();GLuint avail=0;glGetQueryObjectuiv(q,GL_QUERY_RESULT_AVAILABLE,&avail);begin(q,0x8e14);draw();end();fence();unsigned char px[4];glReadPixels(8,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);glcheck("pending NO_WAIT");require((px[0]==255&&px[1]==0)||(px[0]==0&&px[1]==255),"NO_WAIT pixel");if(v||avail)require(px[1]==(v?255:0),"NO_WAIT available");logline("PF380_NOWAIT query=%d available_at_sample=%u pixel=%u,%u\n",v,avail,px[0],px[1]);glDeleteQueries(1,&q);}
    GLuint q=query(1,1);begin(q,0x8e13);begin(q,0x8e13);require(glGetError()==GL_INVALID_OPERATION,"nested begin rejected");end();end();require(glGetError()==GL_INVALID_OPERATION,"unpaired end rejected");glDeleteQueries(1,&q);glcheck("query lifecycle");glDeleteVertexArrays(1,&vao);glDeleteProgram(pr);glDeleteShader(vs);glDeleteShader(fs);
    logline("PF380_NATIVE_CONDITIONAL_BOUNDED_PIXEL_SEMANTICS_PASS api=%s cases=%d pending_nowait=2 inverted=%d full_boolean_matrix=%d\n",desktop?"desktop_GL":"GLES",inverted?34:18,inverted,on_ok&&off_ok);
}
static void egl_cleanup(void){if(display!=EGL_NO_DISPLAY){eglMakeCurrent(display,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);if(context!=EGL_NO_CONTEXT)eglDestroyContext(display,context);if(surface!=EGL_NO_SURFACE)eglDestroySurface(display,surface);eglTerminate(display);eglReleaseThread();}display=EGL_NO_DISPLAY;context=EGL_NO_CONTEXT;surface=EGL_NO_SURFACE;}
static int vk_has(const VkExtensionProperties *p,uint32_t n,const char *name){for(uint32_t i=0;i<n;i++)if(!strcmp(p[i].extensionName,name))return 1;return 0;}
static void vk_test(void){
    uint32_t loader=VK_API_VERSION_1_0;PFN_vkEnumerateInstanceVersion ev=(PFN_vkEnumerateInstanceVersion)vkGetInstanceProcAddr(VK_NULL_HANDLE,"vkEnumerateInstanceVersion");if(ev&&ev(&loader)!=VK_SUCCESS){logline("PF380_VK_LOADER_FAILED\n");return;}
    logline("PF380_VK_LOADER_VERSION=%u.%u.%u\n",VK_API_VERSION_MAJOR(loader),VK_API_VERSION_MINOR(loader),VK_API_VERSION_PATCH(loader));
    VkApplicationInfo ai={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="PF380 fixed capability probe",.apiVersion=loader>=VK_API_VERSION_1_1?VK_API_VERSION_1_1:VK_API_VERSION_1_0};
    VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&ai};VkInstance inst;
    if(vkCreateInstance(&ci,NULL,&inst)!=VK_SUCCESS){logline("PF380_VK_INSTANCE_UNAVAILABLE\n");return;}
    uint32_t n=0;VkPhysicalDevice ds[8];if(vkEnumeratePhysicalDevices(inst,&n,NULL)!=VK_SUCCESS||n==0||n>8||vkEnumeratePhysicalDevices(inst,&n,ds)!=VK_SUCCESS){logline("PF380_VK_DEVICES_UNAVAILABLE\n");goto out;}
    for(uint32_t i=0;i<n;i++){VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(ds[i],&props);if(props.vendorID!=0x5143||props.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU||strstr(props.deviceName,"Adreno")==NULL)continue;
        actual_adreno=1;logline("PF380_ACTUAL_VULKAN_ADRENO_DEVICE_TYPE=%u\n",props.deviceType);
        safe_string("PF380_VK_DEVICE",props.deviceName);logline("PF380_VK_API=%u.%u.%u vendor=0x%x driver=0x%x\n",VK_API_VERSION_MAJOR(props.apiVersion),VK_API_VERSION_MINOR(props.apiVersion),VK_API_VERSION_PATCH(props.apiVersion),props.vendorID,props.driverVersion);
        VkPhysicalDeviceFeatures f;vkGetPhysicalDeviceFeatures(ds[i],&f);
        logline("PF380_VK_CORE_FEATURES logicOp=%u independentBlend=%u dualSrcBlend=%u shaderClipDistance=%u geometryShader=%u tessellationShader=%u depthClamp=%u shaderFloat64=%u fillModeNonSolid=%u alphaToOne=%u\n",f.logicOp,f.independentBlend,f.dualSrcBlend,f.shaderClipDistance,f.geometryShader,f.tessellationShader,f.depthClamp,f.shaderFloat64,f.fillModeNonSolid,f.alphaToOne);
        logline("PF380_VK_LIMITS samplers=%u uniformBuffers=%u timestampComputeAndGraphics=%u\n",props.limits.maxPerStageDescriptorSamplers,props.limits.maxPerStageDescriptorUniformBuffers,props.limits.timestampComputeAndGraphics);
        uint32_t ne=0;VkExtensionProperties ep[512];if(vkEnumerateDeviceExtensionProperties(ds[i],NULL,&ne,NULL)!=VK_SUCCESS||ne>512||vkEnumerateDeviceExtensionProperties(ds[i],NULL,&ne,ep)!=VK_SUCCESS){logline("PF380_VK_EXTENSIONS_UNAVAILABLE\n");goto out;}
        const char *ext[]={"VK_EXT_conditional_rendering","VK_EXT_transform_feedback","VK_EXT_depth_clip_enable","VK_EXT_provoking_vertex","VK_EXT_vertex_attribute_divisor","VK_KHR_vertex_attribute_divisor","VK_KHR_external_memory_fd","VK_EXT_external_memory_dma_buf","VK_EXT_image_drm_format_modifier","VK_ANDROID_external_memory_android_hardware_buffer","VK_KHR_external_memory","VK_KHR_maintenance1","VK_KHR_maintenance5","VK_KHR_timeline_semaphore","VK_KHR_dynamic_rendering","VK_EXT_robustness2","VK_EXT_custom_border_color","VK_EXT_line_rasterization","VK_EXT_border_color_swizzle","VK_KHR_swapchain_mutable_format","VK_KHR_descriptor_update_template"};
        for(size_t j=0;j<sizeof(ext)/sizeof(ext[0]);j++)logline("PF380_VK_EXTENSION %s=%d\n",ext[j],vk_has(ep,ne,ext[j]));
        if(props.apiVersion>=VK_API_VERSION_1_1&&vk_has(ep,ne,"VK_EXT_conditional_rendering")){
            VkPhysicalDeviceConditionalRenderingFeaturesEXT cf={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_CONDITIONAL_RENDERING_FEATURES_EXT};VkPhysicalDeviceFeatures2 f2={.sType=VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2,.pNext=&cf};vkGetPhysicalDeviceFeatures2(ds[i],&f2);logline("PF380_VK_CONDITIONAL_FEATURE conditionalRendering=%u inheritedConditionalRendering=%u\n",cf.conditionalRendering,cf.inheritedConditionalRendering);
        }else logline("PF380_VK_CONDITIONAL_FEATURE NOT_QUERIED_EXTENSION_ABSENT_OR_API_UNSUPPORTED\n");
        logline("PF380_VK_CAPABILITY_QUERY_ONLY_NO_DEVICE_OR_RENDERING\n");goto out;
    }logline("PF380_VK_QUALCOMM_DEVICE_NOT_FOUND\n");
out:vkDestroyInstance(inst,NULL);
}
JNIEXPORT jstring JNICALL Java_com_playforge_diagnostics_graphics380_MainActivity_nativeProbe(JNIEnv *env,jclass cls,jstring native_dir,jint report_fd,jboolean virgl_fallback){(void)cls;used=0;report[0]=0;int fd=dup(report_fd);if(fd>=0){report_file=fdopen(fd,"w");if(!report_file)close(fd);}logline("PF380_JAVA_FIXED_MODULE_SHA256_OK\n");logline("PF380_PRIVATE_ZINK_REAL_VULKAN_GRAPHICS_ONLY no game, no runtime modification, no network\n");
    const char *dir=(*env)->GetStringUTFChars(env,native_dir,NULL);if(!dir)return NULL;
    actual_adreno=0;vk_test();
    if(virgl_fallback&&actual_adreno){int vr=pf380_virgl_probe(dir,0,logline);logline("PF380_VIRGL_JNI_FALLBACK_EXIT=%d\n",vr);}
    else logline("PF380_VIRGL_JNI_FALLBACK_SKIPPED reason=%s\n",virgl_fallback?"no_actual_Adreno":"fresh_child_succeeded");
    int direct=pf380_vk_occlusion(logline);logline("PF380_DIRECT_VULKAN_COMPARISON_RESULT=%d\n",direct);
    if(direct<0){logline("PF380_GPU_PENDING_TIMEOUT_SKIP_FURTHER_GPU_WORK\nPF380_REPORT_END\n");if(report_file){fclose(report_file);report_file=NULL;}(*env)->ReleaseStringUTFChars(env,native_dir,dir);return (*env)->NewStringUTF(env,report);}
    if(setjmp(failure)==0){require(actual_adreno,"actual non-CPU Qualcomm Vulkan device");load_module(dir);for(int desktop=0;desktop<2;desktop++){if(setjmp(failure)==0)egl_test(desktop);else logline("PF380_GL_TEST_STOPPED_NO_CAPABILITY_CLAIM api=%s\n",desktop?"desktop_GL":"GLES");egl_cleanup();}}else logline("PF380_MODULE_LOAD_STOPPED_NO_CAPABILITY_CLAIM\n");
    (*env)->ReleaseStringUTFChars(env,native_dir,dir);logline("PF380_REPORT_END\n");if(report_file){fclose(report_file);report_file=NULL;}return (*env)->NewStringUTF(env,report);}
