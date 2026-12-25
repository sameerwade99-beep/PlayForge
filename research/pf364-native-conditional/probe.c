/* PF364 standalone EGL-native conditional-render capability semantics; no feature overrides. */
#include <epoxy/egl.h>
#include <epoxy/gl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
static void check(const char *where){GLenum e=glGetError();if(e){fprintf(stderr,"GL_ERROR %s 0x%x\n",where,e);exit(1);}}
typedef void (*BeginFn)(GLuint,GLenum);typedef void (*EndFn)(void);
static BeginFn begin_cond;static EndFn end_cond;
static GLuint shader(GLenum type,const char *src){GLuint s=glCreateShader(type);glShaderSource(s,1,&src,NULL);glCompileShader(s);GLint ok;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);if(!ok){char log[2048];glGetShaderInfoLog(s,sizeof(log),NULL,log);fprintf(stderr,"%s\n",log);exit(1);}return s;}
static void fence(void){GLsync sync=glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE,0);assert(sync);GLenum v=glClientWaitSync(sync,GL_SYNC_FLUSH_COMMANDS_BIT,1000000000ULL);assert(v==GL_ALREADY_SIGNALED||v==GL_CONDITION_SATISFIED);glDeleteSync(sync);check("fence");}
static void pixel(int r,int g,int b){unsigned char p[4];glReadPixels(8,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);check("ReadPixels");assert(abs(p[0]-r)<=1&&abs(p[1]-g)<=1&&abs(p[2]-b)<=1);}
static void draw(void){glDrawArrays(GL_TRIANGLES,0,3);}
static void background(void){glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);}
static GLuint query(int visible,int ready){GLuint q,got=0;glGenQueries(1,&q);background();glColorMask(GL_FALSE,GL_FALSE,GL_FALSE,GL_FALSE);glBeginQuery(GL_ANY_SAMPLES_PASSED,q);if(visible)draw();glEndQuery(GL_ANY_SAMPLES_PASSED);glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);check("query lifecycle");if(ready){fence();glGetQueryObjectuiv(q,GL_QUERY_RESULT,&got);assert((got!=0)==visible);}return q;}
static void mode(GLenum mode,int visible,int inverted,int clear,int ready){
    GLuint q=query(visible,ready); background();begin_cond(q,mode);if(clear){glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);}else draw();end_cond();check("conditional render");fence();
    int enabled=visible^inverted;
    pixel(enabled?0:255,enabled&&!clear?255:0,enabled&&clear?255:0);
    glDeleteQueries(1,&q);check("delete query");printf("PF364_MODE_OK mode=0x%x query=%d inverted=%d clear=%d ready=%d\n",mode,visible,inverted,clear,ready);
}
int main(int argc,char **argv){
    int es=argc==2&&!strcmp(argv[1],"gles");int desktop=!es;
    EGLDisplay d=eglGetPlatformDisplayEXT(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,NULL);
    assert(d!=EGL_NO_DISPLAY);EGLint major,minor;assert(eglInitialize(d,&major,&minor));assert(eglBindAPI(es?EGL_OPENGL_ES_API:EGL_OPENGL_API));
    EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,es?EGL_OPENGL_ES3_BIT:EGL_OPENGL_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    EGLConfig cfg;EGLint n;assert(eglChooseConfig(d,ca,&cfg,1,&n)&&n==1);
    EGLint pa[]={EGL_WIDTH,16,EGL_HEIGHT,16,EGL_NONE};EGLSurface p=eglCreatePbufferSurface(d,cfg,pa);assert(p!=EGL_NO_SURFACE);
    EGLint ea[]={EGL_CONTEXT_MAJOR_VERSION_KHR,3,EGL_CONTEXT_MINOR_VERSION_KHR,2,EGL_NONE};
    EGLint da[]={EGL_CONTEXT_MAJOR_VERSION_KHR,3,EGL_CONTEXT_MINOR_VERSION_KHR,3,EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR,EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,EGL_NONE};
    EGLContext c=eglCreateContext(d,cfg,EGL_NO_CONTEXT,es?ea:da);assert(c!=EGL_NO_CONTEXT&&eglMakeCurrent(d,p,p,c));
    printf("PF364_ACTUAL_CONTEXT api=%s version=%s renderer=%s glsl=%s\n",es?"GLES":"GL",glGetString(GL_VERSION),glGetString(GL_RENDERER),glGetString(GL_SHADING_LANGUAGE_VERSION));
    assert((epoxy_is_desktop_gl()!=0)==desktop);
    int has=epoxy_has_gl_extension("GL_NV_conditional_render"),inv=desktop&&epoxy_has_gl_extension("GL_ARB_conditional_render_inverted");
    printf("PF364_FEATURES nv_conditional=%d core_conditional=%d inverted=%d\n",has,desktop&&epoxy_gl_version()>=30,inv);
    if(!desktop&&!has){puts("PF364_GLES_NATIVE_CONDITIONAL_UNAVAILABLE_NO_CALLS");goto done;}
    if(desktop){begin_cond=glBeginConditionalRender;end_cond=glEndConditionalRender;}else{begin_cond=glBeginConditionalRenderNV;end_cond=glEndConditionalRenderNV;}
    assert(begin_cond&&end_cond);
    const char *vs_es="#version 300 es\nvoid main(){const vec2 a[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));gl_Position=vec4(a[gl_VertexID],0,1);}";
    const char *fs_es="#version 300 es\nprecision highp float;out vec4 c;void main(){c=vec4(0,1,0,1);}";
    const char *vs_gl="#version 330 core\nvoid main(){const vec2 a[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));gl_Position=vec4(a[gl_VertexID],0,1);}";
    const char *fs_gl="#version 330 core\nout vec4 c;void main(){c=vec4(0,1,0,1);}";
    GLuint vs=shader(GL_VERTEX_SHADER,es?vs_es:vs_gl),fs=shader(GL_FRAGMENT_SHADER,es?fs_es:fs_gl),pr=glCreateProgram();glAttachShader(pr,vs);glAttachShader(pr,fs);glLinkProgram(pr);GLint ok;glGetProgramiv(pr,GL_LINK_STATUS,&ok);assert(ok);glUseProgram(pr);GLuint vao;glGenVertexArrays(1,&vao);glBindVertexArray(vao);glViewport(0,0,16,16);glDisable(GL_DEPTH_TEST);glDisable(GL_SCISSOR_TEST);check("program");
    background();draw();fence();pixel(0,255,0);
    for(GLenum m=0x8e13;m<=0x8e16;m++)for(int v=0;v<=1;v++)for(int k=0;k<=1;k++)mode(m,v,0,k,1);
    if(inv)for(GLenum m=0x8e17;m<=0x8e1a;m++)for(int v=0;v<=1;v++)for(int k=0;k<=1;k++)mode(m,v,1,k,1);
    /* Pending WAIT must resolve actual zero/positive result: no readback before BeginConditionalRender. */
    for(int v=0;v<2;v++)mode(0x8e13,v,0,0,0);
    /* Pending NO_WAIT can conservatively draw or wait; report result not conformance claim. */
    for(int v=0;v<2;v++){GLuint q=query(v,0);background();GLint avail=0;glGetQueryObjectiv(q,GL_QUERY_RESULT_AVAILABLE,&avail);begin_cond(q,0x8e14);draw();end_cond();fence();unsigned char px[4];glReadPixels(8,8,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);check("pending no-wait");assert((px[0]==255&&px[1]==0)||(px[0]==0&&px[1]==255));if(v||avail)assert(px[1]==(v?255:0));printf("PF364_NOWAIT query=%d available_at_sample=%d pixel=%u,%u\n",v,avail,px[0],px[1]);glDeleteQueries(1,&q);}
    GLuint q=query(1,1);begin_cond(q,0x8e13);begin_cond(q,0x8e13);assert(glGetError()==GL_INVALID_OPERATION);end_cond();end_cond();assert(glGetError()==GL_INVALID_OPERATION);glDeleteQueries(1,&q);check("nested lifecycle");glDeleteVertexArrays(1,&vao);glDeleteProgram(pr);glDeleteShader(vs);glDeleteShader(fs);puts("PF364_CONDITIONAL_NATIVE_SYNTHETIC_PIXEL_SEMANTICS_PASS");
done:eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,c);eglDestroySurface(d,p);eglTerminate(d);return 0;
}