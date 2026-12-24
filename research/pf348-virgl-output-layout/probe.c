/* Offline PF348 graphics diagnostic. No game or Android success claim.
 * Run with EGL_PLATFORM=surfaceless for a hosted Mesa baseline, or EGL_PLATFORM=x11
 * on an actual VirGL GLES guest display. No capability overrides. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#ifndef EGL_OPENGL_ES3_BIT
#define EGL_OPENGL_ES3_BIT 0x0040
#endif
#define MAX_DUAL_SOURCE_DRAW_BUFFERS_EXT 0x88FC
#define SRC1_COLOR_EXT 0x88F9
#define N 64
#define BYTES (N*N*4)
static int errors;
static const unsigned char BLUE[4]={0,0,255,255}, GREEN[4]={0,255,0,255}, RED[4]={255,0,0,255};
static const char *vs="#version 300 es\n"
 "void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.0-1.0,0.0,1.0);}\n";
static int glok(const char *where){
    GLenum e=glGetError();
    if(e==GL_NO_ERROR)return 1;
    fprintf(stderr,"PF348_GL_ERROR %s 0x%04x\n",where,e);
    while(glGetError()!=GL_NO_ERROR){}
    return 0;
}
static bool extension(const char *name){
    GLint n=0; glGetIntegerv(GL_NUM_EXTENSIONS,&n);
    for(GLint i=0;i<n;i++){
        const char *ext=(const char*)glGetStringi(GL_EXTENSIONS,(GLuint)i);
        if(ext && strcmp(ext,name)==0)return true;
    }
    return false;
}
static GLuint compile(GLenum type,const char *source,const char *label){
    GLuint s=glCreateShader(type);
    glShaderSource(s,1,&source,NULL);glCompileShader(s);
    GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
    if(!ok){
        char msg[4096]={0};glGetShaderInfoLog(s,sizeof(msg)-1,NULL,msg);
        printf("PF348_COMPILE %s FAIL %s\n",label,msg);
        glDeleteShader(s);return 0;
    }
    return s;
}
static GLuint link_program(const char *fragment,const char *label){
    GLuint v=compile(GL_VERTEX_SHADER,vs,label), f=compile(GL_FRAGMENT_SHADER,fragment,label);
    if(!v || !f){if(v)glDeleteShader(v);if(f)glDeleteShader(f);return 0;}
    GLuint p=glCreateProgram();glAttachShader(p,v);glAttachShader(p,f);glLinkProgram(p);
    GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);
    glDeleteShader(v);glDeleteShader(f);
    if(!ok){
        char msg[4096]={0};glGetProgramInfoLog(p,sizeof(msg)-1,NULL,msg);
        printf("PF348_LINK %s FAIL %s\n",label,msg);glDeleteProgram(p);return 0;
    }
    printf("PF348_LINK %s OK location0=%d location1=%d\n",label,
           glGetFragDataLocation(p,"fsout_c0"),glGetFragDataLocation(p,"fsout_c1"));
    return p;
}
static void uniform_expected(unsigned char *dst,const unsigned char *px){
    for(unsigned i=0;i<BYTES;i+=4)memcpy(dst+i,px,4);
}
static int pixels(GLenum att,const unsigned char *expected,const char *label){
    unsigned char readback[BYTES];memset(readback,0xCD,sizeof(readback));
    glReadBuffer(att);glFinish();glReadPixels(0,0,N,N,GL_RGBA,GL_UNSIGNED_BYTE,readback);
    int valid=glok(label), mismatch=0,zero=0;
    for(unsigned i=0;i<BYTES;i+=4){
        mismatch+=memcmp(readback+i,expected+i,4)!=0;
        zero+=!(readback[i]|readback[i+1]|readback[i+2]|readback[i+3]);
    }
    printf("PF348_PIXELS %s bytes=%u mismatch=%d zero=%d first=%02x%02x%02x%02x\n",label,BYTES,mismatch,zero,
        readback[0],readback[1],readback[2],readback[3]);
    return valid && mismatch==0 && zero==0;
}
static void draw(GLuint p){
    glUseProgram(p);glViewport(0,0,N,N);glDrawArrays(GL_TRIANGLES,0,3);glFinish();
}
static void result(const char *label,int ok){
    printf("PF348_CASE %s %s\n",label,ok?"PASS":"FAIL");
    if(!ok)errors++;
}
int main(void){
    EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY); EGLint a,b,n=0; EGLConfig c;
    if(d==EGL_NO_DISPLAY || !eglInitialize(d,&a,&b) ||
       !eglBindAPI(EGL_OPENGL_ES_API))goto eglfail;
    const EGLint ca[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,
        EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    if(!eglChooseConfig(d,ca,&c,1,&n)||n!=1)goto eglfail;
    const EGLint pa[]={EGL_WIDTH,N,EGL_HEIGHT,N,EGL_NONE};
    const EGLint ctxa[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};
    EGLSurface s=eglCreatePbufferSurface(d,c,pa);
    EGLContext ctx=eglCreateContext(d,c,EGL_NO_CONTEXT,ctxa);
    if(s==EGL_NO_SURFACE || ctx==EGL_NO_CONTEXT || !eglMakeCurrent(d,s,s,ctx))goto eglfail;
    printf("PF348_RENDERER %s\nPF348_GL_VERSION %s\nPF348_GLSL %s\n",
        glGetString(GL_RENDERER),glGetString(GL_VERSION),glGetString(GL_SHADING_LANGUAGE_VERSION));
    GLint db=0,att=0,dualmax=0;
    glGetIntegerv(GL_MAX_DRAW_BUFFERS,&db);
    glGetIntegerv(GL_MAX_COLOR_ATTACHMENTS,&att);
    bool dual=extension("GL_EXT_blend_func_extended");
    if(dual)glGetIntegerv(MAX_DUAL_SOURCE_DRAW_BUFFERS_EXT,&dualmax);
    printf("PF348_CAPS draw_buffers=%d color_attachments=%d dual_ext=%d dual_max=%d\n",db,att,dual,dualmax);
    if(!glok("CAPS")||db<2||att<2){result("CAPS",0);return 1;}
    GLuint fbo=0, tex[3]={0},vao=0;
    glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);
    glGenTextures(3,tex);
    for(unsigned i=0;i<3;i++){
        glBindTexture(GL_TEXTURE_2D,tex[i]);
        glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,N,N);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    }
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex[0],0);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT1,GL_TEXTURE_2D,tex[1],0);
    const GLenum both[]={GL_COLOR_ATTACHMENT0,GL_COLOR_ATTACHMENT1},one[]={GL_COLOR_ATTACHMENT0};
    glDrawBuffers(2,both);
    GLenum status=glCheckFramebufferStatus(GL_FRAMEBUFFER);
    printf("PF348_FBO status=0x%x\n",status);
    if(status!=GL_FRAMEBUFFER_COMPLETE||!glok("FBO")){result("FBO",0);return 1;}
    glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    const float bg[]={0,0,1,1}, rg[]={1,0,0,1};
    unsigned char expected[BYTES],pattern[BYTES];
    glClearBufferfv(GL_COLOR,0,bg);glClearBufferfv(GL_COLOR,1,rg);
    uniform_expected(expected,BLUE);int b0=pixels(GL_COLOR_ATTACHMENT0,expected,"CLEAR0");
    uniform_expected(expected,RED);int b1=pixels(GL_COLOR_ATTACHMENT1,expected,"CLEAR1");
    result("FBO_CLEAR",b0&&b1);
    for(unsigned y=0;y<N;y++)for(unsigned x=0;x<N;x++){
        unsigned i=(y*N+x)*4;pattern[i]=(unsigned char)(x+1);pattern[i+1]=(unsigned char)(y+1);
        pattern[i+2]=0xa7;pattern[i+3]=255;
    }
    glBindTexture(GL_TEXTURE_2D,tex[1]);
    glTexSubImage2D(GL_TEXTURE_2D,0,0,0,N,N,GL_RGBA,GL_UNSIGNED_BYTE,pattern);
    result("UPLOAD",pixels(GL_COLOR_ATTACHMENT1,pattern,"UPLOAD"));
    glReadBuffer(GL_COLOR_ATTACHMENT1);glBindTexture(GL_TEXTURE_2D,tex[2]);
    glCopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,N,N);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex[2],0);
    result("GPU_COPY",pixels(GL_COLOR_ATTACHMENT0,pattern,"COPY"));
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex[0],0);
    glDrawBuffers(1,one);glClearBufferfv(GL_COLOR,0,bg);
    const char *single="#version 300 es\nprecision highp float;\nlayout(location=0) out vec4 fsout_c0;\n"
      "void main(){fsout_c0=vec4(0,1,0,1);}\n";
    GLuint p=link_program(single,"SINGLE");
    uniform_expected(expected,GREEN);int ok=0;
    if(p){draw(p);ok=glGetFragDataLocation(p,"fsout_c0")==0 && pixels(GL_COLOR_ATTACHMENT0,expected,"SINGLE");glDeleteProgram(p);}
    result("SINGLE",ok);
    glDrawBuffers(2,both);glClearBufferfv(GL_COLOR,0,bg);glClearBufferfv(GL_COLOR,1,bg);
    const char *mrt="#version 300 es\nprecision highp float;\nlayout(location=0) out vec4 fsout_c0;\n"
      "layout(location=1) out vec4 fsout_c1;\nvoid main(){fsout_c0=vec4(0,1,0,1);fsout_c1=vec4(1,0,0,1);}\n";
    p=link_program(mrt,"MRT");int ok0=0,ok1=0;
    if(p){
        draw(p);uniform_expected(expected,GREEN);ok0=pixels(GL_COLOR_ATTACHMENT0,expected,"MRT0");
        uniform_expected(expected,RED);ok1=pixels(GL_COLOR_ATTACHMENT1,expected,"MRT1");
        ok0=ok0&&glGetFragDataLocation(p,"fsout_c0")==0&&glGetFragDataLocation(p,"fsout_c1")==1;
        glDeleteProgram(p);
    }
    result("MRT",ok0&&ok1);
    if(dual && dualmax>0){
        glDrawBuffers(1,one);glClearBufferfv(GL_COLOR,0,rg);
        const char *ds="#version 300 es\n#extension GL_EXT_blend_func_extended : require\nprecision highp float;\n"
          "layout(location=0,index=0) out vec4 fsout_c0;\nlayout(location=0,index=1) out vec4 fsout_c1;\n"
          "void main(){fsout_c0=vec4(1);fsout_c1=vec4(0,0,1,1);}\n";
        p=link_program(ds,"DUAL_SOURCE");ok=0;
        if(p){
            glEnable(GL_BLEND);glBlendFunc(SRC1_COLOR_EXT,GL_ZERO);draw(p);glDisable(GL_BLEND);
            uniform_expected(expected,BLUE);ok=pixels(GL_COLOR_ATTACHMENT0,expected,"DUAL_SOURCE");
            glDeleteProgram(p);
        }
        result("DUAL_SOURCE",ok);
        if(dualmax==1){
            const char *invalid="#version 300 es\n#extension GL_EXT_blend_func_extended : require\nprecision highp float;\n"
              "layout(location=0,index=0) out vec4 fsout_c0;\nlayout(location=1,index=1) out vec4 fsout_c1;\n"
              "void main(){fsout_c0=vec4(1);fsout_c1=vec4(1);}\n";
            p=link_program(invalid,"DUAL_OUT_OF_RANGE");
            if(p)glDeleteProgram(p);
            result("DUAL_OUT_OF_RANGE_REJECTED",p==0);
        }else printf("PF348_CASE DUAL_OUT_OF_RANGE_REJECTED SKIP dual_max=%d\n",dualmax);
    }else printf("PF348_CASE DUAL_SOURCE SKIP extension_or_limit_missing\n");
    glUseProgram(0);glDeleteVertexArrays(1,&vao);glDeleteTextures(3,tex);glDeleteFramebuffers(1,&fbo);
    eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
    eglDestroySurface(d,s);eglDestroyContext(d,ctx);eglTerminate(d);
    printf("PF348_RAW_GLES_RESULT failures=%d; no Wine, Android GPU or game certification\n",errors);
    return errors?1:0;
eglfail:
    fprintf(stderr,"PF348_EGL_INIT_FAILED error=0x%x\n",eglGetError());return 2;
}
