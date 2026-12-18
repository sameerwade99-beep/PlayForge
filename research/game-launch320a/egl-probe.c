#include <stdio.h>
#include <dlfcn.h>
#include <string.h>
typedef void *(*GetDisplay)(void *);
typedef unsigned int (*Initialize)(void *, int *, int *);
typedef unsigned int (*Terminate)(void *);
typedef const char *(*QueryString)(void *, int);
#define LOAD(type, var, symbol) \
    type var = NULL; do { void *p = dlsym(handle, symbol); \
    if (!p) { fprintf(stderr,"PF320_EGL_SYMBOL_MISSING=%s\n",symbol); return 2; } \
    _Static_assert(sizeof(var)==sizeof(p),"pointer ABI"); memcpy(&var,&p,sizeof(var)); } while (0)
int main(void) {
    void *handle=dlopen("libEGL.so.1",RTLD_NOW|RTLD_LOCAL);
    if (!handle) { fprintf(stderr,"PF320_EGL_DLOPEN_FAILED=%s\n",dlerror()); return 1; }
    LOAD(GetDisplay,get_display,"eglGetDisplay");
    LOAD(Initialize,initialize,"eglInitialize");
    LOAD(Terminate,terminate,"eglTerminate");
    LOAD(QueryString,query_string,"eglQueryString");
    void *display=get_display(NULL);
    int major=0,minor=0;
    if (!display || !initialize(display,&major,&minor)) { fprintf(stderr,"PF320_EGL_INITIALIZE_FAILED\n"); return 3; }
    const char *vendor=query_string(display,0x3053);
    if (!vendor || major<1 || (major==1 && minor<4)) return 4;
    printf("PF320_GUEST_EGL_VERSION=%d.%d vendor=%s\n",major,minor,vendor);
    if (!terminate(display)) return 5;
    dlclose(handle);
    puts("PF320_GUEST_EGL_INITIALIZE_OK");
    return 0;
}
