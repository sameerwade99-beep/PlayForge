/* Private Xvfb interaction: bounded readback and a single left-button tap.
 * Only ASCII fixed commands on an inherited tty; no shell, file or network API. */
#define _POSIX_C_SOURCE 200809L
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <dlfcn.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <termios.h>
#include <unistd.h>

enum { W=256, H=144, LIMIT=4096 };
static int xerror;
static int handle_error(Display *d,XErrorEvent *ev) {(void)d;(void)ev;xerror=1;return 0;}
static unsigned rgb(unsigned long p,unsigned long mask) {
    if(!mask) return 0;
    while(!(mask&1UL)){p>>=1;mask>>=1;}
    return (unsigned)((p&mask)*255UL/mask);
}
static int fail(const char *stage) {
    printf("PF326_GUEST_LIVE_FAILURE=%s errno=%d\n",stage,errno);
    return 3;
}
#define LOAD(name) __typeof__(&name) p_##name=(__typeof__(&name))dlsym(lib,#name); if(!p_##name)return fail(#name)
int main(void) {
    setvbuf(stdout,NULL,_IOLBF,0);
    struct termios t;
    if(tcgetattr(STDIN_FILENO,&t)) return fail("tty-getattr");
    if(t.c_lflag & (ICANON|ECHO|ISIG|IEXTEN)) return fail("tty-not-raw");
    if(t.c_iflag & (ICRNL|INLCR|IGNCR|IXON|IXOFF)) return fail("tty-input-flags");
    void *lib=dlopen("libX11.so.6",RTLD_NOW|RTLD_LOCAL);
    if(!lib)return fail("libX11");
    void *xtst=dlopen("/pf326-libXtst.so.6",RTLD_NOW|RTLD_LOCAL);
    if(!xtst){
        const char *msg=dlerror();
        printf("PF326B_GUEST_XTEST_LOADER_ERROR=%.180s\n",msg?msg:"unknown");
        return fail("libXtst");
    }
    LOAD(XOpenDisplay); LOAD(XCloseDisplay); LOAD(XDefaultRootWindow);
    LOAD(XGetWindowAttributes); LOAD(XQueryTree); LOAD(XFree);
    LOAD(XGetImage); LOAD(XSync); LOAD(XSetErrorHandler);
    typedef Bool (*query_fn)(Display*,int*,int*,int*,int*);
    typedef int (*motion_fn)(Display*,int,int,int,unsigned long);
    typedef int (*button_fn)(Display*,unsigned int,Bool,unsigned long);
    query_fn query=(query_fn)dlsym(xtst,"XTestQueryExtension");
    motion_fn motion=(motion_fn)dlsym(xtst,"XTestFakeMotionEvent");
    button_fn button=(button_fn)dlsym(xtst,"XTestFakeButtonEvent");
    if(!query||!motion||!button)return fail("xtest-symbols");
    Display *d=p_XOpenDisplay(":99");
    if(!d)return fail("x-open-display");
    p_XSetErrorHandler(handle_error);
    int e,b,major,minor;
    if(!query(d,&e,&b,&major,&minor))return fail("xtest-extension");
    Window root=p_XDefaultRootWindow(d);
    puts("PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096");
    char line[96];
    unsigned last=0;
    unsigned attempt=0;
    for(;attempt<LIMIT && fgets(line,sizeof line,stdin);attempt++) {
        unsigned seq=0,x=0,y=0;
        int consumed=0, tap=0;
        if(!strchr(line,'\n')) {
            int ch; while((ch=getchar())!=EOF&&ch!='\n'){}
            puts("PF326_GUEST_LIVE_REJECT=syntax"); continue;
        }
        /* Sequence at most four digits; coordinates at most three. Canonical syntax required. */
        if(sscanf(line,"PF326_CAP=%4u%n",&seq,&consumed)==1 &&
           line[consumed]=='\n') {}
        else if(sscanf(line,"PF326_TAP=%4u:%3u:%3u%n",&seq,&x,&y,&consumed)==3 &&
                line[consumed]=='\n') tap=1;
        else {puts("PF326_GUEST_LIVE_REJECT=syntax");continue;}
        char canonical[96];
        if(tap)snprintf(canonical,sizeof canonical,"PF326_TAP=%u:%u:%u\n",seq,x,y);
        else snprintf(canonical,sizeof canonical,"PF326_CAP=%u\n",seq);
        if(strcmp(line,canonical)||!seq||seq<=last||seq>LIMIT||
           (tap&&(x>=W||y>=H))) {printf("PF326_GUEST_LIVE_REJECT=%u\n",seq);continue;}
        last=seq;
        XWindowAttributes a;
        Window returned,parent,*children=NULL;
        unsigned count=0,mapped=0;
        xerror=0;
        if(!p_XGetWindowAttributes(d,root,&a)||a.width<96||a.height<96||
           a.width>4096||a.height>4096||(uint64_t)a.width*a.height>4194304||
           !p_XQueryTree(d,root,&returned,&parent,&children,&count)) {
            printf("PF326_GUEST_LIVE_UNAVAILABLE=%u\n",seq);continue;
        }
        for(unsigned j=0;j<count&&j<256;j++){
            XWindowAttributes w;
            if(p_XGetWindowAttributes(d,children[j],&w)&&w.map_state==IsViewable&&
               w.class==InputOutput&&w.width>=96&&w.height>=96)mapped++;
        }
        if(children)p_XFree(children);
        if(!mapped){printf("PF326_GUEST_LIVE_UNAVAILABLE=%u\n",seq);continue;}
        if(tap){
            int px=(int)(((uint64_t)(2*x+1)*a.width)/(2*W));
            int py=(int)(((uint64_t)(2*y+1)*a.height)/(2*H));
            xerror=0;
            int m=motion(d,-1,px,py,0), p=0,r=0;
            /* Always release if press was attempted. */
            if(m){p=button(d,1,True,0);r=button(d,1,False,0);}
            p_XSync(d,False);
            if(!m||!p||!r||xerror){printf("PF326_GUEST_LIVE_UNAVAILABLE=%u\n",seq);continue;}
            printf("PF326_GUEST_LIVE_TAP=%u x=%u y=%u\n",seq,x,y);
            continue;
        }
        xerror=0;
        XImage *im=p_XGetImage(d,root,0,0,(unsigned)a.width,(unsigned)a.height,AllPlanes,ZPixmap);
        p_XSync(d,False);
        if(!im||xerror){if(im)XDestroyImage(im);printf("PF326_GUEST_LIVE_UNAVAILABLE=%u\n",seq);continue;}
        unsigned char frame[W*H*2];
        uint64_t hash=UINT64_C(14695981039346656037);
        size_t idx=0;
        for(unsigned j=0;j<H;j++)for(unsigned i=0;i<W;i++){
            int px=(int)(((uint64_t)(2*i+1)*a.width)/(2*W));
            int py=(int)(((uint64_t)(2*j+1)*a.height)/(2*H));
            unsigned long pix=XGetPixel(im,px,py);
            unsigned v=((rgb(pix,im->red_mask)>>3)<<11)|((rgb(pix,im->green_mask)>>2)<<5)|(rgb(pix,im->blue_mask)>>3);
            frame[idx++]=(unsigned char)v;frame[idx++]=(unsigned char)(v>>8);
        }
        XDestroyImage(im);
        for(size_t i=0;i<sizeof frame;i++)hash=(hash^frame[i])*UINT64_C(1099511628211);
        printf("PF326_GUEST_LIVE_FRAME_BEGIN=%u size=256x144 format=rgb565le fnv64=%016" PRIx64 "\n",seq,hash);
        for(unsigned j=0;j<H;j++){
            char hex[W*4+1];static const char digits[]="0123456789abcdef";
            for(unsigned i=0;i<W*2;i++){
                unsigned v=frame[j*W*2+i];hex[i*2]=digits[v>>4];hex[i*2+1]=digits[v&15];
            }
            hex[W*4]=0;
            printf("PF326_GUEST_LIVE_FRAME_ROW=%u:%u:%s\n",seq,j,hex);
        }
        printf("PF326_GUEST_LIVE_FRAME_END=%u fnv64=%016" PRIx64 "\n",seq,hash);
    }
    if(attempt==LIMIT) puts("PF326_GUEST_LIVE_EXHAUSTED=4096");
    p_XCloseDisplay(d);
    return 0;
}
