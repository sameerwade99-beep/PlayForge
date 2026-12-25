
/* PF381 app-owned JNI renderer callback diagnostic. Exact protected
 * libepoxy/VirGL, private EGL, no child namespace or driver override. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <limits.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl32.h>
#include "virglrenderer.h"
#include "virgl_probe.h"
static pf381_virgl_emit_fn emit;
typedef const GLubyte *(*gets_fn)(GLenum);
typedef EGLContext (*getctx_fn)(void);
static char egl_path[PATH_MAX],gles_path[PATH_MAX],epoxy_path[PATH_MAX],vr_path[PATH_MAX],gallium_path[PATH_MAX];
static int path(const char *dir,const char *name,char dst[PATH_MAX]){char tmp[PATH_MAX];int n=snprintf(tmp,sizeof(tmp),"%s/%s",dir,name);return n>0&&(size_t)n<sizeof(tmp)&&realpath(tmp,dst)!=NULL;}
static int owner(void *ptr,const char *expected){Dl_info info;char actual[PATH_MAX];return ptr&&dladdr(ptr,&info)&&info.dli_fname&&realpath(info.dli_fname,actual)&&!strcmp(actual,expected);}
static int fail(const char *where){emit("PF381_VIRGL_CALLBACK_PROBE_FAILED stage=%s\n",where);return 1;}
static void *exact_open(const char *p,const char *stage){dlerror();void *h=dlopen(p,RTLD_NOW|RTLD_LOCAL);if(!h){const char *e=dlerror();emit("PF381_VIRGL_LOADER_ERROR stage=%s detail=%.300s\n",stage,e?e:"(none)");}return h;}
static void debug_log(const char *fmt,va_list ap){char msg[1024];vsnprintf(msg,sizeof(msg),fmt,ap);emit("PF381_VIRGL_INTERNAL %s",msg);}
struct cb_state{
    EGLDisplay d;EGLConfig cfg;EGLContext base;EGLSurface base_surface;
    __typeof__(&eglCreateContext) create;
    __typeof__(&eglMakeCurrent) current;
    __typeof__(&eglGetCurrentContext) get_current;
    __typeof__(&eglDestroyContext) destroy;
    __typeof__(&eglGetError) error;
    gets_fn *epoxy_gets;getctx_fn *epoxy_getctx;
    EGLContext ctx[32];unsigned created,destroyed,made,failed;
};
static int known(struct cb_state *s,EGLContext c){if(c==s->base)return 1;for(unsigned i=0;i<32;i++)if(s->ctx[i]&&s->ctx[i]==c)return 1;return 0;}
static void fence_cb(void *opaque,uint32_t fence){(void)opaque;emit("PF381_VIRGL_FENCE_CALLBACK id=%u\n",fence);}
static virgl_renderer_gl_context create_cb(void *opaque,int scanout,struct virgl_renderer_gl_ctx_param *p){
    struct cb_state *s=opaque;
    if(!p||scanout!=0||p->major_ver<1||p->major_ver>5||p->minor_ver<0||p->minor_ver>9){s->failed++;return NULL;}
    unsigned i;for(i=0;i<32&&s->ctx[i];i++){}if(i==32){s->failed++;return NULL;}
    /* QEMU callback-style EGL context: pass actual requested version,
     * share with the verified fixed base context (QEMU 11.1.4 rn_ctx),
     * no version clamp or capability lie. */
    EGLint attr[]={EGL_CONTEXT_CLIENT_VERSION,p->major_ver,EGL_CONTEXT_MINOR_VERSION_KHR,p->minor_ver,EGL_NONE};
    EGLContext share=s->base;if(share==EGL_NO_CONTEXT||!known(s,share)){s->failed++;return NULL;}
    EGLContext c=s->create(s->d,s->cfg,share,attr);
    emit("PF381_VIRGL_CREATE_CONTEXT requested=%d.%d shared=%d result=%s error=0x%x\n",p->major_ver,p->minor_ver,p->shared,c==EGL_NO_CONTEXT?"unsupported":"created",s->error());
    if(c==EGL_NO_CONTEXT)return NULL; /* normal renderer version negotiation */
    s->ctx[i]=c;s->created++;return (virgl_renderer_gl_context)c;
}
static int current_cb(void *opaque,int scanout,virgl_renderer_gl_context ctx){
    struct cb_state *s=opaque;EGLContext c=(EGLContext)ctx;
    if(scanout!=0||(c!=EGL_NO_CONTEXT&&!known(s,c))){s->failed++;return -1;}
    if(!s->current(s->d,EGL_NO_SURFACE,EGL_NO_SURFACE,c)){s->failed++;emit("PF381_VIRGL_CURRENT_ERROR=0x%x\n",s->error());return -1;}
    if(c!=EGL_NO_CONTEXT){
        if((*s->epoxy_getctx)()!=c){s->failed++;emit("PF381_VIRGL_EPOXY_CONTEXT_MISMATCH\n");return -1;}
        const char *r=(const char *)(*s->epoxy_gets)(GL_RENDERER),*v=(const char *)(*s->epoxy_gets)(GL_VERSION);
        if(!r||!v||!strstr(r,"zink")||!strstr(r,"Adreno")||strncmp(v,"OpenGL ES",9)||strstr(r,"llvmpipe")||strstr(r,"lavapipe")){s->failed++;return -1;}
        if(s->made==0)emit("PF381_VIRGL_ACTUAL_CALLBACK_GLES renderer=%.180s version=%.180s\n",r,v);
    }
    s->made++;return 0;
}
static void destroy_cb(void *opaque,virgl_renderer_gl_context ctx){
    struct cb_state *s=opaque;EGLContext c=(EGLContext)ctx;
    for(unsigned i=0;i<32;i++)if(s->ctx[i]&&s->ctx[i]==c){
        if(s->get_current()==c)s->current(s->d,EGL_NO_SURFACE,EGL_NO_SURFACE,s->base);
        if(!s->destroy(s->d,c)){s->failed++;emit("PF381_VIRGL_DESTROY_ERROR=0x%x\n",s->error());}
        s->ctx[i]=EGL_NO_CONTEXT;s->destroyed++;return;
    }
    s->failed++;
}
#define E(name) __typeof__(&name) p_##name=(__typeof__(&name))dlsym(egl,#name);if(!owner((void *)p_##name,egl_path))return fail(#name)
int pf381_virgl_probe(const char *dir,pf381_virgl_emit_fn logger){
    emit=logger;if(!dir||!*dir||!logger)return 1;
    if(!path(dir,"libEGL.so",egl_path)||!path(dir,"libGLESv2.so",gles_path)||!path(dir,"libepoxy.so",epoxy_path)||!path(dir,"libvirglrende256.so",vr_path)||!path(dir,"libgallium-25.2.8.so",gallium_path))return fail("fixed native path");
    if(!exact_open(gallium_path,"private gallium"))return fail("private gallium");
    void *egl=exact_open(egl_path,"private EGL");if(!egl)return fail("private EGL");
    E(eglGetPlatformDisplay);E(eglInitialize);E(eglBindAPI);E(eglChooseConfig);E(eglCreatePbufferSurface);E(eglCreateContext);E(eglMakeCurrent);E(eglGetCurrentContext);E(eglGetError);E(eglDestroyContext);E(eglDestroySurface);E(eglTerminate);E(eglQueryString);
    void *gles=exact_open(gles_path,"private GLES");if(!gles||!owner(dlsym(gles,"glGetString"),gles_path))return fail("private GLES identity");
    void *epoxy=exact_open(epoxy_path,"exact epoxy");if(!epoxy)return fail("exact epoxy");
    gets_fn *eg=(gets_fn *)dlsym(epoxy,"epoxy_glGetString");getctx_fn *ec=(getctx_fn *)dlsym(epoxy,"epoxy_eglGetCurrentContext");
    if(!owner(eg,epoxy_path)||!owner(ec,epoxy_path)||!*eg||!*ec)return fail("exact epoxy dispatch");
    void *vr=exact_open(vr_path,"exact renderer");if(!vr)return fail("exact renderer");
    __typeof__(&virgl_renderer_init) init=(__typeof__(&virgl_renderer_init))dlsym(vr,"virgl_renderer_init");
    __typeof__(&virgl_renderer_get_cap_set) capset=(__typeof__(&virgl_renderer_get_cap_set))dlsym(vr,"virgl_renderer_get_cap_set");
    __typeof__(&virgl_renderer_fill_caps) fill=(__typeof__(&virgl_renderer_fill_caps))dlsym(vr,"virgl_renderer_fill_caps");
    __typeof__(&virgl_renderer_cleanup) cleanup=(__typeof__(&virgl_renderer_cleanup))dlsym(vr,"virgl_renderer_cleanup");
    __typeof__(&virgl_set_debug_callback) set_log=(__typeof__(&virgl_set_debug_callback))dlsym(vr,"virgl_set_debug_callback");
    if(!owner((void *)init,vr_path)||!owner((void *)capset,vr_path)||!owner((void *)fill,vr_path)||!owner((void *)cleanup,vr_path)||!owner((void *)set_log,vr_path))return fail("exact VirGL API");
    EGLDisplay d=p_eglGetPlatformDisplay(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);EGLint major=0,minor=0;int rc=1;
    if(d==EGL_NO_DISPLAY||!p_eglInitialize(d,&major,&minor))return fail("private display initialize");
    EGLSurface surface=EGL_NO_SURFACE;EGLContext base=EGL_NO_CONTEXT;
    if(!p_eglBindAPI(EGL_OPENGL_ES_API))goto done;
    const char *ext=p_eglQueryString(d,EGL_EXTENSIONS);if(!ext||!strstr(ext,"EGL_KHR_surfaceless_context")){emit("PF381_SURFACELESS_EXTENSION_ABSENT\n");goto done;}
    const EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
    EGLConfig cfg;EGLint n=0;if(!p_eglChooseConfig(d,ca,&cfg,1,&n)||n!=1)goto done;
    const EGLint pa[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE},ea[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    surface=p_eglCreatePbufferSurface(d,cfg,pa);base=p_eglCreateContext(d,cfg,EGL_NO_CONTEXT,ea);
    if(surface==EGL_NO_SURFACE||base==EGL_NO_CONTEXT||!p_eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,base)||(*ec)()!=base)goto done;
    const char *r=(const char *)(*eg)(GL_RENDERER),*v=(const char *)(*eg)(GL_VERSION);
    if(!r||!v||!strstr(r,"zink")||!strstr(r,"Adreno")||strncmp(v,"OpenGL ES",9)||strstr(r,"llvmpipe")||strstr(r,"lavapipe"))goto done;
    emit("PF381_VIRGL_BASE_PRIVATE_EPOXY_GLES_OK renderer=%.180s version=%.180s\n",r,v);
    struct cb_state state={.d=d,.cfg=cfg,.base=base,.base_surface=surface,.create=p_eglCreateContext,.current=p_eglMakeCurrent,.get_current=p_eglGetCurrentContext,.destroy=p_eglDestroyContext,.error=p_eglGetError,.epoxy_gets=eg,.epoxy_getctx=ec};
    struct virgl_renderer_callbacks cb={.version=1,.write_fence=fence_cb,.create_gl_context=create_cb,.destroy_gl_context=destroy_cb,.make_current=current_cb};
    /* Caller-provided context backend, no USE_EGL/USE_GLX flags. The
     * renderer detects actual GLES from real current context via epoxy. */
    virgl_debug_callback_type old_log=set_log(debug_log);
    emit("PF381_VIRGL_CALLBACK_INIT_BEGIN flags=0\n");
    int result=init(&state,0,&cb);
    emit("PF381_VIRGL_CALLBACK_INIT_RESULT=%d created=%u current=%u destroyed=%u callback_errors=%u\n",result,state.created,state.made,state.destroyed,state.failed);
    if(result==0){
        int ok=state.created>0&&state.made>0&&!state.failed;
        for(uint32_t id=1;id<=2;id++){uint32_t ver=0,size=0;capset(id,&ver,&size);emit("PF381_VIRGL_CAPSET id=%u version=%u size=%u\n",id,ver,size);if(!ver||!size||size>65536){ok=0;break;}unsigned char *buf=calloc(1,size);if(!buf){ok=0;break;}fill(id,ver,buf);size_t nz=0;for(uint32_t i=0;i<size;i++)nz+=buf[i]!=0;free(buf);emit("PF381_VIRGL_CAPSET_FILLED id=%u nonzero=%zu\n",id,nz);if(!nz)ok=0;}
        cleanup(&state);
        if(ok&&!state.failed){emit("PF381_REAL_VIRGL_CALLBACK_GLES_HOST_CAPSETS_OK_NO_GUEST_CERTIFICATION\n");rc=0;}
    }
    set_log(old_log);
    for(unsigned i=0;i<32;i++)if(state.ctx[i])destroy_cb(&state,state.ctx[i]);
done:
    p_eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
    if(base!=EGL_NO_CONTEXT)p_eglDestroyContext(d,base);
    if(surface!=EGL_NO_SURFACE)p_eglDestroySurface(d,surface);
    p_eglTerminate(d);
    if(rc)emit("PF381_VIRGL_CALLBACK_PROBE_STOPPED_NO_CAPABILITY_CLAIM\n");
    return rc;
}
