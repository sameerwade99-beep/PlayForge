/* PF380 fresh child process: actual PF353 libepoxy/VirGL over private Zink GLES.
 * No VM, external files, network, driver replacement, or capability override. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <limits.h>
#include <stdbool.h>
#include <stdarg.h>
#include "virgl_probe.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl32.h>
#include "virglrenderer.h"
static char private_egl[PATH_MAX],private_gles[PATH_MAX],private_epoxy[PATH_MAX],private_renderer[PATH_MAX],private_gallium[PATH_MAX];
static pf380_virgl_emit_fn emit;
static void report_dlerror(const char *stage){const char *err=dlerror();if(!err)err="(no linker message)";char msg[420];size_t i=0;while(err[i]&&i<sizeof(msg)-1){unsigned char c=(unsigned char)err[i];msg[i]=(c>=32&&c<=126)?(char)c:'?';i++;}msg[i]=0;emit("PF380_VIRGL_LOADER_ERROR stage=%s detail=%s\n",stage,msg);}
static int path(const char *dir,const char *name,char dst[PATH_MAX]){
    char tmp[PATH_MAX];int n=snprintf(tmp,sizeof(tmp),"%s/%s",dir,name);
    return n>0&&(size_t)n<sizeof(tmp)&&realpath(tmp,dst)!=NULL;
}
static int owner(void *ptr,const char *expected){
    Dl_info info;char actual[PATH_MAX];return ptr&&dladdr(ptr,&info)&&info.dli_fname&&realpath(info.dli_fname,actual)&&!strcmp(actual,expected);
}
static int fail(const char *where){emit("PF380_VIRGL_PROBE_FAILED stage=%s\n",where);return 1;}
static void write_fence(void *cookie,uint32_t fence){(void)cookie;(void)fence;}
#define E(name) __typeof__(&name) p_##name=(__typeof__(&name))dlsym(egl,#name);if(!owner((void *)p_##name,private_egl))return fail(#name)
int pf380_virgl_probe(const char *dir,int fresh,pf380_virgl_emit_fn logger){
    emit=logger;
    if(!dir||!*dir||!logger)return 1;
    if(fresh&&(!getenv("LD_LIBRARY_PATH")||strcmp(getenv("LD_LIBRARY_PATH"),dir)))return fail("private child search path");
    if(getenv("MESA_GL_VERSION_OVERRIDE")||getenv("MESA_GLSL_VERSION_OVERRIDE")||getenv("MESA_GLES_VERSION_OVERRIDE")||getenv("MESA_EXTENSION_OVERRIDE"))return fail("cap overrides");
    if(!path(dir,"libEGL.so",private_egl)||!path(dir,"libGLESv2.so",private_gles)||!path(dir,"libepoxy.so",private_epoxy)||!path(dir,"libvirglrende256.so",private_renderer)||!path(dir,"libgallium-25.2.8.so",private_gallium))return fail("fixed native path");
    if(setenv("MESA_LOADER_DRIVER_OVERRIDE","zink",1)||setenv("GALLIUM_DRIVER","zink",1)||setenv("LIBGL_ALWAYS_SOFTWARE","0",1)||setenv("D3D_ALWAYS_SOFTWARE","0",1)||setenv("LIBGL_KOPPER_DISABLE","0",1)||setenv("MESA_SHADER_CACHE_DISABLE","true",1))return fail("hardware selection");
    emit("PF380_VIRGL_PROBE_BEGIN process=%s\n",fresh?"native_child":"JNI_same_process");
    if(fresh){
        dlerror();void *bare=dlopen("libEGL.so",RTLD_NOW|RTLD_LOCAL);
        if(!bare)report_dlerror("original child EGL soname");
        else {emit("PF380_VIRGL_BARE_EGL_IDENTITY private=%d\n",owner(dlsym(bare,"eglInitialize"),private_egl));dlclose(bare);}
    }
    dlerror();void *gallium=dlopen(private_gallium,RTLD_NOW|RTLD_LOCAL);
    if(!gallium){report_dlerror("absolute private Gallium");return fail("absolute private Gallium");}
    if(!owner(dlsym(gallium,"driCreateNewScreen3"),private_gallium))return fail("absolute private Gallium identity");
    emit("PF380_VIRGL_PRIVATE_GALLIUM_ABSOLUTE_OK\n");
    dlerror();void *egl=dlopen(private_egl,RTLD_NOW|RTLD_LOCAL);
    if(!egl){report_dlerror("absolute private EGL");return fail("absolute private EGL");}
    E(eglGetPlatformDisplay);E(eglInitialize);E(eglBindAPI);E(eglChooseConfig);E(eglCreatePbufferSurface);E(eglCreateContext);E(eglMakeCurrent);E(eglGetCurrentContext);E(eglDestroyContext);E(eglDestroySurface);E(eglTerminate);
    dlerror();void *gles=dlopen(private_gles,RTLD_NOW|RTLD_LOCAL);
    if(!gles){report_dlerror("absolute private GLES");return fail("absolute private GLES");}
    if(!owner(dlsym(gles,"glGetString"),private_gles))return fail("private GLES identity");
    dlerror();void *epoxy=dlopen(private_epoxy,RTLD_NOW|RTLD_LOCAL);
    if(!epoxy){report_dlerror("absolute exact epoxy");return fail("absolute exact epoxy");}
    typedef const GLubyte *(*gets_fn)(GLenum);
    typedef EGLContext (*getctx_fn)(void);
    gets_fn *epoxy_gets=(gets_fn *)dlsym(epoxy,"epoxy_glGetString");
    getctx_fn *epoxy_getctx=(getctx_fn *)dlsym(epoxy,"epoxy_eglGetCurrentContext");
    if(!owner(epoxy_gets,private_epoxy)||!owner(epoxy_getctx,private_epoxy)||!*epoxy_gets||!*epoxy_getctx)return fail("exact epoxy dispatch variables");
    EGLDisplay d=p_eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);
    EGLint major=0,minor=0;
    if(d==EGL_NO_DISPLAY||!p_eglInitialize(d,&major,&minor))return fail("private surfaceless GLES initialization");
    if(!p_eglBindAPI(EGL_OPENGL_ES_API)){p_eglTerminate(d);return fail("private GLES bind");}
    const EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
    EGLConfig cfg;EGLint n=0;
    if(!p_eglChooseConfig(d,ca,&cfg,1,&n)||n!=1){p_eglTerminate(d);return fail("private GLES config");}
    const EGLint pa[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE},ea[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    EGLSurface s=p_eglCreatePbufferSurface(d,cfg,pa);EGLContext c=p_eglCreateContext(d,cfg,EGL_NO_CONTEXT,ea);
    if(s==EGL_NO_SURFACE||c==EGL_NO_CONTEXT||!p_eglMakeCurrent(d,s,s,c)){if(c!=EGL_NO_CONTEXT)p_eglDestroyContext(d,c);if(s!=EGL_NO_SURFACE)p_eglDestroySurface(d,s);p_eglTerminate(d);return fail("private GLES current");}
    emit("PF380_VIRGL_EPOXY_CONTEXT_CHECK_BEGIN\n");
    if(p_eglGetCurrentContext()!=c||(*epoxy_getctx)()!=c){p_eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);p_eglDestroyContext(d,c);p_eglDestroySurface(d,s);p_eglTerminate(d);return fail("epoxy same private EGL context");}
    const char *r=(const char *)(*epoxy_gets)(GL_RENDERER),*v=(const char *)(*epoxy_gets)(GL_VERSION);
    if(!r||!v||!strstr(r,"zink")||!strstr(r,"Adreno")||strstr(r,"llvmpipe")||strstr(r,"lavapipe")||strncmp(v,"OpenGL ES",9)){p_eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);p_eglDestroyContext(d,c);p_eglDestroySurface(d,s);p_eglTerminate(d);return fail("epoxy actual Zink Adreno GLES identity");}
    emit("PF380_VIRGL_PRIVATE_EPOXY_CONTEXT_OK renderer=%.180s version=%.180s egl_pointer_private=%d\n",r,v,owner((void *)*epoxy_getctx,private_egl));
    if(!p_eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT)||!p_eglDestroyContext(d,c)||!p_eglDestroySurface(d,s)||!p_eglTerminate(d))return fail("private context cleanup");
    dlerror();void *vr=dlopen(private_renderer,RTLD_NOW|RTLD_LOCAL);
    if(!vr){report_dlerror("absolute exact renderer");return fail("absolute exact renderer");}
    __typeof__(&virgl_renderer_init) init=(__typeof__(&virgl_renderer_init))dlsym(vr,"virgl_renderer_init");
    __typeof__(&virgl_renderer_get_cap_set) capset=(__typeof__(&virgl_renderer_get_cap_set))dlsym(vr,"virgl_renderer_get_cap_set");
    __typeof__(&virgl_renderer_fill_caps) fill=(__typeof__(&virgl_renderer_fill_caps))dlsym(vr,"virgl_renderer_fill_caps");
    __typeof__(&virgl_renderer_cleanup) cleanup=(__typeof__(&virgl_renderer_cleanup))dlsym(vr,"virgl_renderer_cleanup");
    if(!owner((void *)init,private_renderer)||!owner((void *)capset,private_renderer)||!owner((void *)fill,private_renderer)||!owner((void *)cleanup,private_renderer))return fail("exact VirGL renderer symbols");
    int cookie=0;struct virgl_renderer_callbacks cb={.version=1,.write_fence=write_fence};
    const int flags=VIRGL_RENDERER_USE_EGL|VIRGL_RENDERER_USE_SURFACELESS|VIRGL_RENDERER_USE_GLES;
    emit("PF380_VIRGL_RENDERER_INIT_BEGIN flags=%d\n",flags);
    int result=init(&cookie,flags,&cb);
    emit("PF380_VIRGL_RENDERER_INIT_RESULT=%d\n",result);
    if(result!=0)return fail("VirGL renderer init");
    int ok=1;
    if((*epoxy_getctx)()!=EGL_NO_CONTEXT){const char *actual=(const char *)(*epoxy_gets)(GL_RENDERER);emit("PF380_VIRGL_RENDERER_CURRENT_GL=%.180s\n",actual?actual:"(null)");if(!actual||!strstr(actual,"zink")||!strstr(actual,"Adreno"))ok=0;}
    else emit("PF380_VIRGL_RENDERER_CONTEXT_NOT_CURRENT_AFTER_INIT\n");
    for(uint32_t id=1;id<=2;id++){uint32_t ver=0,size=0;capset(id,&ver,&size);
        emit("PF380_VIRGL_CAPSET id=%u version=%u size=%u\n",id,ver,size);
        if(!ver||!size||size>65536){ok=0;break;}
        unsigned char *buf=calloc(1,size);if(!buf){ok=0;break;}
        fill(id,ver,buf);size_t nonzero=0;for(uint32_t i=0;i<size;i++)nonzero+=buf[i]!=0;
        emit("PF380_VIRGL_CAPSET_FILLED id=%u nonzero=%zu\n",id,nonzero);free(buf);if(!nonzero){ok=0;break;}
    }
    cleanup(&cookie);
    if(!ok)return fail("VirGL actual capsets");
    emit("PF380_REAL_VIRGL_GLES_HOST_INIT_CAPSETS_OK_NO_GUEST_CERTIFICATION\n");return 0;
}

#ifdef PF380_CHILD_MAIN
static void output(const char *fmt,...){va_list ap;va_start(ap,fmt);vfprintf(stdout,fmt,ap);va_end(ap);fflush(stdout);}
int main(int argc,char **argv){setvbuf(stdout,NULL,_IONBF,0);if(argc!=2)return 1;return pf380_virgl_probe(argv[1],1,output);}
#endif
