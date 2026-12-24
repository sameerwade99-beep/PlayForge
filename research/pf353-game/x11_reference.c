/* PF353 known native Xorg window reference: map, query root, exact root pixel, destroy.
 * Used only inside a disposable offline guest. */
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static int count(Display *d, Window root,Window target) {
    Window r,p,*children=NULL;unsigned n=0;int found=0;
    if(!XQueryTree(d,root,&r,&p,&children,&n))return -1;
    for(unsigned i=0;i<n;i++)if(children[i]==target)found++;
    if(children)XFree(children);
    return found;
}
int main(void) {
    Display *d=XOpenDisplay(NULL);if(!d){puts("PF353_NATIVE_X11_OPEN_FAIL");return 1;}
    int screen=DefaultScreen(d);Window root=RootWindow(d,screen);
    XColor exact={0},actual={0};
    if(!XAllocNamedColor(d,DefaultColormap(d,screen),"blue",&actual,&exact)){XCloseDisplay(d);return 2;}
    Window w=XCreateSimpleWindow(d,root,30,30,160,120,0,actual.pixel,actual.pixel);
    if(!w){XCloseDisplay(d);return 3;}
    XStoreName(d,w,"PF353 native X11 reference");
    XMapRaised(d,w);XSync(d,False);XClearWindow(d,w);XSync(d,False);
    usleep(100000);
    XWindowAttributes attr={0};int mapped=XGetWindowAttributes(d,w,&attr)&&attr.map_state==IsViewable;
    int child=count(d,root,w);
    XImage *im=XGetImage(d,root,50,50,1,1,AllPlanes,ZPixmap);
    int pixel=im&&XGetPixel(im,0,0)==actual.pixel;
    if(im)XDestroyImage(im);
    printf("PF353_NATIVE_X11_WINDOW mapped=%d child=%d root_blue=%d\n",mapped,child,pixel);
    XDestroyWindow(d,w);XSync(d,False);
    int removed=count(d,root,w)==0;
    XCloseDisplay(d);
    if(mapped&&child==1&&pixel&&removed){puts("PF353_NATIVE_X11_REFERENCE_PASS");return 0;}
    return 4;
}
