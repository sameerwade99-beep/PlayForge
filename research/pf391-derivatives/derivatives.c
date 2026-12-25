/* PF391 truthful derivative control: no cap overrides, no game data.
 * GLX actual guest context, standard and exact fine/coarse derivative pixels.
 */
#define GL_GLEXT_PROTOTYPES
#include <X11/Xlib.h>
#include <GL/gl.h>
#include <GL/glext.h>
#include <GL/glx.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
enum { W=16,H=16 };
static int has_ext(const char *name){
    GLint n=0;glGetIntegerv(GL_NUM_EXTENSIONS,&n);
    if(glGetError()!=GL_NO_ERROR || n<0 || n>4096)return -1;
    for(GLint i=0;i<n;i++){const char *v=(const char *)glGetStringi(GL_EXTENSIONS,(GLuint)i);if(v&&!strcmp(v,name))return 1;}
    return 0;
}
static GLuint compile(GLenum kind,const char *src,const char *tag){
    GLuint s=glCreateShader(kind);if(!s)return 0;
    glShaderSource(s,1,&src,NULL);glCompileShader(s);
    GLint ok=0;glGetShaderiv(s,GL_COMPILE_STATUS,&ok);
    printf("PF391_SHADER_COMPILE tag=%s status=%d\n",tag,ok);
    if(!ok){char log[1024]={0};GLsizei n=0;glGetShaderInfoLog(s,sizeof(log)-1,&n,log);for(int i=0;i<n;i++)if((unsigned char)log[i]<32 && log[i]!='\n'&&log[i]!='\t')log[i]='?';printf("PF391_SHADER_LOG tag=%s %s\n",tag,log);glDeleteShader(s);return 0;}
    return s;
}
static int draw(GLuint vs,const char *fs,const char *tag,GLuint vao,GLuint fbo,int interior){
    GLuint frag=compile(GL_FRAGMENT_SHADER,fs,tag);if(!frag)return 0;
    GLuint p=glCreateProgram();glAttachShader(p,vs);glAttachShader(p,frag);glLinkProgram(p);
    GLint ok=0;glGetProgramiv(p,GL_LINK_STATUS,&ok);
    printf("PF391_LINK tag=%s status=%d\n",tag,ok);
    if(!ok){char log[1024]={0};glGetProgramInfoLog(p,sizeof(log)-1,NULL,log);printf("PF391_LINK_LOG tag=%s %s\n",tag,log);glDeleteProgram(p);glDeleteShader(frag);return 0;}
    glBindFramebuffer(GL_FRAMEBUFFER,fbo);glViewport(0,0,W,H);glBindVertexArray(vao);
    glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);
    glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);
    glUseProgram(p);glDrawArrays(GL_TRIANGLES,0,3);glFinish();
    unsigned char px[W*H*4];memset(px,0,sizeof(px));
    glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,px);
    unsigned green=0,red=0,other=0;
    for(int y=interior;y<H-interior;y++)for(int x=interior;x<W-interior;x++){
        unsigned char *q=px+4*(x+y*W);
        if(q[0]==0&&q[1]==255&&q[2]==0&&q[3]==255)green++;
        else if(q[0]==255&&q[1]==0&&q[2]==0&&q[3]==255)red++;
        else other++;
    }
    GLenum err=glGetError();unsigned expected=(W-2*interior)*(H-2*interior);
    printf("PF391_PIXEL tag=%s green=%u red=%u other=%u expected=%u glerror=0x%x\n",tag,green,red,other,expected,err);
    glUseProgram(0);glDeleteProgram(p);glDeleteShader(frag);
    return green==expected&&red==0&&other==0&&err==GL_NO_ERROR;
}
int main(void){
    const char *vs_src="#version 330 core\nvoid main(){const vec2 p[3]=vec2[3](vec2(-1,-1),vec2(3,-1),vec2(-1,3));gl_Position=vec4(p[gl_VertexID],0,1);}\n";
    const char *standard="#version 330 core\nout vec4 color;void main(){float v=2.0*gl_FragCoord.x+3.0*gl_FragCoord.y;bool ok=abs(dFdx(v)-2.0)<0.01&&abs(dFdy(v)-3.0)<0.01&&abs(fwidth(v)-5.0)<0.01;color=ok?vec4(0,1,0,1):vec4(1,0,0,1);}\n";
    const char *fine_linear="#version 330 core\n#extension GL_ARB_derivative_control : require\nout vec4 color;void main(){float v=2.0*gl_FragCoord.x+3.0*gl_FragCoord.y;bool ok=abs(dFdxFine(v)-2.0)<0.01&&abs(dFdyFine(v)-3.0)<0.01&&abs(dFdxCoarse(v)-2.0)<0.01&&abs(dFdyCoarse(v)-3.0)<0.01&&abs(fwidthFine(v)-5.0)<0.01&&abs(fwidthCoarse(v)-5.0)<0.01;color=ok?vec4(0,1,0,1):vec4(1,0,0,1);}\n";
    /* Nonlinear x*y separates fine values by row/column. Coarse may
       choose the neighboring quad's row/column; do not demand one choice. */
    const char *fine_nonlinear="#version 330 core\n#extension GL_ARB_derivative_control : require\nout vec4 color;void main(){vec2 p=gl_FragCoord.xy;float v=p.x*p.y;float dx=dFdxFine(v),dy=dFdyFine(v),cx=dFdxCoarse(v),cy=dFdyCoarse(v);bool fine=abs(dx-p.y)<0.01&&abs(dy-p.x)<0.01&&abs(fwidthFine(v)-(p.x+p.y))<0.01;bool coarse=abs(cx-p.y)<1.01&&abs(cy-p.x)<1.01&&abs(fwidthCoarse(v)-(abs(cx)+abs(cy)))<0.01;color=(fine&&coarse)?vec4(0,1,0,1):vec4(1,0,0,1);}\n";
    Display *d=XOpenDisplay(NULL);if(!d)return 2;
    int attrs[]={GLX_RGBA,GLX_RED_SIZE,8,GLX_GREEN_SIZE,8,GLX_BLUE_SIZE,8,None};
    XVisualInfo *v=glXChooseVisual(d,DefaultScreen(d),attrs);if(!v)return 3;
    Colormap c=XCreateColormap(d,RootWindow(d,v->screen),v->visual,AllocNone);
    XSetWindowAttributes set={.colormap=c,.event_mask=StructureNotifyMask};
    Window w=XCreateWindow(d,RootWindow(d,v->screen),0,0,W,H,0,v->depth,InputOutput,v->visual,CWColormap|CWEventMask,&set);
    XMapWindow(d,w);XSync(d,False);
    GLXContext ctx=glXCreateContext(d,v,NULL,True);if(!ctx||!glXMakeCurrent(d,w,ctx))return 4;
    const char *renderer=(const char *)glGetString(GL_RENDERER),*version=(const char *)glGetString(GL_VERSION),*sl=(const char *)glGetString(GL_SHADING_LANGUAGE_VERSION);
    int cap=has_ext("GL_ARB_derivative_control");
    printf("PF391_DERIVATIVE_CAP advertised=%d renderer=%s version=%s glsl=%s direct=%d\n",cap,renderer?renderer:"unknown",version?version:"unknown",sl?sl:"unknown",glXIsDirect(d,ctx));
    if(!renderer||!strstr(renderer,"virgl")||!glXIsDirect(d,ctx)||cap<0)return 5;
    GLuint vao=0,fbo=0,tex=0;glGenVertexArrays(1,&vao);glBindVertexArray(vao);
    glGenTextures(1,&tex);glBindTexture(GL_TEXTURE_2D,tex);glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,W,H,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex,0);
    if(glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE)return 6;
    GLuint vs=compile(GL_VERTEX_SHADER,vs_src,"vs");if(!vs)return 7;
    if(!draw(vs,standard,"standard",vao,fbo,0))return 8;
    int pass=0;
    if(!cap){
        GLuint rejected=compile(GL_FRAGMENT_SHADER,fine_linear,"require-unsupported");
        if(rejected){glDeleteShader(rejected);puts("PF391_UNADVERTISED_BUT_COMPILED_NO_CAP_CLAIM");return 9;}
        puts("PF391_FINE_UNSUPPORTED_CONFIRMED");pass=1;
    }else{
        if(!draw(vs,fine_linear,"fine-coarse-linear",vao,fbo,0))return 10;
        if(!draw(vs,fine_nonlinear,"fine-coarse-nonlinear",vao,fbo,1))return 11;
        puts("PF391_FINE_COARSE_DERIVATIVE_PASS");pass=1;
    }
    glDeleteShader(vs);glDeleteFramebuffers(1,&fbo);glDeleteTextures(1,&tex);glDeleteVertexArrays(1,&vao);
    glXMakeCurrent(d,None,NULL);glXDestroyContext(d,ctx);XDestroyWindow(d,w);XFreeColormap(d,c);XFree(v);XCloseDisplay(d);
    return pass?0:12;
}
