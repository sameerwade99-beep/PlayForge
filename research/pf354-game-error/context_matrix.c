/* Independent desktop-core capability matrix; no overrides or emulated version strings. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GL/glcorearb.h>
#include <gbm.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int context(EGLDisplay d, EGLenum api, EGLint bit, int major, int minor, int core, const char *label) {
    EGLConfig c; EGLint n=0;
    const EGLint attrs[]={EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_RENDERABLE_TYPE,bit,EGL_NONE};
    if (!eglBindAPI(api) || !eglChooseConfig(d,attrs,&c,1,&n) || n!=1) {
        printf("PF354_CONTEXT %s CONFIG_UNAVAILABLE egl=0x%x\n",label,eglGetError());return 0;
    }
    const EGLint core_attrs[]={EGL_CONTEXT_MAJOR_VERSION_KHR,major,EGL_CONTEXT_MINOR_VERSION_KHR,minor,EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR,EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,EGL_NONE};
    const EGLint legacy_attrs[]={EGL_CONTEXT_MAJOR_VERSION_KHR,major,EGL_CONTEXT_MINOR_VERSION_KHR,minor,EGL_NONE};
    EGLContext x=eglCreateContext(d,c,EGL_NO_CONTEXT,core?core_attrs:legacy_attrs);
    if (x==EGL_NO_CONTEXT) {printf("PF354_CONTEXT %s CREATE_UNAVAILABLE egl=0x%x\n",label,eglGetError());return 0;}
    if (!eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,x)) {
        printf("PF354_CONTEXT %s MAKE_CURRENT_UNAVAILABLE egl=0x%x\n",label,eglGetError());eglDestroyContext(d,x);return 0;
    }
    PFNGLGETSTRINGPROC get=(PFNGLGETSTRINGPROC)eglGetProcAddress("glGetString");
    const char *v=get?(const char*)get(GL_VERSION):NULL;
    const char *r=get?(const char*)get(GL_RENDERER):NULL;
    const char *s=get?(const char*)get(GL_SHADING_LANGUAGE_VERSION):NULL;
    int good=v && r && s && strncmp(r,"virgl",5)==0;
    printf("PF354_CONTEXT %s %s version=%s renderer=%s glsl=%s\n",label,good?"CURRENT_VIRGL":"UNVERIFIED",v?v:"NULL",r?r:"NULL",s?s:"NULL");
    eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
    eglDestroyContext(d,x);
    return good;
}
int main(void) {
    int fd=open("/dev/dri/renderD128",O_RDWR);
    if(fd<0){perror("render node");return 2;}
    struct gbm_device *g=gbm_create_device(fd);
    if(!g){close(fd);return 2;}
    EGLDisplay d=eglGetPlatformDisplay(EGL_PLATFORM_GBM_KHR,g,NULL);
    EGLint major=0,minor=0;
    if(d==EGL_NO_DISPLAY||!eglInitialize(d,&major,&minor)){printf("PF354_EGL_INIT_FAILED 0x%x\n",eglGetError());gbm_device_destroy(g);close(fd);return 2;}
    printf("PF354_EGL_VERSION %d.%d\n",major,minor);
    int es=context(d,EGL_OPENGL_ES_API,EGL_OPENGL_ES3_BIT_KHR,3,0,0,"ES30");
    int legacy=context(d,EGL_OPENGL_API,EGL_OPENGL_BIT,2,1,0,"GL21");
    int core=context(d,EGL_OPENGL_API,EGL_OPENGL_BIT,3,3,1,"GL33_CORE");
    int core43=context(d,EGL_OPENGL_API,EGL_OPENGL_BIT,4,3,1,"GL43_CORE");
    printf("PF354_CONTEXT_MATRIX es30=%d gl21=%d core33=%d core43=%d\n",es,legacy,core,core43);
    eglTerminate(d);gbm_device_destroy(g);close(fd);
    return es&&legacy?0:3;
}
