/* Host-only accelerated GLX moving viewport. Real X11 button event toggles
 * visible background. No network, screenshots, or game. */
#define _GNU_SOURCE
#include <GL/gl.h>
#include <GL/glx.h>
#include <X11/Xlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <signal.h>
static volatile sig_atomic_t done;
static void stop(int s){(void)s;done=1;}
int main(void){
    Display*d=XOpenDisplay(NULL);if(!d)return 1;
    int screen=DefaultScreen(d),attrs[]={GLX_RGBA,GLX_DOUBLEBUFFER,GLX_RED_SIZE,8,GLX_GREEN_SIZE,8,GLX_BLUE_SIZE,8,None};
    XVisualInfo*v=glXChooseVisual(d,screen,attrs);if(!v)return 2;
    Window root=RootWindow(d,screen);Colormap cm=XCreateColormap(d,root,v->visual,AllocNone);
    XSetWindowAttributes a={.colormap=cm,.event_mask=StructureNotifyMask|ButtonPressMask|ExposureMask,.override_redirect=True};
    Window w=XCreateWindow(d,root,0,0,1280,720,0,v->depth,InputOutput,v->visual,CWColormap|CWEventMask|CWOverrideRedirect,&a);
    if(!w)return 3;
    XStoreName(d,w,"PF414 accelerated viewport");XMapRaised(d,w);XSync(d,False);
    XWindowAttributes wa;if(!XGetWindowAttributes(d,w,&wa)||wa.map_state!=IsViewable||wa.width!=1280||wa.height!=720)return 4;
    GLXContext gl=glXCreateContext(d,v,NULL,True);
    if(!gl||!glXIsDirect(d,gl)||!glXMakeCurrent(d,w,gl))return 5;
    const GLubyte*renderer=glGetString(GL_RENDERER);if(!renderer||strncmp((const char*)renderer,"virgl",5))return 6;
    printf("PF414_GLX_VIEWPORT_READY root=%dx%d viewport=%dx%d renderer=%s\n",DisplayWidth(d,screen),DisplayHeight(d,screen),wa.width,wa.height,renderer);fflush(stdout);
    signal(SIGTERM,stop);signal(SIGINT,stop);unsigned tick=0;int toggled=0;
    while(!done&&tick<1800){
        while(XPending(d)){XEvent e;XNextEvent(d,&e);if(e.type==ButtonPress&&e.xbutton.button==1){
            toggled^=1;printf("PF414_GLX_VIEWPORT_USER_EVENT x=%d y=%d toggled=%d\n",e.xbutton.x,e.xbutton.y,toggled);fflush(stdout);}}
        glViewport(0,0,1280,720);glDisable(GL_SCISSOR_TEST);
        if(toggled)glClearColor(0.0f,0.75f,0.1f,1.0f);else glClearColor(0.1f,0.2f,0.8f,1.0f);
        glClear(GL_COLOR_BUFFER_BIT);glEnable(GL_SCISSOR_TEST);
        glScissor((int)((tick*17)%1140),510,130,110);glClearColor(1.0f,0.5f,0.0f,1.0f);glClear(GL_COLOR_BUFFER_BIT);glDisable(GL_SCISSOR_TEST);
        glXSwapBuffers(d,w);if(glGetError()!=GL_NO_ERROR)return 7;
        tick++;struct timespec ts={0,33333333};nanosleep(&ts,NULL);
    }
    glXMakeCurrent(d,None,NULL);glXDestroyContext(d,gl);XDestroyWindow(d,w);XFree(v);XCloseDisplay(d);
    return done?0:8;
}
