/* PF353 visible Windows D3D11 9_3 app, separate imported fixture (not a game certification).
 * No network, no user data; actual hardware-type device, swapchain Present, staging readback
 * and Win32 left-click owned marker. All output is inside its disposable imported copy. */
#define COBJMACROS
#include <windows.h>
#include <d3d11.h>
#include <dxgi.h>
#include <GL/gl.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>

static volatile LONG clicked=0;
static LRESULT CALLBACK wndproc(HWND w,UINT m,WPARAM wp,LPARAM lp) {
    if(m==WM_LBUTTONDOWN) { InterlockedExchange(&clicked,1); return 0; }
    if(m==WM_CLOSE) { PostQuitMessage(5); return 0; }
    return DefWindowProcA(w,m,wp,lp);
}
static int record(const char *name,const char *s) {
    FILE *f=fopen(name,"wb");
    if(!f) return 0;
    int ok=fwrite(s,1,strlen(s),f)==strlen(s);
    return fclose(f)==0 && ok;
}

static FILE *phase_log;
static void phase(const char *name, long a, long b) {
    if(phase_log){fprintf(phase_log,"PF353_PHASE %s a=%ld b=%ld\n",name,a,b);fflush(phase_log);}
}
static void phase_string(const char *name,const char *s) {
    if(phase_log){fprintf(phase_log,"PF353_PHASE %s %s\n",name,s?s:"NULL");fflush(phase_log);}
}
typedef HGLRC (WINAPI *CreateAttribs)(HDC,HGLRC,const int *);
static void wgl_probe(HINSTANCE instance, unsigned own) {
    WNDCLASSA wc={0};
    wc.style=own?CS_OWNDC:0;wc.lpfnWndProc=DefWindowProcA;wc.hInstance=instance;
    wc.lpszClassName=own?"PF353WglOwn":"PF353WglShared";wc.hCursor=LoadCursor(NULL,IDC_ARROW);
    if(!RegisterClassA(&wc)){phase("WGL_CLASS_FAIL",own,GetLastError());return;}
    HWND w=CreateWindowA(wc.lpszClassName,"PF353 WGL diagnostic",WS_OVERLAPPEDWINDOW|WS_VISIBLE,40,40,320,240,NULL,NULL,instance,NULL);
    if(!w){phase("WGL_WINDOW_FAIL",own,GetLastError());return;}
    ShowWindow(w,SW_SHOW);UpdateWindow(w);
    HDC dc=GetDC(w);
    phase("WGL_WINDOW_VISIBLE",own,IsWindowVisible(w));
    phase("WGL_DC_OWNERSHIP",own,dc&&WindowFromDC(dc)==w);
    if(!dc){DestroyWindow(w);return;}
    PIXELFORMATDESCRIPTOR pfd={0};
    pfd.nSize=sizeof(pfd);pfd.nVersion=1;pfd.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    pfd.iPixelType=PFD_TYPE_RGBA;pfd.cColorBits=24;pfd.cDepthBits=24;pfd.cAlphaBits=8;pfd.iLayerType=PFD_MAIN_PLANE;
    SetLastError(0);int f=ChoosePixelFormat(dc,&pfd);
    phase("WGL_CHOOSE_FORMAT",own,f);phase("WGL_CHOOSE_ERROR",own,GetLastError());
    PIXELFORMATDESCRIPTOR observed={0};
    int count=DescribePixelFormat(dc,61,sizeof(observed),&observed);
    phase("WGL_FORMAT61_COUNT_FLAGS",count,(long)observed.dwFlags);
    if(f<=0){ReleaseDC(w,dc);DestroyWindow(w);return;}
    SetLastError(0);BOOL set=SetPixelFormat(dc,f,&pfd);
    phase("WGL_SET_FORMAT",own,set);phase("WGL_SET_ERROR",own,GetLastError());
    phase("WGL_GET_FORMAT",own,GetPixelFormat(dc));
    if(!set){ReleaseDC(w,dc);DestroyWindow(w);return;}
    SetLastError(0);HGLRC gl=wglCreateContext(dc);
    phase("WGL_CREATE",own,gl!=NULL);phase("WGL_CREATE_ERROR",own,GetLastError());
    if(!gl){ReleaseDC(w,dc);DestroyWindow(w);return;}
    SetLastError(0);BOOL made=wglMakeCurrent(dc,gl);
    phase("WGL_MAKE_CURRENT",own,made);phase("WGL_CURRENT_ERROR",own,GetLastError());
    if(made) {
        phase_string("WGL_VERSION",(const char *)glGetString(GL_VERSION));
        phase_string("WGL_RENDERER",(const char *)glGetString(GL_RENDERER));
        RECT r;GetClientRect(w,&r);glViewport(0,0,r.right,r.bottom);
        glClearColor(0,0,1,1);glClear(GL_COLOR_BUFFER_BIT);glFinish();
        GLubyte pixel[4]={0};
        glReadPixels(20,20,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        phase("WGL_BLUE_READBACK",own,pixel[0]==0&&pixel[1]==0&&pixel[2]==255);
        SetLastError(0);BOOL swapped=SwapBuffers(dc);
        phase("WGL_SWAP",own,swapped);phase("WGL_SWAP_ERROR",own,GetLastError());
        union { PROC raw; CreateAttribs typed; } create;
        create.raw=wglGetProcAddress("wglCreateContextAttribsARB");
        if(create.raw && (intptr_t)create.raw!=-1 && (uintptr_t)create.raw>3) {
            const int attribs[]={0x2091,3,0x2092,3,0x9126,1,0};
            SetLastError(0);HGLRC core=create.typed(dc,NULL,attribs);
            phase("WGL_CORE33_CREATE",own,core!=NULL);phase("WGL_CORE33_ERROR",own,GetLastError());
            if(core) {
                BOOL current=wglMakeCurrent(dc,core);
                phase("WGL_CORE33_CURRENT",own,current);
                if(current) {
                    phase_string("WGL_CORE33_VERSION",(const char *)glGetString(GL_VERSION));
                    phase_string("WGL_CORE33_RENDERER",(const char *)glGetString(GL_RENDERER));
                }
                wglMakeCurrent(dc,gl);wglDeleteContext(core);
            }
        } else phase("WGL_CORE33_NO_EXTENSION",own,0);
        ULONGLONG end=GetTickCount64()+8000ULL;
        while(GetTickCount64()<end){MSG m;while(PeekMessageA(&m,NULL,0,0,PM_REMOVE)){TranslateMessage(&m);DispatchMessageA(&m);}Sleep(50);}
        wglMakeCurrent(NULL,NULL);
    }
    wglDeleteContext(gl);ReleaseDC(w,dc);DestroyWindow(w);
}

int WINAPI WinMain(HINSTANCE instance,HINSTANCE old,LPSTR cmd,int show) {
    (void)old;(void)cmd;(void)show;
    phase_log=fopen("pf353-wgl.txt","wb");
    if(!phase_log)return 24;
    wgl_probe(instance,0);wgl_probe(instance,1);
    WNDCLASSA wc={0};wc.style=CS_OWNDC|CS_HREDRAW|CS_VREDRAW;wc.lpfnWndProc=wndproc;wc.hInstance=instance;wc.lpszClassName="PlayForgePF353D3D";wc.hCursor=LoadCursor(NULL,IDC_ARROW);
    if(!RegisterClassA(&wc)) return 10;
    RECT r={0,0,640,360};AdjustWindowRect(&r,WS_OVERLAPPEDWINDOW,FALSE);
    HWND w=CreateWindowA(wc.lpszClassName,"PlayForge PF353 Direct3D interactive fixture",WS_OVERLAPPEDWINDOW|WS_VISIBLE,80,80,r.right-r.left,r.bottom-r.top,NULL,NULL,instance,NULL);
    if(!w) return 11;
    ShowWindow(w,SW_SHOWNORMAL);UpdateWindow(w);
    HDC dc=GetDC(w);phase("D3D_WINDOW_VISIBLE",1,IsWindowVisible(w));phase("D3D_DC_OWNERSHIP",1,dc&&WindowFromDC(dc)==w);if(dc)ReleaseDC(w,dc);
    DXGI_SWAP_CHAIN_DESC sd={0};
    sd.BufferDesc.Width=640;sd.BufferDesc.Height=360;sd.BufferDesc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
    sd.BufferDesc.RefreshRate.Numerator=60;sd.BufferDesc.RefreshRate.Denominator=1;
    sd.SampleDesc.Count=1;sd.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;sd.BufferCount=1;sd.OutputWindow=w;sd.Windowed=TRUE;sd.SwapEffect=DXGI_SWAP_EFFECT_DISCARD;
    ID3D11Device *dev=NULL;ID3D11DeviceContext *ctx=NULL;IDXGISwapChain *swap=NULL;D3D_FEATURE_LEVEL requested=D3D_FEATURE_LEVEL_9_3,got=0;
    HRESULT hr=D3D11CreateDeviceAndSwapChain(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,&requested,1,D3D11_SDK_VERSION,&sd,&swap,&dev,&got,&ctx);
    phase("D3D_CREATE_DEVICE",hr,got);
    if(FAILED(hr)||got!=requested) { fprintf(stderr,"PF353_D3D_DEVICE_FAILED hr=%08lx level=%x\n",(unsigned long)hr,(unsigned)got);return 12; }
    ID3D11Texture2D *back=NULL,*staging=NULL;ID3D11RenderTargetView *rtv=NULL;
    hr=IDXGISwapChain_GetBuffer(swap,0,&IID_ID3D11Texture2D,(void **)&back);if(FAILED(hr))return 13;
    hr=ID3D11Device_CreateRenderTargetView(dev,(ID3D11Resource *)back,NULL,&rtv);if(FAILED(hr))return 14;
    D3D11_TEXTURE2D_DESC desc;ID3D11Texture2D_GetDesc(back,&desc);
    if(desc.Format!=DXGI_FORMAT_R8G8B8A8_UNORM||desc.Width!=640||desc.Height!=360)return 15;
    desc.Usage=D3D11_USAGE_STAGING;desc.BindFlags=0;desc.MiscFlags=0;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    hr=ID3D11Device_CreateTexture2D(dev,&desc,NULL,&staging);if(FAILED(hr))return 16;
    int stage=-1,rc=0;ULONGLONG start=GetTickCount64(),after_click=0;
    for(;;) {
        if(!after_click && GetTickCount64()-start>150000ULL)break;
        MSG msg;while(PeekMessageA(&msg,NULL,0,0,PM_REMOVE)) { if(msg.message==WM_QUIT){rc=17;goto done;}TranslateMessage(&msg);DispatchMessageA(&msg); }
        int active=InterlockedCompareExchange(&clicked,0,0)!=0;
        const float green[4]={0,1,0,1},red[4]={1,0,0,1};
        ID3D11DeviceContext_ClearRenderTargetView(ctx,rtv,active?red:green);
        if(stage!=active) {
            ID3D11DeviceContext_CopyResource(ctx,(ID3D11Resource *)staging,(ID3D11Resource *)back);
            D3D11_MAPPED_SUBRESOURCE map={0};
            hr=ID3D11DeviceContext_Map(ctx,(ID3D11Resource *)staging,0,D3D11_MAP_READ,0,&map);
            if(FAILED(hr)){rc=18;goto done;}
            unsigned matched=0;
            for(unsigned y=40;y<160;y+=30)for(unsigned x=40;x<160;x+=30) {
                const uint8_t *p=(const uint8_t *)map.pData+y*map.RowPitch+4*x;
                if(p[0]==(active?255:0)&&p[1]==(active?0:255)&&p[2]==0&&p[3]==255)matched++;
            }
            ID3D11DeviceContext_Unmap(ctx,(ID3D11Resource *)staging,0);
            if(matched!=16){fprintf(stderr,"PF353_D3D_READBACK_FAIL stage=%d matched=%u\n",active,matched);rc=19;goto done;}
            if(!record(active?"pf353-red.txt":"pf353-green.txt",active?"PF353_D3D11_RED_READBACK_16_16\n":"PF353_D3D11_GREEN_READBACK_16_16\n")){rc=20;goto done;}
            if(active) {
                if(!record("pf353-click.txt","PF353_WIN32_LEFT_CLICK_RECEIVED\n")){rc=21;goto done;}
                after_click=GetTickCount64();
            }
            phase("D3D_STAGING_READBACK",active,matched);stage=active;
        }
        hr=IDXGISwapChain_Present(swap,0,0);
        static int last_present=-1;if(last_present!=stage){phase("D3D_PRESENT",stage,hr);last_present=stage;}
        if(FAILED(hr)){rc=22;goto done;}
        if(after_click && GetTickCount64()-after_click>=240000ULL)break;
        Sleep(50);
    }
    if(stage!=1)rc=23;
done:
    ID3D11Texture2D_Release(staging);ID3D11RenderTargetView_Release(rtv);ID3D11Texture2D_Release(back);IDXGISwapChain_Release(swap);ID3D11DeviceContext_Release(ctx);ID3D11Device_Release(dev);DestroyWindow(w);
    phase("D3D_EXIT",rc,stage);fclose(phase_log);
    return rc;
}
