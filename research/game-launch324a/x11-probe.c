/* PlayForge PF324A: bounded, read-only X11 root pixels and comm-matched Linux CPU counters.
 * Never transmit screenshots, window titles, command lines, or file contents.
 * No X11 protocol modification or input injection. */
#define _POSIX_C_SOURCE 200809L
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <dirent.h>
#include <dlfcn.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

static int xerror;
static int handle_error(Display *d, XErrorEvent *event) {
    (void)d; (void)event; xerror=1; return 0;
}
static unsigned rgb(unsigned long pixel, unsigned long mask) {
    if (!mask) return 0;
    while ((mask & 1UL)==0) {pixel >>= 1; mask >>= 1;}
    return (unsigned)((pixel & mask)*255UL/mask);
}
static void process_stats(const char *exe, unsigned *matches, uint64_t *ticks) {
    const char *leaf=strrchr(exe,'/');
    leaf=leaf?leaf+1:exe;
    char needle[16]={0};
    size_t len=strlen(leaf);
    if (len>15) len=15;
    memcpy(needle,leaf,len);
    DIR *dir=opendir("/proc");
    if (!dir || !len) {if(dir) closedir(dir); return;}
    struct dirent *entry;
    while ((entry=readdir(dir))!=NULL) {
        if (!entry->d_name[0] || strspn(entry->d_name,"0123456789")!=strlen(entry->d_name)) continue;
        char path[128], record[4096];
        int n=snprintf(path,sizeof path,"/proc/%s/stat",entry->d_name);
        if(n<0 || (size_t)n>=sizeof path) continue;
        FILE *f=fopen(path,"r");
        if(!f) continue;
        char *read=fgets(record,sizeof record,f);
        fclose(f);
        if(!read) continue;
        char *start=strchr(record,'('), *end=strrchr(record,')');
        if(!start || !end || end<=start || end[1]!=' ') continue;
        *end='\0';
        if(strcmp(start+1,needle)!=0) continue;
        char *save=NULL,*field=strtok_r(end+2," \n",&save);
        uint64_t user=0,kernel=0;
        int have=0;
        for(int number=3;field && number<=15;number++,field=strtok_r(NULL," \n",&save)) {
            if(number==14 || number==15) {
                char *tail=NULL;
                uint64_t value=strtoull(field,&tail,10);
                if(!tail || *tail) break;
                if(number==14) user=value; else kernel=value;
                have++;
            }
        }
        if(have==2) {(*matches)++; *ticks+=user+kernel;}
    }
    closedir(dir);
}
#define LOAD(name) __typeof__(&name) p_##name=(__typeof__(&name))dlsym(lib,#name); if(!p_##name) goto unavailable
int main(int argc,char **argv) {
    if(argc!=2) return 2;
    unsigned matches=0; uint64_t ticks=0;
    process_stats(argv[1],&matches,&ticks);
    long tck=sysconf(_SC_CLK_TCK);
    if(tck<=0) tck=0;
    void *lib=dlopen("libX11.so.6",RTLD_NOW|RTLD_LOCAL);
    if(!lib) goto unavailable;
    LOAD(XOpenDisplay); LOAD(XCloseDisplay); LOAD(XDefaultRootWindow);
    LOAD(XQueryTree); LOAD(XGetWindowAttributes); LOAD(XGetImage);
    LOAD(XFree); LOAD(XSetErrorHandler); LOAD(XSync);
    Display *display=p_XOpenDisplay(":99");
    if(!display) goto unavailable;
    p_XSetErrorHandler(handle_error);
    Window root=p_XDefaultRootWindow(display), returned=0,parent=0,*children=NULL;
    unsigned count=0,mapped=0,green=0,red=0;
    XWindowAttributes a;
    if(!p_XGetWindowAttributes(display,root,&a) || a.width<=0 || a.height<=0 ||
       a.width>4096 || a.height>4096 || (uint64_t)a.width*(uint64_t)a.height>4194304) {
        p_XCloseDisplay(display); goto unavailable;
    }
    if(!p_XQueryTree(display,root,&returned,&parent,&children,&count)) {
        p_XCloseDisplay(display); goto unavailable;
    }
    unsigned scan=count>256?256:count;
    for(unsigned j=0;j<scan;j++) {
        XWindowAttributes w;
        if(p_XGetWindowAttributes(display,children[j],&w) && w.map_state==IsViewable &&
           w.class==InputOutput && w.width>=96 && w.height>=96) mapped++;
    }
    if(children) p_XFree(children);
    xerror=0;
    XImage *image=p_XGetImage(display,root,0,0,(unsigned)a.width,(unsigned)a.height,AllPlanes,ZPixmap);
    p_XSync(display,False);
    if(!image || xerror) {
        if(image) XDestroyImage(image);
        p_XCloseDisplay(display); goto unavailable;
    }
    uint64_t hash=UINT64_C(14695981039346656037);
    for(unsigned y=0;y<24;y++) for(unsigned x=0;x<24;x++) {
        int xx=(int)(((uint64_t)(2*x+1)*a.width)/48);
        int yy=(int)(((uint64_t)(2*y+1)*a.height)/48);
        unsigned long pixel=XGetPixel(image,xx,yy);
        unsigned r=rgb(pixel,image->red_mask),g=rgb(pixel,image->green_mask),b=rgb(pixel,image->blue_mask);
        if(g>200 && r<60 && b<60) green++;
        if(r>200 && g<60 && b<60) red++;
        hash=(hash^r)*UINT64_C(1099511628211);
        hash=(hash^g)*UINT64_C(1099511628211);
        hash=(hash^b)*UINT64_C(1099511628211);
    }
    XDestroyImage(image);
    p_XCloseDisplay(display);
    dlclose(lib);
    printf("x11=ok root=%dx%d children=%u scanned=%u mapped=%u samples=576 fnv64=%016" PRIx64 " green=%u red=%u comm_matches=%u comm_ticks=%" PRIu64 " tck=%ld\n",
        a.width,a.height,count,scan,mapped,hash,green,red,matches,ticks,tck);
    return 0;
unavailable:
    if(lib) dlclose(lib);
    printf("x11=unavailable comm_matches=%u comm_ticks=%" PRIu64 " tck=%ld\n",matches,ticks,tck);
    return 0;
}
