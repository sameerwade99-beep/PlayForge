/* PF350 native host EGL/GLES differential diagnostic. No permissions/storage/network. */
#include <EGL/egl.h>
#include <GLES3/gl3.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#ifdef __ANDROID__
#include <jni.h>
#endif
#define N 64
#define DUAL_MAX 0x88FC
#define SRC1_COLOR 0x88F9
static char report[65536]; static size_t used;
static void logline(const char *fmt,...){va_list a;va_start(a,fmt);if(used<sizeof(report)-1){int n=vsnprintf(report+used,sizeof(report)-used,fmt,a);if(n>0)used+=(size_t)n<sizeof(report)-used?(size_t)n:sizeof(report)-used-1;}va_end(a);}
typedef void (*bind0_t)(GLuint,GLuint,const GLchar*);
typedef void (*bindi_t)(GLuint,GLuint,GLuint,const GLchar*);
typedef GLint (*index_t)(GLuint,const GLchar*);
static int glerr(const char *where){GLenum e;int count=0;while((e=glGetError())!=GL_NO_ERROR&&count<16){logline("PF350_GL_ERROR %s code=0x%x\n",where,e);count++;}return count;}
static int ext(const char *s){GLint n=0;glGetIntegerv(GL_NUM_EXTENSIONS,&n);for(int i=0;i<n;i++){const char *p=(const char*)glGetStringi(GL_EXTENSIONS,i);if(p&&!strcmp(s,p))return 1;}return 0;}
static GLuint shader(GLenum type,const char *src){GLuint sh=glCreateShader(type);glShaderSource(sh,1,&src,NULL);glCompileShader(sh);GLint ok=0;char info[2048]={0};glGetShaderiv(sh,GL_COMPILE_STATUS,&ok);glGetShaderInfoLog(sh,sizeof(info),NULL,info);logline("PF350_COMPILE type=0x%x status=%d log=%s\n",type,ok,info);if(!ok){glDeleteShader(sh);return 0;}return sh;}
static int pixels(GLenum att,const uint8_t *ref,const char *name){uint8_t p[N*N*4];memset(p,0xCD,sizeof(p));glReadBuffer(att);glFinish();glReadPixels(0,0,N,N,GL_RGBA,GL_UNSIGNED_BYTE,p);int e=glerr(name),bad=0,zero=0;for(int i=0;i<N*N;i++){bad+=memcmp(p+i*4,ref,4)!=0;zero+=!(p[i*4]|p[i*4+1]|p[i*4+2]|p[i*4+3]);}logline("PF350_PIXELS %s mismatch=%d zero=%d first=%02x%02x%02x%02x\n",name,bad,zero,p[0],p[1],p[2],p[3]);return !e&&!bad&&!zero;}
enum decl{LOC,IMPLICIT,INDEX0,DUAL,INVALID,HOLE};
enum binding{NONE,NONINDEXED,INDEXED,DUAL_API};
struct testcase{const char *name;enum decl d;enum binding b;int ver;};
static const struct testcase cases[]={
{"EXPLICIT_300",LOC,NONE,300},{"IMPLICIT_NONINDEXED_300",IMPLICIT,NONINDEXED,300},{"IMPLICIT_INDEXED_300",IMPLICIT,INDEXED,300},{"EXPLICIT_INDEXED_300",LOC,INDEXED,300},{"EXPLICIT_INDEX0_300",INDEX0,NONE,300},{"EXPLICIT_NONINDEXED_300",LOC,NONINDEXED,300},{"EXPLICIT_INDEX0_INDEXED_300",INDEX0,INDEXED,300},{"HOLE_EXPLICIT_300",HOLE,NONE,300},{"HOLE_NONINDEXED_300",HOLE,NONINDEXED,300},{"HOLE_INDEXED_300",HOLE,INDEXED,300},{"DUAL_EXPLICIT_300",DUAL,NONE,300},{"DUAL_API_300",IMPLICIT,DUAL_API,300},{"DUAL_INVALID_300",INVALID,NONE,300},{"POST_NEGATIVE_300",LOC,NONE,300},
{"EXPLICIT_320",LOC,NONE,320},{"IMPLICIT_NONINDEXED_320",IMPLICIT,NONINDEXED,320},{"IMPLICIT_INDEXED_320",IMPLICIT,INDEXED,320},{"EXPLICIT_INDEXED_320",LOC,INDEXED,320},{"EXPLICIT_INDEX0_320",INDEX0,NONE,320},{"DUAL_EXPLICIT_320",DUAL,NONE,320},{"DUAL_INVALID_320",INVALID,NONE,320},{"POST_NEGATIVE_320",LOC,NONE,320}};
static const uint8_t blue[]={0,0,255,255},green[]={0,255,0,255},red[]={255,0,0,255};
static int test(EGLDisplay d,EGLConfig cfg,EGLSurface surf,const struct testcase *t){
const EGLint attrs[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
EGLContext ctx=eglCreateContext(d,cfg,EGL_NO_CONTEXT,attrs);int outcome=0;
logline("PF350_CASE_BEGIN %s fresh_context=1\n",t->name);
if(ctx==EGL_NO_CONTEXT||!eglMakeCurrent(d,surf,surf,ctx)){logline("PF350_EGL_ERROR 0x%x\n",eglGetError());if(ctx!=EGL_NO_CONTEXT)eglDestroyContext(d,ctx);return 0;}
GLint ver=0,min=0,draw=0,attach=0,dualmax=0;glGetIntegerv(GL_MAJOR_VERSION,&ver);glGetIntegerv(GL_MINOR_VERSION,&min);glGetIntegerv(GL_MAX_DRAW_BUFFERS,&draw);glGetIntegerv(GL_MAX_COLOR_ATTACHMENTS,&attach);int dual=ext("GL_EXT_blend_func_extended");if(dual)glGetIntegerv(DUAL_MAX,&dualmax);
logline("PF350_CONTEXT major=%d minor=%d draw=%d attach=%d dual_ext=%d dual_max=%d renderer=%s gl=%s glsl=%s\n",ver,min,draw,attach,dual,dualmax,glGetString(GL_RENDERER),glGetString(GL_VERSION),glGetString(GL_SHADING_LANGUAGE_VERSION));
bind0_t b0=(bind0_t)eglGetProcAddress("glBindFragDataLocationEXT");bindi_t bi=(bindi_t)eglGetProcAddress("glBindFragDataLocationIndexedEXT");index_t ix=(index_t)eglGetProcAddress("glGetFragDataIndexEXT");
if(draw<2||attach<2||glerr("caps"))goto done;
if((t->ver==320&&(ver<3||(ver==3&&min<2)))||((t->b!=NONE||t->d==INDEX0||t->d==DUAL||t->d==INVALID)&&!dual)||(t->d==INVALID&&dualmax!=1)||(t->b==NONINDEXED&&!b0)||((t->b==INDEXED||t->b==DUAL_API)&&!bi)){outcome=2;goto done;}
int hole=t->d==HOLE, isdual=t->d==DUAL||t->b==DUAL_API, invalid=t->d==INVALID;const char *decls;
switch(t->d){case LOC:decls="layout(location=0) out vec4 fsout_c0;\nlayout(location=1) out vec4 fsout_c1;";break;case IMPLICIT:decls="out vec4 fsout_c0;\nout vec4 fsout_c1;";break;case INDEX0:decls="layout(location=0,index=0) out vec4 fsout_c0;\nlayout(location=1,index=0) out vec4 fsout_c1;";break;case DUAL:decls="layout(location=0,index=0) out vec4 fsout_c0;\nlayout(location=0,index=1) out vec4 fsout_c1;";break;case INVALID:decls="layout(location=0,index=0) out vec4 fsout_c0;\nlayout(location=1,index=1) out vec4 fsout_c1;";break;case HOLE:decls=t->b==NONE?"layout(location=1) out vec4 fsout_c1;":"out vec4 fsout_c1;";break;default:goto done;}
const char *extension=(t->d==INDEX0||t->d==DUAL||t->d==INVALID)?"#extension GL_EXT_blend_func_extended : require\n":"";
const char *body=hole?"fsout_c1=vec4(1,0,0,1);":isdual?"fsout_c0=vec4(1);fsout_c1=vec4(0,0,1,1);":"fsout_c0=vec4(0,1,0,1);fsout_c1=vec4(1,0,0,1);";
char vs[512],fs[1024];snprintf(vs,sizeof(vs),"#version %d es\nvoid main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.0-1.0,0,1);}",t->ver);snprintf(fs,sizeof(fs),"#version %d es\n%sprecision highp float;\n%s\nvoid main(){%s}",t->ver,extension,decls,body);
logline("PF350_SOURCE %s\n",fs);
GLuint v=shader(GL_VERTEX_SHADER,vs),f=shader(GL_FRAGMENT_SHADER,fs);
if(!v||!f){if(v)glDeleteShader(v);if(f)glDeleteShader(f);if(invalid&&v&&!f){logline("PF350_NEGATIVE rejected_at_compile=1\n");outcome=1;}goto done;}
GLuint p=glCreateProgram();glAttachShader(p,v);glAttachShader(p,f);int bind_err=0;
if(t->b==NONINDEXED){if(!hole)b0(p,0,"fsout_c0");b0(p,1,"fsout_c1");}
if(t->b==INDEXED){if(!hole)bi(p,0,0,"fsout_c0");bi(p,1,0,"fsout_c1");}
if(t->b==DUAL_API){bi(p,0,0,"fsout_c0");bi(p,0,1,"fsout_c1");}
bind_err=glerr("bind");glLinkProgram(p);GLint linked=0;char info[4096]={0};glGetProgramiv(p,GL_LINK_STATUS,&linked);glGetProgramInfoLog(p,sizeof(info),NULL,info);int link_err=glerr("link");logline("PF350_LINK status=%d binding=%d bind_errors=%d link_errors=%d log=%s\n",linked,t->b,bind_err,link_err,info);
if(invalid){outcome=!linked&&!bind_err&&!link_err;goto clean_program;}
if(!linked||bind_err||link_err)goto clean_program;
GLint l0=glGetFragDataLocation(p,"fsout_c0"),l1=glGetFragDataLocation(p,"fsout_c1"),i0=-2,i1=-2;if(dual&&ix){if(!hole)i0=ix(p,"fsout_c0");i1=ix(p,"fsout_c1");}int location_ok=(hole?l0==-1:l0==0)&&l1==(isdual?0:1)&&(!(dual&&ix)||((hole||i0==0)&&i1==(isdual?1:0)));logline("PF350_LOCATION loc0=%d loc1=%d idx0=%d idx1=%d exact=%d\n",l0,l1,i0,i1,location_ok);
GLuint fb=0,tex[2]={0},vao=0;glGenFramebuffers(1,&fb);glBindFramebuffer(GL_FRAMEBUFFER,fb);glGenTextures(2,tex);for(unsigned j=0;j<2;j++){glBindTexture(GL_TEXTURE_2D,tex[j]);glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,N,N);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0+j,GL_TEXTURE_2D,tex[j],0);}
const GLenum both[]={GL_COLOR_ATTACHMENT0,GL_COLOR_ATTACHMENT1},holes[]={GL_NONE,GL_COLOR_ATTACHMENT1},one[]={GL_COLOR_ATTACHMENT0};const GLfloat cb[]={0,0,1,1}, cr[]={1,0,0,1};glDrawBuffers(2,both);
if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE||glerr("fbo"))goto clean_fb;
glClearBufferfv(GL_COLOR,0,isdual?cr:cb);glClearBufferfv(GL_COLOR,1,cb);int clear0=pixels(GL_COLOR_ATTACHMENT0,isdual?red:blue,"PRE0"),clear1=pixels(GL_COLOR_ATTACHMENT1,blue,"PRE1");
glDrawBuffers(isdual?1:2,isdual?one:hole?holes:both);glGenVertexArrays(1,&vao);glBindVertexArray(vao);glViewport(0,0,N,N);if(isdual){glEnable(GL_BLEND);glBlendFunc(SRC1_COLOR,GL_ZERO);}glUseProgram(p);glDrawArrays(GL_TRIANGLES,0,3);glFinish();int drawerr=glerr("draw");if(isdual)glDisable(GL_BLEND);
int a0=pixels(GL_COLOR_ATTACHMENT0,hole||isdual?blue:green,"A0"),a1=pixels(GL_COLOR_ATTACHMENT1,isdual?blue:red,"A1");outcome=location_ok&&clear0&&clear1&&a0&&a1&&!drawerr&&!glerr("final");
clean_fb:if(vao)glDeleteVertexArrays(1,&vao);glDeleteTextures(2,tex);glDeleteFramebuffers(1,&fb);
clean_program:glDeleteProgram(p);glDeleteShader(v);glDeleteShader(f);
done:eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);eglDestroyContext(d,ctx);logline("PF350_CASE %s %s\n",t->name,outcome==1?"PASS":outcome==2?"SKIP":"FAIL");return outcome;
}
static const char *run(void){used=0;report[0]=0;EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY);EGLint a,b,n=0;EGLConfig cfg;const EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,0x40,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};const EGLint pa[]={EGL_WIDTH,N,EGL_HEIGHT,N,EGL_NONE};
if(d==EGL_NO_DISPLAY||!eglInitialize(d,&a,&b)||!eglBindAPI(EGL_OPENGL_ES_API)||!eglChooseConfig(d,ca,&cfg,1,&n)||n!=1){logline("PF350_EGL_INIT_FAILED 0x%x\n",eglGetError());return report;}
EGLSurface surf=eglCreatePbufferSurface(d,cfg,pa);if(surf==EGL_NO_SURFACE){logline("PF350_EGL_SURFACE_FAILED 0x%x\n",eglGetError());eglTerminate(d);return report;}
int pass=0,fail=0,skip=0;for(size_t j=0;j<sizeof(cases)/sizeof(cases[0]);j++){int r=test(d,cfg,surf,&cases[j]);pass+=r==1;fail+=r==0;skip+=r==2;}eglDestroySurface(d,surf);eglTerminate(d);logline("PF350_RESULT pass=%d fail=%d skip=%d total=%zu; direct EGL/GLES only, not VirGL or Wine\n",pass,fail,skip,sizeof(cases)/sizeof(cases[0]));return report;}
#ifdef __ANDROID__
JNIEXPORT jstring JNICALL Java_com_playforge_glesdiag_MainActivity_nativeRun(JNIEnv *env,jclass cls){(void)cls;return (*env)->NewStringUTF(env,run());}
#else
int main(void){puts(run());return strstr(report,"PF350_RESULT pass=22 fail=0 skip=0")?0:1;}
#endif
