#include <X11/Xlib.h>
#include <stdio.h>
int main(void) {
    Display *d=XOpenDisplay(":99");
    if(!d)return 1;
    int screen=DefaultScreen(d);
    Window root=RootWindow(d,screen);
    Colormap cmap=DefaultColormap(d,screen);
    XColor green,red,exact;
    if(!XAllocNamedColor(d,cmap,"#00ff00",&green,&exact) ||
       !XAllocNamedColor(d,cmap,"#ff0000",&red,&exact))return 2;
    Window w=XCreateSimpleWindow(d,root,0,0,DisplayWidth(d,screen),DisplayHeight(d,screen),0,0,green.pixel);
    XSelectInput(d,w,ButtonPressMask);
    XMapRaised(d,w);
    XSync(d,False);
    puts("READY");fflush(stdout);
    for(;;) {
       XEvent e;XNextEvent(d,&e);
       if(e.type==ButtonPress && e.xbutton.button==1) {
          XSetWindowBackground(d,w,red.pixel);
          XClearWindow(d,w);
          XSync(d,False);
          puts("TAP");fflush(stdout);
       }
    }
}
