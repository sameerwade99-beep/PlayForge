/* PlayForge standalone Windows x64 Direct3D 11 readback test.
 * Uses the public D3D11 COM ABI and ordinary Windows APIs. No CRT required.
 * This is not a PlayForge APK or a benchmark. */
typedef unsigned int U;
typedef unsigned long DWORD;
typedef long HRESULT;
typedef void *P;
typedef struct { U width,height,mips,array,format,count,quality,usage,bind,cpu,misc; } TextureDesc;
typedef struct { P data; U row_pitch,depth_pitch; } Mapped;
_Static_assert(sizeof(TextureDesc)==44,"D3D11_TEXTURE2D_DESC size");
_Static_assert(sizeof(Mapped)==16,"D3D11_MAPPED_SUBRESOURCE size");
__declspec(dllimport) HRESULT D3D11CreateDevice(P,U,P,U,const U*,U,U,P*,U*,P*);
__declspec(dllimport) P GetStdHandle(DWORD);
__declspec(dllimport) int WriteFile(P,const void*,DWORD,DWORD*,P);
__declspec(dllimport) __declspec(noreturn) void ExitProcess(U);
int _fltused;
#define SLOT(p,i,type) ((type)((*(void ***)(p))[i]))
#ifdef PF_ANDROID267
#ifndef PF_FL93
#error "Android probe requires FL9_3"
#endif
#define LOG_HANDLE ((DWORD)-12)
#else
#define LOG_HANDLE ((DWORD)-11)
#endif
static void out(const char *s){DWORD n=0,w;while(s[n])++n;WriteFile(GetStdHandle(LOG_HANDLE),s,n,&w,0);}
static void hex(U v){char b[11];const char *d="0123456789abcdef";b[0]='0';b[1]='x';for(U i=0;i<8;i++)b[2+i]=d[(v>>(28-4*i))&15];b[10]=0;out(b);}
static void number(U v){char b[11];U i=10;b[i]=0;do{b[--i]=(char)('0'+v%10);v/=10;}while(v);out(b+i);}
static void release(P p){if(p)SLOT(p,2,U(*)(P))(p);}
static U run(U driver,const char *name){
 P dev=0,ctx=0,target=0,stage=0,rtv=0; U level=0,result=1,checked=0,mismatch=0;
#ifdef PF_FL93
 const U levels[]={0x9300};
#else
 const U levels[]={0xb000,0xa100,0xa000};
#endif
 TextureDesc d={64,64,1,1,28,1,0,0,32,0,0}; /* RGBA8, DEFAULT, RENDER_TARGET */
 const float colors[3][4]={{1,0,0,1},{0,1,0,1},{0,0,1,1}};
 HRESULT h;
 out("BACKEND=");out(name);out("\r\n");
 h=D3D11CreateDevice(0,driver,0,0,levels,sizeof(levels)/sizeof(levels[0]),7,&dev,&level,&ctx);
 out("DEVICE_HRESULT=");hex((U)h);out(" FEATURE_LEVEL=");hex(level);out("\r\n");
 if(h<0||!dev||!ctx)goto done;
#ifdef PF_ANDROID267
 if(level!=0x9300)goto done;
#endif
 h=SLOT(dev,5,HRESULT(*)(P,const TextureDesc*,P,P*))(dev,&d,0,&target);
 if(h<0||!target){out("CREATE_TARGET_FAILED=");hex((U)h);goto done;}
 h=SLOT(dev,9,HRESULT(*)(P,P,P,P*))(dev,target,0,&rtv);
 if(h<0||!rtv){out("CREATE_VIEW_FAILED=");hex((U)h);goto done;}
 d.usage=3;d.bind=0;d.cpu=0x20000; /* STAGING, CPU_ACCESS_READ */
 h=SLOT(dev,5,HRESULT(*)(P,const TextureDesc*,P,P*))(dev,&d,0,&stage);
 if(h<0||!stage){out("CREATE_STAGING_FAILED=");hex((U)h);goto done;}
 for(U c=0;c<3;c++){
  Mapped m={0,0,0};
  SLOT(ctx,50,void(*)(P,P,const float*))(ctx,rtv,colors[c]);
  SLOT(ctx,47,void(*)(P,P,P))(ctx,stage,target);
  h=SLOT(ctx,14,HRESULT(*)(P,P,U,U,U,Mapped*))(ctx,stage,0,1,0,&m);
  if(h<0){out("MAP_FAILED=");hex((U)h);goto done;}
  if(!m.data||m.row_pitch<256){SLOT(ctx,15,void(*)(P,P,U))(ctx,stage,0);out("INVALID_READBACK\r\n");goto done;}
#ifdef PF_ANDROID267
  for(U y=0;y<64;y++){
   DWORD bytes=0;
   if(!WriteFile(GetStdHandle((DWORD)-11),(const unsigned char*)m.data+y*m.row_pitch,256,&bytes,0)||bytes!=256){
    SLOT(ctx,15,void(*)(P,P,U))(ctx,stage,0);
    out("PF267_WRITE_FAILED");goto done;
   }
  }
#endif
  for(U y=0;y<64;y++)for(U x=0;x<64;x++){
   const unsigned char *p=(const unsigned char*)m.data+y*m.row_pitch+4*x;
   if(p[0]!=(c==0?255:0)||p[1]!=(c==1?255:0)||p[2]!=(c==2?255:0)||p[3]!=255)++mismatch;
   ++checked;
  }
  SLOT(ctx,15,void(*)(P,P,U))(ctx,stage,0);
 }
 out("PIXELS_CHECKED=");number(checked);out(" MISMATCHES=");number(mismatch);out("\r\n");
 result=(checked!=12288||mismatch!=0);
 done:
 release(rtv);release(stage);release(target);release(ctx);release(dev);
 out("\r\nRESULT=");out(result?"FAIL":"PASS");out("\r\n");return result;
}
void mainCRTStartup(void){
#ifdef PF_FL93
 out("PLAYFORGE_D3D11_READBACK_X64_FL93\r\n");
#else
 out("PLAYFORGE_D3D11_READBACK_X64\r\n");
#endif
#ifdef PF_ANDROID267
 ExitProcess(run(1,"HARDWARE_REQUEST"));
#else
 U hardware=run(1,"HARDWARE_REQUEST"),warp=run(5,"WARP_REQUEST");
 out("SUMMARY HARDWARE=");out(hardware?"FAIL":"PASS");out(" WARP=");out(warp?"FAIL":"PASS");out("\r\n");
 ExitProcess(hardware | (warp<<1));
#endif
}
