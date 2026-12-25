/* PF394 isolated host-equivalent callback test. Actual pinned Linux virglrenderer,
 * real EGL/Zink contexts; no Android or Adreno claim. ABI subset of upstream
 * virglrenderer.h 1.0.0 (Copyright 2014 Red Hat Inc., MIT). */
#define _GNU_SOURCE
#include <epoxy/egl.h>
#include <epoxy/gl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include "predicate.h"
typedef void *virgl_renderer_gl_context;
struct virgl_renderer_gl_ctx_param {int version;bool shared;int major_ver;int minor_ver;int compat_ctx;};
struct virgl_renderer_callbacks {
 int version; void(*write_fence)(void*,uint32_t);
 void *(*create_gl_context)(void*,int,struct virgl_renderer_gl_ctx_param*);
 void(*destroy_gl_context)(void*,void*);
 int(*make_current)(void*,int,void*);
 int(*get_drm_fd)(void*);
 void(*write_context_fence)(void*,uint32_t,uint32_t,uint64_t);
 int(*get_server_fd)(void*,uint32_t);
 void*(*get_egl_display)(void*);
};
extern int virgl_renderer_init(void*,int,struct virgl_renderer_callbacks*);
extern void virgl_renderer_cleanup(void*);
static EGLDisplay d; static EGLConfig cfg; static EGLSurface surf;
static EGLContext root; static pid_t owner; static int desktop=1,old=0,force45=0,init=0,failedbind=0;
static int accepted_major,accepted_minor,first_major,first_minor,create_count,epoxy_count;
static void reject(const char *stage){fprintf(stderr,"PF394_HOST_REJECT stage=%s epoxy_count=%d\n",stage,epoxy_count);fflush(stderr);exit(64);}
static void require_owner(void){if(gettid()!=owner || eglQueryAPI()!=(desktop?EGL_OPENGL_API:EGL_OPENGL_ES_API))reject("owner_or_api");}
static EGLContext create(int maj,int min,int compat,EGLContext shared){
 EGLint attrs[]={EGL_CONTEXT_MAJOR_VERSION_KHR,maj,EGL_CONTEXT_MINOR_VERSION_KHR,min,EGL_NONE,EGL_NONE,EGL_NONE};
 (void)compat; /* exact QEMU core profile for all desktop requests */
 if(desktop){attrs[4]=EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR;attrs[5]=EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR;}
 return eglCreateContext(d,cfg,shared,attrs);
}
static void *cb_create(void *cookie,int scan,struct virgl_renderer_gl_ctx_param *p){
 (void)cookie;(void)scan;require_owner();
 int major=p->major_ver,minor=p->minor_ver;
 bool allowed=(old||!desktop)?old_gles_version_allowed(major,minor):pf394_desktop_version_allowed(major,minor);
 int seq=++create_count;
 if(seq==1){first_major=major;first_minor=minor;}
 printf("PF394_HOST_CREATE seq=%d major=%d minor=%d shared=%d compat=%d allowed=%d\n",seq,major,minor,p->shared,p->compat_ctx,allowed);
 if(!allowed || (force45&&major==4&&minor==6&&(force45==2||seq==1))){if(allowed)puts("PF394_HOST_INJECTED_NEGOTIATION_REFUSAL 4.6");return NULL;}
 EGLContext ctx=create(major,minor,p->compat_ctx,p->shared?root:EGL_NO_CONTEXT);
 EGLint err=eglGetError();printf("PF394_HOST_CREATE_RESULT nonnull=%d egl=0x%x\n",ctx!=EGL_NO_CONTEXT,err);
 if(ctx!=EGL_NO_CONTEXT&&!accepted_major){accepted_major=major;accepted_minor=minor;}
 return ctx;
}
static int cb_current(void *cookie,int scan,void *ctx){
 (void)cookie;(void)scan;require_owner();
 if(init&&!ctx)reject("init_no_valid_context");
 EGLSurface s=ctx?surf:EGL_NO_SURFACE;
 EGLBoolean ret=eglMakeCurrent(d,s,failedbind?EGL_NO_SURFACE:s,ctx);
 bool matches=eglGetCurrentContext()==(ctx?ctx:EGL_NO_CONTEXT);
 if(!ret||!matches||(ctx&&eglGetCurrentDisplay()!=d))reject("make_current");
 if(ctx){++epoxy_count;int v=epoxy_gl_version();bool desk=epoxy_is_desktop_gl();const GLubyte*r=glGetString(GL_RENDERER);
  if(!r||!strstr((const char*)r,"LLVMPIPE")||!strstr((const char*)r,"zink")||desk!=desktop||(!old&&desktop&&v<33))reject("host_identity");
  printf("PF394_HOST_CURRENT gl=%d desktop=%d renderer=%s\n",v,desk,r);
 }
 return 0;
}
static void cb_destroy(void*cookie,void*ctx){(void)cookie;require_owner();if(ctx)eglDestroyContext(d,ctx);}
static void cb_fence(void*cookie,uint32_t fence){(void)cookie;(void)fence;}
static void setup(void){
 d=eglGetDisplay(EGL_DEFAULT_DISPLAY);if(d==EGL_NO_DISPLAY||!eglInitialize(d,NULL,NULL)||!eglBindAPI(desktop?EGL_OPENGL_API:EGL_OPENGL_ES_API))reject("setup");
 EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,desktop?EGL_OPENGL_BIT:EGL_OPENGL_ES3_BIT_KHR,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
 EGLint n=0;if(!eglChooseConfig(d,attr,&cfg,1,&n)||n!=1)reject("config");
 EGLint sa[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE};surf=eglCreatePbufferSurface(d,cfg,sa);if(surf==EGL_NO_SURFACE)reject("surface");
 root=create(desktop?4:3,desktop?6:2,0,EGL_NO_CONTEXT);if(root==EGL_NO_CONTEXT||!eglMakeCurrent(d,surf,surf,root))reject("root");
 owner=gettid();printf("PF394_HOST_SETUP desktop=%d actual=%s\n",desktop,glGetString(GL_RENDERER));
}
static void* wrong_thread(void*p){(void)p;struct virgl_renderer_gl_ctx_param a={.major_ver=4,.minor_ver=6};cb_create(NULL,0,&a);return NULL;}
int main(int argc,char**argv){
 setvbuf(stdout,NULL,_IONBF,0);if(argc!=2)return 2;const char *mode=argv[1];
 if(!strcmp(mode,"gles"))desktop=0;
 if(!strcmp(mode,"old"))old=1;
 if(!strcmp(mode,"fallback"))force45=1;
 if(!strcmp(mode,"persistent-refusal"))force45=2;
 setup();
 if(!strcmp(mode,"wrong-thread")){pthread_t t;if(pthread_create(&t,NULL,wrong_thread,NULL))return 2;pthread_join(t,NULL);return 3;}
 if(!strcmp(mode,"wrong-api")){eglBindAPI(EGL_OPENGL_ES_API);cb_current(NULL,0,root);return 3;}
 if(!strcmp(mode,"failed-bind")){failedbind=1;cb_current(NULL,0,root);return 3;}
 if(!strcmp(mode,"null-init")){init=1;cb_current(NULL,0,NULL);return 3;}
 if(!strcmp(mode,"direct")){
  struct virgl_renderer_gl_ctx_param p={.major_ver=3,.minor_ver=3};void*c=cb_create(NULL,0,&p);if(!c)return 4;cb_current(NULL,0,c);cb_destroy(NULL,c);
  const int invalid[][2]={{2,0},{3,2},{3,4},{4,-1},{4,7},{5,0}};
  for(unsigned i=0;i<sizeof invalid/sizeof invalid[0];i++){p.major_ver=invalid[i][0];p.minor_ver=invalid[i][1];if(cb_create(NULL,0,&p))return 5;}
  puts("PF394_HOST_DIRECT_33_INVALID_PASS");return 0;
 }
 struct virgl_renderer_callbacks c={.version=3,.write_fence=cb_fence,.create_gl_context=cb_create,.destroy_gl_context=cb_destroy,.make_current=cb_current};
 int cookie=1;init=1;int result=virgl_renderer_init(&cookie,desktop?0:16,&c);init=0;
 printf("PF394_HOST_RENDERER_RETURN ret=%d first=%d.%d accepted=%d.%d epoxy=%d\n",result,first_major,first_minor,accepted_major,accepted_minor,epoxy_count);
 if(result)return 6;
 if(!old&&(first_major!=4||first_minor!=6||accepted_major!=(desktop?4:3)||accepted_minor!=(desktop?(force45?5:6):2)))return 7;
 virgl_renderer_cleanup(&cookie);puts("PF394_HOST_RENDERER_PASS");return 0;
}
