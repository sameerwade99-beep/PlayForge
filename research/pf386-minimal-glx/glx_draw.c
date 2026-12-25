/* Synthetic GLX pixels; no Windows/Wine/user data. */
#include <X11/Xlib.h>
#include <GL/gl.h>
#include <GL/glx.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    Display *d=XOpenDisplay(NULL); if(!d)return 2;
    int a[]={GLX_RGBA,GLX_RED_SIZE,8,GLX_GREEN_SIZE,8,GLX_BLUE_SIZE,8,None};
    XVisualInfo *v=glXChooseVisual(d,DefaultScreen(d),a); if(!v)return 3;
    Colormap c=XCreateColormap(d,RootWindow(d,v->screen),v->visual,AllocNone);
    XSetWindowAttributes set={.colormap=c,.event_mask=StructureNotifyMask};
    Window w=XCreateWindow(d,RootWindow(d,v->screen),0,0,32,32,0,v->depth,InputOutput,v->visual,CWColormap|CWEventMask,&set);
    XMapWindow(d,w);XSync(d,False);
    GLXContext ctx=glXCreateContext(d,v,NULL,True); if(!ctx||!glXMakeCurrent(d,w,ctx))return 4;
    const char *r=(const char *)glGetString(GL_RENDERER);
    const char *ver=(const char *)glGetString(GL_VERSION);
    printf("PF386_GLX_DRAW_RENDERER=%s VERSION=%s direct=%d\n",r?r:"unknown",ver?ver:"unknown",glXIsDirect(d,ctx));
    if(!r||!strstr(r,"virgl")||!glXIsDirect(d,ctx))return 5;
    glViewport(0,0,32,32);glDisable(GL_DITHER);glDisable(GL_BLEND);glDisable(GL_DEPTH_TEST);
    glClearColor(1,0,0,1);glClear(GL_COLOR_BUFFER_BIT);glColor3f(0,1,0);
    glBegin(GL_TRIANGLES);glVertex2f(-.75f,-.75f);glVertex2f(.75f,-.75f);glVertex2f(0,.75f);glEnd();glFinish();
    unsigned char p[32*32*4];memset(p,0,sizeof(p));glReadPixels(0,0,32,32,GL_RGBA,GL_UNSIGNED_BYTE,p);
    unsigned red=0,green=0,other=0;
    for(unsigned i=0;i<32*32;i++){unsigned char *q=p+4*i;if(q[0]==255&&q[1]==0&&q[2]==0)red++;else if(q[0]==0&&q[1]==255&&q[2]==0)green++;else other++;}
    unsigned char *center=p+4*(16*32+16);
    printf("PF386_GLX_DRAW_PIXELS red=%u green=%u other=%u center=%u,%u,%u corner=%u,%u,%u\n",red,green,other,center[0],center[1],center[2],p[0],p[1],p[2]);
    int ok=glGetError()==GL_NO_ERROR&&red>0&&green>0&&other==0&&p[0]==255&&p[1]==0&&p[2]==0&&center[0]==0&&center[1]==255&&center[2]==0;
    glXMakeCurrent(d,None,NULL);glXDestroyContext(d,ctx);XDestroyWindow(d,w);XFreeColormap(d,c);XFree(v);XCloseDisplay(d);
    if(ok) puts("PF386_GLX_DRAW_PASS");
    return ok?0:6;
}
