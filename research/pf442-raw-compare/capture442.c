/* Generic bounded live X11 capture via local VirtIO serial.
 * PFA4 exact adaptive flat/tree commitments over full RGB or ordered 64x64 tile deltas, one validated PFK2 response in flight.
 * No screenshot files, external network, fixture-specific pixel generation. */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/XTest.h>
#include <X11/extensions/XShm.h>
#include <X11/XKBlib.h>
#include <X11/keysym.h>
#include "control436.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <time.h>
#include <sys/stat.h>
#include <sys/prctl.h>
#include <sys/sysmacros.h>
#include <limits.h>
#include <sys/ipc.h>
#include <sys/shm.h>
#include "raw442.h"
#ifndef PF_RAW_OPT
#define PF_RAW_OPT 0
#endif
#if PF_RAW_OPT != 0 && PF_RAW_OPT != 1
#error explicit experiment mode only
#endif
#define W 1280
#define H 720
#define BYTES (W*H*3)
#define SCREEN_UID 1001
#define SCREEN_FD 8
#define READY_FD 9
#define SCREEN_SECONDS 2400
static const uint32_t K[64]={
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
static uint32_t rotr(uint32_t x,unsigned n){return (x>>n)|(x<<(32-n));}
static uint32_t get32(const unsigned char*p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static void put32(unsigned char*p,uint32_t x){p[0]=(unsigned char)(x>>24);p[1]=(unsigned char)(x>>16);p[2]=(unsigned char)(x>>8);p[3]=(unsigned char)x;}
static void put16(unsigned char*p,unsigned x){p[0]=(unsigned char)(x>>8);p[1]=(unsigned char)x;}
static void put64(unsigned char*p,uint64_t x){put32(p,(uint32_t)(x>>32));put32(p+4,(uint32_t)x);}
static void block(uint32_t*s,const unsigned char*p){
    uint32_t w[64];for(unsigned i=0;i<16;i++)w[i]=get32(p+i*4);
    for(unsigned i=16;i<64;i++){uint32_t a=w[i-15],b=w[i-2];w[i]=w[i-16]+(rotr(a,7)^rotr(a,18)^(a>>3))+w[i-7]+(rotr(b,17)^rotr(b,19)^(b>>10));}
    uint32_t a=s[0],b=s[1],c=s[2],d=s[3],e=s[4],f=s[5],g=s[6],h=s[7];
    for(unsigned i=0;i<64;i++){uint32_t t=h+(rotr(e,6)^rotr(e,11)^rotr(e,25))+((e&f)^(~e&g))+K[i]+w[i];uint32_t u=(rotr(a,2)^rotr(a,13)^rotr(a,22))+((a&b)^(a&c)^(b&c));h=g;g=f;f=e;e=d+t;d=c;c=b;b=a;a=t+u;}
    s[0]+=a;s[1]+=b;s[2]+=c;s[3]+=d;s[4]+=e;s[5]+=f;s[6]+=g;s[7]+=h;
}
static void sha(const unsigned char*p,size_t n,unsigned char*out){
    uint32_t s[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    size_t full=n&~(size_t)63;for(size_t i=0;i<full;i+=64)block(s,p+i);
    unsigned char tail[128]={0};size_t rest=n-full;memcpy(tail,p+full,rest);tail[rest]=128;size_t len=rest<56?64:128;put64(tail+len-8,(uint64_t)n*8);
    block(s,tail);if(len==128)block(s,tail+64);for(unsigned i=0;i<8;i++)put32(out+4*i,s[i]);
}
/* PFA4 canonical indexed tile tree; depends only on exact PF425 sha/put16. */
#define MT_LEAVES 256U
#define MT_TILES 240U
#define MT_W 1280U
#define MT_H 720U
#define MT_RGB (MT_W*MT_H*3)
struct merkle430 {unsigned char hash[MT_LEAVES*2][32];};
static void prefix430(unsigned char*p,unsigned domain){p[0]=(unsigned char)domain;memcpy(p+1,"PFA4",4);}
static int tile430(struct merkle430*t,const unsigned char*rgb,unsigned id){
 if(id>=MT_TILES)return 0;
 unsigned x=id%20*64,y=id/20*64,h=MT_H-y<64?MT_H-y:64;
 unsigned char buf[15+64*64*3];
 prefix430(buf,0);put16(buf+5,id);put16(buf+7,x);put16(buf+9,y);put16(buf+11,64);put16(buf+13,h);
 for(unsigned r=0;r<h;r++)memcpy(buf+15+r*64*3,rgb+((size_t)(y+r)*MT_W+x)*3,64*3);
 sha(buf,15+64*h*3,t->hash[MT_LEAVES+id]);return 1;
}
static void pad430(struct merkle430*t,unsigned id){unsigned char b[7];prefix430(b,2);put16(b+5,id);sha(b,sizeof b,t->hash[MT_LEAVES+id]);}
static void internal430(struct merkle430*t,unsigned level,unsigned i){
 unsigned idx=(MT_LEAVES>>level)+i;unsigned char b[72];prefix430(b,1);b[5]=(unsigned char)level;put16(b+6,i);memcpy(b+8,t->hash[idx*2],32);memcpy(b+40,t->hash[idx*2+1],32);sha(b,sizeof b,t->hash[idx]);
}
static void root430(uint64_t seq,unsigned kind,unsigned base_type,uint64_t base_seq,const unsigned char*base_sha,const unsigned char*content,unsigned char*out){
 unsigned char b[97];prefix430(b,3);put16(b+5,MT_W);put16(b+7,MT_H);put16(b+9,64);put16(b+11,MT_TILES);
 put64(b+13,seq);put16(b+21,kind);put16(b+23,base_type);put64(b+25,base_seq);
 memcpy(b+33,base_sha,32);memcpy(b+65,content,32);sha(b,sizeof b,out);
}
static int full430(struct merkle430*t,const unsigned char*rgb){
 memset(t,0,sizeof *t);
 for(unsigned i=0;i<MT_TILES;i++)if(!tile430(t,rgb,i))return 0;
 for(unsigned i=MT_TILES;i<MT_LEAVES;i++)pad430(t,i);
 for(unsigned l=1;l<=8;l++)for(unsigned i=0;i<(MT_LEAVES>>l);i++)internal430(t,l,i);
 return 1;
}
static int delta430(struct merkle430*next,const struct merkle430*base,const unsigned char*rgb,const unsigned char changed[MT_TILES]){
 if(next==base)return 0;
 memcpy(next,base,sizeof *next);
 unsigned char dirty[MT_LEAVES*2]={0};
 for(unsigned i=0;i<MT_TILES;i++)if(changed[i]){
  if(changed[i]!=1||!tile430(next,rgb,i))return 0;
  dirty[MT_LEAVES+i]=1;
 }
 for(unsigned l=1;l<=8;l++)for(unsigned i=0;i<(MT_LEAVES>>l);i++){
  unsigned idx=(MT_LEAVES>>l)+i;
  if(dirty[idx*2]||dirty[idx*2+1]){internal430(next,l,i);dirty[idx]=1;}
 }
 return 1;
}

static long long ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;return (long long)t.tv_sec*1000000000LL+t.tv_nsec;}
static int io(int f,void*buffer,size_t n,int write_mode,long long end){
    unsigned char*p=buffer;size_t got=0;
    while(got<n){long long now=ns();if(now<0||now>=end)return 0;
        struct pollfd q={.fd=f,.events=(short)(write_mode?POLLOUT:POLLIN)};
        int ms=(int)((end-now+999999)/1000000);if(ms>100)ms=100;
        int r=poll(&q,1,ms);if(r<0&&errno==EINTR)continue;if(r<0||(q.revents&(POLLERR|POLLNVAL|POLLHUP)))return 0;
        if(!r)continue;
        ssize_t k=write_mode?write(f,p+got,n-got):read(f,p+got,n-got);
        if(k>0){got+=(size_t)k;continue;}if(k<0&&(errno==EINTR||errno==EAGAIN||errno==EWOULDBLOCK))continue;return 0;
    }return 1;
}
static int decimal(const char*s,unsigned*out){
    if(!s||!*s)return 0;
    unsigned n=0;for(;*s;s++){if(*s<'0'||*s>'9'||n>(UINT_MAX-(unsigned)(*s-'0'))/10)return 0;n=n*10+(unsigned)(*s-'0');}
    *out=n;return 1;
}
static int x_error_code;
static int capture_x_error(Display*d,XErrorEvent*e){(void)d;x_error_code=e->error_code;return 0;}
struct shm_capture {XImage*im;XShmSegmentInfo info;int attached,marked;};
static int valid_image(const XImage*im){
    return im&&im->width==W&&im->height==H&&im->bits_per_pixel==32&&im->depth==24&&im->bytes_per_line>=W*4&&
        im->red_mask==0xff0000&&im->green_mask==0xff00&&im->blue_mask==0xff&&im->byte_order==LSBFirst;
}
static int rgb_from_image(const XImage*im,unsigned char*rgb){
    if(!valid_image(im)||!im->data)return 0;
    for(unsigned y=0;y<H;y++){const unsigned char*p=(const unsigned char*)im->data+y*(size_t)im->bytes_per_line;unsigned char*q=rgb+y*W*3;for(unsigned x=0;x<W;x++){q[x*3]=p[x*4+2];q[x*3+1]=p[x*4+1];q[x*3+2]=p[x*4];}}
    return 1;
}
static int plain_frame(Display*d,int screen,unsigned char*rgb){
    x_error_code=0;XImage*im=XGetImage(d,RootWindow(d,screen),0,0,W,H,AllPlanes,ZPixmap);
    int ok=!x_error_code&&rgb_from_image(im,rgb);if(im)XDestroyImage(im);return ok;
}
static int shm_close(Display*d,struct shm_capture*c){
    int ok=1;
    if(c->attached){x_error_code=0;if(!XShmDetach(d,&c->info))ok=0;XSync(d,False);if(x_error_code)ok=0;c->attached=0;}
    if(c->im){c->im->data=NULL;XDestroyImage(c->im);c->im=NULL;}
    if(c->info.shmaddr!=(char*)-1){if(shmdt(c->info.shmaddr))ok=0;c->info.shmaddr=(char*)-1;}
    if(c->info.shmid>=0){
        if(!c->marked&&shmctl(c->info.shmid,IPC_RMID,NULL))ok=0;
        struct shmid_ds ds;errno=0;if(shmctl(c->info.shmid,IPC_STAT,&ds)!=-1||(errno!=EINVAL&&errno!=EIDRM))ok=0;
        c->info.shmid=-1;
    }return ok;
}
static int xshm_prepare(Display*d,int screen,struct shm_capture*c){
    memset(c,0,sizeof(*c));c->info.shmid=-1;c->info.shmaddr=(char*)-1;
    int major_ver=0,minor_ver=0;Bool pixmaps=False;
    if(!XShmQueryExtension(d)||!XShmQueryVersion(d,&major_ver,&minor_ver,&pixmaps))return 0;
    c->im=XShmCreateImage(d,DefaultVisual(d,screen),(unsigned)DefaultDepth(d,screen),ZPixmap,NULL,&c->info,W,H);
    if(!valid_image(c->im)||c->im->bytes_per_line!=W*4)goto fail;
    size_t bytes=(size_t)c->im->bytes_per_line*(size_t)c->im->height;
    if(bytes!=3686400U||bytes>4U*1024U*1024U)goto fail;
    c->info.shmid=shmget(IPC_PRIVATE,bytes,IPC_CREAT|IPC_EXCL|0600);if(c->info.shmid<0)goto fail;
    c->info.shmaddr=shmat(c->info.shmid,NULL,0);if(c->info.shmaddr==(char*)-1)goto fail;
    c->im->data=c->info.shmaddr;c->info.readOnly=False;
    struct shmid_ds ds;
    if(shmctl(c->info.shmid,IPC_STAT,&ds)||ds.shm_segsz!=bytes||ds.shm_perm.uid!=SCREEN_UID||ds.shm_perm.gid!=SCREEN_UID||(ds.shm_perm.mode&0777)!=0600)goto fail;
    x_error_code=0;
    if(!XShmAttach(d,&c->info)){XSync(d,False);goto fail;}
    c->attached=1;XSync(d,False);if(x_error_code)goto fail;
    if(shmctl(c->info.shmid,IPC_RMID,NULL))goto fail;
    c->marked=1;
    if(shmctl(c->info.shmid,IPC_STAT,&ds)||!(ds.shm_perm.mode&SHM_DEST)||(ds.shm_perm.mode&0777)!=0600||ds.shm_nattch<2)goto fail;
    printf("PF418_SHM_READY version=%d.%d size=%zu mode=0600 owner=1001 marked=1\n",major_ver,minor_ver,bytes);fflush(stdout);return 1;
fail:
    fprintf(stderr,"PF418_SHM_INIT_FAILED x_error=%d errno=%d\n",x_error_code,errno);
    (void)shm_close(d,c);return 0;
}
static int shm_frame(Display*d,int screen,struct shm_capture*c,unsigned char*rgb){
    x_error_code=0;
    if(!XShmGetImage(d,RootWindow(d,screen),c->im,0,0,AllPlanes)||x_error_code)return 0;
    return rgb_from_image(c->im,rgb);
}
struct phase_stats {uint64_t n,sum,min,max;};
static int phase_add(struct phase_stats *p,long long a,long long b){
    if(a<0||b<a||p->n>=48000)return 0;
    uint64_t n=(uint64_t)(b-a);if(UINT64_MAX-p->sum<n)return 0;
    if(!p->n||n<p->min)p->min=n;
    if(n>p->max)p->max=n;
    p->n++;p->sum+=n;return 1;
}
static void phase_print(const char *name,const struct phase_stats*p){
    printf("PF435_STAGE %s n=%llu sum_ns=%llu min_ns=%llu max_ns=%llu\n",name,(unsigned long long)p->n,(unsigned long long)p->sum,(unsigned long long)p->min,(unsigned long long)p->max);
}
static unsigned dirty_bin(unsigned y){return y==0?0:y<64?1:y<128?2:y<256?3:y<512?4:5;}
/* Only explicit ASCII/Backspace/Enter; never expose arbitrary modifier/keycodes. */
struct key436 {KeyCode code;int shift;};
static int keyboard_state436(Display*d,unsigned mods){
    XkbStateRec s;
    return XkbGetState(d,XkbUseCoreKbd,&s)==Success&&s.group==0&&s.base_group==0&&s.latched_group==0&&s.locked_group==0&&s.mods==mods&&s.base_mods==mods&&!s.latched_mods&&!s.locked_mods;
}
static int key_up436(Display*d,KeyCode code){
    char map[32];XQueryKeymap(d,map);
    return !(map[code>>3]&(1U<<(code&7)));
}
static int key_map436(Display*d,unsigned ascii,struct key436*out){
    if(!pf436_key(ascii))return 0;
    KeySym wanted=ascii==8?XK_BackSpace:ascii==13?XK_Return:(KeySym)ascii;
    int lo,hi;XDisplayKeycodes(d,&lo,&hi);
    if(lo<8||hi>255||lo>hi)return 0;
    XModifierKeymap *mod=XGetModifierMapping(d);if(!mod||mod->max_keypermod<0||mod->max_keypermod>256){if(mod)XFreeModifiermap(mod);return 0;}
    int found=0;
    for(unsigned level=0;level<=1&&!found;level++){
        for(int k=lo;k<=hi;k++){
            int modifier=0;for(int i=0;i<8*mod->max_keypermod;i++)if(mod->modifiermap[i]==k){modifier=1;break;}
            if(modifier||XkbKeycodeToKeysym(d,(KeyCode)k,0,(int)level)!=wanted)continue;
            unsigned consumed=0;KeySym actual=NoSymbol;
            if(!XkbLookupKeySym(d,(KeyCode)k,level?ShiftMask:0,&consumed,&actual)||actual!=wanted)continue;
            out->code=(KeyCode)k;out->shift=(int)level;found=1;break;
        }
    }
    XFreeModifiermap(mod);return found;
}
static int keyboard_ready436(Display*d,KeyCode*shift){
    int opcode,event,error,major=XkbMajorVersion,minor=XkbMinorVersion;
    if(!XkbQueryExtension(d,&opcode,&event,&error,&major,&minor)||!keyboard_state436(d,0))return 0;
    *shift=XKeysymToKeycode(d,XK_Shift_L);
    if(!*shift||XkbKeycodeToKeysym(d,*shift,0,0)!=XK_Shift_L||XkbKeysymToModifiers(d,XK_Shift_L)!=ShiftMask||!key_up436(d,*shift))return 0;
    struct key436 k;
    for(unsigned a=0;a<127;a++)if(pf436_key(a)&&(!key_map436(d,a,&k)||k.code==*shift))return 0;
    XSync(d,False);return !x_error_code;
}
static int keyboard_apply436(Display*d,KeyCode shift,unsigned ascii){
    struct key436 k;
    if(!keyboard_state436(d,0)||!key_map436(d,ascii,&k)||k.code==shift||!key_up436(d,k.code)||!key_up436(d,shift)||x_error_code)return 0;
    int ok=1,pressed=0,shift_attempt=0;
    if(k.shift){
        shift_attempt=1;
        if(!XTestFakeKeyEvent(d,shift,True,CurrentTime))ok=0;
        XSync(d,False);
        if(x_error_code||!keyboard_state436(d,ShiftMask))ok=0;
    }
    if(ok){pressed=1;if(!XTestFakeKeyEvent(d,k.code,True,CurrentTime))ok=0;}
    /* Always attempt the releases for keys this operation could have pressed. */
    if(pressed&&!XTestFakeKeyEvent(d,k.code,False,CurrentTime))ok=0;
    if(shift_attempt&&!XTestFakeKeyEvent(d,shift,False,CurrentTime))ok=0;
    XSync(d,False);
    if(x_error_code||!keyboard_state436(d,0)||!key_up436(d,k.code)||!key_up436(d,shift)){
        if(pressed)(void)XTestFakeKeyEvent(d,k.code,False,CurrentTime);
        if(shift_attempt)(void)XTestFakeKeyEvent(d,shift,False,CurrentTime);
        XSync(d,False);ok=0;
    }
    return ok;
}
int main(int argc,char**argv){
    unsigned expected_major,expected_minor;
    if(argc!=3||!decimal(argv[1],&expected_major)||!decimal(argv[2],&expected_minor))return 1;
    if(getuid()!=SCREEN_UID||geteuid()!=SCREEN_UID||getgid()!=SCREEN_UID||getegid()!=SCREEN_UID||getgroups(0,NULL)!=0)return 2;
    if(prctl(PR_GET_NO_NEW_PRIVS,0L,0L,0L,0L)!=1||prctl(PR_SET_DUMPABLE,0L,0L,0L,0L)||prctl(PR_GET_DUMPABLE,0L,0L,0L,0L)!=0)return 2;
    struct stat st;int fd=SCREEN_FD;
    if(fstat(fd,&st)||!S_ISCHR(st.st_mode)||st.st_uid!=0||st.st_gid!=0||(st.st_mode&0777)!=0600||major(st.st_rdev)!=expected_major||minor(st.st_rdev)!=expected_minor)return 3;
    int flags=fcntl(fd,F_GETFL);if(flags<0||(flags&O_ACCMODE)!=O_RDWR||fcntl(fd,F_SETFL,flags|O_NONBLOCK)||fcntl(fd,F_SETFD,FD_CLOEXEC))return 3;
    struct stat ready;if(fstat(READY_FD,&ready)||!S_ISFIFO(ready.st_mode)||ready.st_uid!=0||ready.st_gid!=0||(ready.st_mode&0777)!=0600||fcntl(READY_FD,F_SETFD,FD_CLOEXEC))return 3;
    puts("PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK");fflush(stdout);
    Display*d=XOpenDisplay(NULL);if(!d)return 4;int screen=DefaultScreen(d);
    int width=DisplayWidth(d,screen),height=DisplayHeight(d,screen),ev,err,major,minor;
    if(width!=W||height!=H||!XTestQueryExtension(d,&ev,&err,&major,&minor))return 5;
    unsigned char *rgb=malloc(BYTES),*prev=malloc(BYTES),*oracle442=malloc(BYTES);if(!rgb||!prev||!oracle442)return 6;
    struct raw442 raw={0};if(PF_RAW_OPT){raw.committed=malloc(R442_RAW);raw.pending=malloc(R442_RAW);if(!raw.committed||!raw.pending)return 6;}
    unsigned char base_sha[32]={0},base_flat[32]={0};uint64_t base_seq=0;unsigned base_type=0,streak=0;
    struct merkle430 bank0,bank1,*base_tree=&bank0,*pending_tree=&bank1;
    unsigned char probe[32];sha((const unsigned char*)"abc",3,probe);
    static const unsigned char expected[32]={0xba,0x78,0x16,0xbf,0x8f,0x01,0xcf,0xea,0x41,0x41,0x40,0xde,0x5d,0xae,0x22,0x23,0xb0,0x03,0x61,0xa3,0x96,0x17,0x7a,0x9c,0xb4,0x10,0xff,0x61,0xf2,0x00,0x15,0xad};
    if(memcmp(probe,expected,32))return 7;
    XSetErrorHandler(capture_x_error);
    KeyCode shift436;
    if(!keyboard_ready436(d,&shift436)){puts("PF436_KEYBOARD_MAPPING_NOT_SAFE");fflush(stdout);return 20;}
    struct shm_capture shared;
    if(!xshm_prepare(d,screen,&shared))return 15;
    if(!plain_frame(d,screen,rgb)||!shm_frame(d,screen,&shared,prev)||memcmp(rgb,prev,BYTES)){
        puts("PF418_INITIAL_DUAL_RGB_MISMATCH");fflush(stdout);(void)shm_close(d,&shared);return 16;
    }
    unsigned char first_plain[32],first_shm[32];sha(rgb,BYTES,first_plain);sha(prev,BYTES,first_shm);
    if(memcmp(first_plain,first_shm,32)){(void)shm_close(d,&shared);return 16;}
    printf("PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=");for(unsigned i=0;i<32;i++)printf("%02x",first_plain[i]);puts("");fflush(stdout);
    printf("PF416_CAPTURE_ROOT=%dx%d VIEWPORT=%dx%d XTEST=%d.%d\n",width,height,W,H,major,minor);puts("PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND");puts("PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY");puts("PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720");fflush(stdout);
    ssize_t ready_sent;do{ready_sent=write(READY_FD,"R\n",2);}while(ready_sent<0&&errno==EINTR);if(ready_sent!=2)return 7;close(READY_FD);
    long long initial_ns=ns();if(initial_ns<0)return 8;
    long long overall=initial_ns+(long long)SCREEN_SECONDS*1000000000LL;
    uint64_t keys=0,deltas=0,payload_total=0,taps=0,key_ops=0,key_printable=0,key_backspace=0,key_enter=0;
    long long prior_start=0,min_gap=LLONG_MAX;
    struct phase_stats capture={0},compare={0},hash={0},send={0},ack={0},pace={0},modes[6]={{0}};
    static const char *const mode_names[6]={"flat_key","flat_dynamic","flat_static","tree_rebuild","tree_dynamic","tree_static"};
    uint64_t dirty[6]={0},raw_static442=0,raw_only442=0,converted442=0;
    struct phase_stats transfer442={0},snapshot442_stats={0},prepare442={0},oracle442_stats={0},commit442_stats={0};
    for(uint64_t seq=1;seq<UINT64_MAX;seq++){
        long long start=ns();if(start<0||start>=overall)return 8;
        if(prior_start){long long gap=start-prior_start;if(gap<50000000LL){(void)shm_close(d,&shared);return 18;}if(gap<min_gap)min_gap=gap;}
        prior_start=start;
        x_error_code=0;
        if(!XShmGetImage(d,RootWindow(d,screen),shared.im,0,0,AllPlanes)||x_error_code||
           !valid_image(shared.im)||shared.im->format!=ZPixmap||shared.im->xoffset!=0||
           shared.im->bytes_per_line!=W*4||shared.im->data!=shared.info.shmaddr){(void)shm_close(d,&shared);return 9;}
        long long transferred=ns(),snapped=transferred;
        unsigned char h[136]={0},changed[240]={0};
        unsigned count=0,payload=0,first_dirty=H;
        unsigned periodic=(seq-1)%60==0,kind=1,pending_streak=0;
        struct result442 result={.first_dirty=H};
        if(PF_RAW_OPT){
            if(!snapshot442(&raw,(const unsigned char*)shared.im->data,R442_RAW,(unsigned)shared.im->bytes_per_line,seq)){(void)shm_close(d,&shared);return 9;}
            snapped=ns();
            if(!build442(&raw,rgb,prev,periodic,1,&result)){(void)shm_close(d,&shared);return 9;}
            memcpy(changed,result.changed,sizeof changed);count=result.count;payload=result.payload;first_dirty=result.first_dirty;
            if(base_seq&&!periodic&&!result.raw_tiles)raw_static442++;
            if(base_seq&&!periodic&&result.raw_tiles&&!count)raw_only442++;
            converted442+=result.converted_tiles;
        }else{
            if(!rgb_from_image(shared.im,rgb)){(void)shm_close(d,&shared);return 9;}
            converted442+=240;
            if(base_seq){
                for(unsigned id=0;id<240;id++){
                    unsigned x=(id%20)*64,y=(id/20)*64,rh=H-y<64?H-y:64;
                    for(unsigned row=0;row<rh;row++){
                        size_t off=((size_t)(y+row)*W+x)*3;
                        if(memcmp(rgb+off,prev+off,64*3)){changed[id]=1;count++;payload+=4+64*rh*3;if(y+row<first_dirty)first_dirty=y+row;break;}
                    }
                }
            }
        }
        long long prepared=ns();
        /* Research-only independent same-XImage scalar RGB reference each actual frame. */
        if(!rgb_from_image(shared.im,oracle442)||memcmp(rgb,oracle442,BYTES)){puts("PF442_FULL_SAME_CAPTURE_RGB_ORACLE_MISMATCH");fflush(stdout);(void)shm_close(d,&shared);return 22;}
        long long acquired=ns();
        if(!phase_add(&transfer442,start,transferred)||!phase_add(&snapshot442_stats,transferred,snapped)||!phase_add(&prepare442,snapped,prepared)||!phase_add(&oracle442_stats,prepared,acquired)){(void)shm_close(d,&shared);return 22;}
        if(periodic||payload>=BYTES){kind=0;count=0;payload=BYTES;}
        else if(base_type==2){kind=count<=95?2:1;}
        else{
            if(base_type!=1){(void)shm_close(d,&shared);return 19;}
            pending_streak=count==0?streak:count<=16?streak+1:0;
            if(pending_streak>=3){kind=3;pending_streak=0;}
        }
        memcpy(h,"PFA4",4);put16(h+4,4);put16(h+6,136);put64(h+8,seq);put16(h+16,W);put16(h+18,H);put32(h+20,payload);
        put64(h+24,base_seq);memcpy(h+32,base_sha,32);put16(h+100,base_type);
        long long compared=ns();
        const unsigned char *content=NULL;
        if(kind<2){
            if(kind==1&&count==0){
                if(base_type!=1||base_seq!=seq-1||first_dirty!=H){(void)shm_close(d,&shared);return 19;}
                memcpy(h+104,base_flat,32);
            }else sha(rgb,BYTES,h+104);
            content=h+104;
        }else if(kind==3){
            if(base_type!=1||!count||!full430(pending_tree,rgb)){(void)shm_close(d,&shared);return 19;}
            content=pending_tree->hash[1];
        }else{
            if(base_type!=2){(void)shm_close(d,&shared);return 19;}
            if(count){if(!delta430(pending_tree,base_tree,rgb,changed)){(void)shm_close(d,&shared);return 19;}content=pending_tree->hash[1];}
            else content=base_tree->hash[1];
        }
        if(kind&&count)dirty[dirty_bin(first_dirty)]++;
        unsigned mode_index=kind==0?0:kind==1?(count?1:2):kind==3?3:count?4:5;
        root430(seq,kind,base_type,base_seq,base_sha,content,h+64);
        put16(h+96,kind);put16(h+98,count);
        long long captured=ns(),deadline=captured+7000000000LL;if(deadline>overall)deadline=overall;
        if(!io(fd,h,sizeof(h),1,deadline))return 10;
        if(!kind){if(!io(fd,rgb,BYTES,1,deadline))return 10;}
        else {
            unsigned char tile[4+64*64*3];
            for(unsigned id=0;id<240;id++)if(changed[id]){
                unsigned x=(id%20)*64,y=(id/20)*64,rh=H-y<64?H-y:64;
                put16(tile,id);put16(tile+2,0);
                for(unsigned row=0;row<rh;row++)memcpy(tile+4+row*64*3,rgb+((size_t)(y+row)*W+x)*3,64*3);
                if(!io(fd,tile,4+rh*64*3,1,deadline))return 10;
            }
        }
        long long sent=ns();
        unsigned char a[24];if(!io(fd,a,sizeof(a),0,deadline))return 11;
        long long acked=ns();if(!phase_add(&capture,start,acquired)||!phase_add(&compare,acquired,compared)||!phase_add(&hash,compared,captured)||!phase_add(&modes[mode_index],compared,captured)||!phase_add(&send,captured,sent)||!phase_add(&ack,sent,acked)){(void)shm_close(d,&shared);return 11;}
        struct pf436_control control;
        if(!pf436_control_parse(a,sizeof a,seq,&control))return 12;
        unsigned op=control.op,x=control.x,y=control.y;
        if(kind)deltas++;else keys++;payload_total+=payload;
        if(op==2){
            printf("PF435_MODE_COUNTS flat_key=%llu flat_dynamic=%llu flat_static=%llu tree_rebuild=%llu tree_dynamic=%llu tree_static=%llu payload_bytes=%llu\n",(unsigned long long)modes[0].n,(unsigned long long)modes[1].n,(unsigned long long)modes[2].n,(unsigned long long)modes[3].n,(unsigned long long)modes[4].n,(unsigned long long)modes[5].n,(unsigned long long)payload_total);
            printf("PF436_KEYBOARD_COUNTS keys=%llu printable=%llu backspace=%llu enter=%llu\n",(unsigned long long)key_ops,(unsigned long long)key_printable,(unsigned long long)key_backspace,(unsigned long long)key_enter);
            printf("PF425_DIRTY_ROWS row0=%llu row1_63=%llu row64_127=%llu row128_255=%llu row256_511=%llu row512_719=%llu\n",(unsigned long long)dirty[0],(unsigned long long)dirty[1],(unsigned long long)dirty[2],(unsigned long long)dirty[3],(unsigned long long)dirty[4],(unsigned long long)dirty[5]);
            phase_print("capture",&capture);phase_print("compare",&compare);phase_print("hash",&hash);phase_print("send",&send);phase_print("ack",&ack);phase_print("pace",&pace);
            for(unsigned i=0;i<6;i++)phase_print(mode_names[i],&modes[i]);
            printf("PF442_RAW_COUNTS mode=%u oracle_frames=%llu raw_static=%llu raw_padding_only=%llu converted_tiles=%llu\n",(unsigned)PF_RAW_OPT,(unsigned long long)oracle442_stats.n,(unsigned long long)raw_static442,(unsigned long long)raw_only442,(unsigned long long)converted442);
            printf("PF442_STAGE transfer n=%llu sum_ns=%llu min_ns=%llu max_ns=%llu\n",(unsigned long long)transfer442.n,(unsigned long long)transfer442.sum,(unsigned long long)transfer442.min,(unsigned long long)transfer442.max);
            printf("PF442_STAGE snapshot n=%llu sum_ns=%llu min_ns=%llu max_ns=%llu\n",(unsigned long long)snapshot442_stats.n,(unsigned long long)snapshot442_stats.sum,(unsigned long long)snapshot442_stats.min,(unsigned long long)snapshot442_stats.max);
            printf("PF442_STAGE prepare n=%llu sum_ns=%llu min_ns=%llu max_ns=%llu\n",(unsigned long long)prepare442.n,(unsigned long long)prepare442.sum,(unsigned long long)prepare442.min,(unsigned long long)prepare442.max);
            printf("PF442_STAGE oracle n=%llu sum_ns=%llu min_ns=%llu max_ns=%llu\n",(unsigned long long)oracle442_stats.n,(unsigned long long)oracle442_stats.sum,(unsigned long long)oracle442_stats.min,(unsigned long long)oracle442_stats.max);
            printf("PF442_STAGE commit n=%llu sum_ns=%llu min_ns=%llu max_ns=%llu\n",(unsigned long long)commit442_stats.n,(unsigned long long)commit442_stats.sum,(unsigned long long)commit442_stats.min,(unsigned long long)commit442_stats.max);
            fflush(stdout);printf("PF435_CAPTURE_PACING frames=%llu min_start_gap_ns=%lld backend=shm\n",(unsigned long long)seq,seq>1?min_gap:0);fflush(stdout);
            if(!shm_close(d,&shared)){puts("PF418_SHM_CLEANUP_FAILED");fflush(stdout);return 17;}
            puts("PF418_SHM_DETACHED_AND_REMOVED");fflush(stdout);free(rgb);free(prev);free(oracle442);free(raw.committed);free(raw.pending);close(fd);XCloseDisplay(d);
            printf("PF416_GUEST_SCREEN_STREAM_DONE frames=%llu taps=%llu stop=1 keys=%llu deltas=%llu payload_bytes=%llu\n",(unsigned long long)seq,(unsigned long long)taps,(unsigned long long)keys,(unsigned long long)deltas,(unsigned long long)payload_total);fflush(stdout);return 0;
        }
        if(op==1){if(!XTestFakeMotionEvent(d,screen,(int)x,(int)y,CurrentTime)||!XTestFakeButtonEvent(d,1,True,CurrentTime)||!XTestFakeButtonEvent(d,1,False,CurrentTime))return 13;XSync(d,False);if(x_error_code)return 13;taps++;}
        if(op==3){if(!keyboard_apply436(d,shift436,x)){puts("PF436_KEYBOARD_EVENT_FAILED_RELEASE_ATTEMPTED");fflush(stdout);(void)shm_close(d,&shared);return 21;}key_ops++;if(x==8)key_backspace++;else if(x==13)key_enter++;else key_printable++;}
        if(kind>=2&&(kind==3||count)){struct merkle430*old_tree=base_tree;base_tree=pending_tree;pending_tree=old_tree;}
        if(kind<2){memcpy(base_flat,h+104,32);base_type=1;}else{memset(base_flat,0,32);base_type=2;}streak=pending_streak;
        long long commit_start=ns();
        if(PF_RAW_OPT&&!commit442(&raw,prev,rgb,&result,kind==0,seq)){(void)shm_close(d,&shared);return 22;}
        unsigned char *old=prev;prev=rgb;rgb=old;memcpy(base_sha,h+64,32);base_seq=seq;
        if(!phase_add(&commit442_stats,commit_start,ns())){(void)shm_close(d,&shared);return 22;}
        long long pace_start=ns();if(pace_start<acked){(void)shm_close(d,&shared);return 18;}
        long long next=start+50000000LL;if(next>overall)next=overall;
        struct timespec ts={next/1000000000LL,next%1000000000LL};
        int sleep_rc;do{sleep_rc=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&ts,NULL);}while(sleep_rc==EINTR);if(sleep_rc||!phase_add(&pace,pace_start,ns())){(void)shm_close(d,&shared);return 18;}
    }return 14;
}
