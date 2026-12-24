/* PF353 visible Windows D3D11 9_3 app, separate imported fixture (not a game certification).
 * No network, no user data; actual hardware-type device, swapchain Present, staging readback
 * and Win32 left-click owned marker. All output is inside its disposable imported copy. */
#define COBJMACROS
#include <windows.h>
#include <d3d11.h>
#include <dxgi.h>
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
int WINAPI WinMain(HINSTANCE instance,HINSTANCE old,LPSTR cmd,int show) {
    (void)old;(void)cmd;(void)show;
    WNDCLASSA wc={0};wc.lpfnWndProc=wndproc;wc.hInstance=instance;wc.lpszClassName="PlayForgePF353D3D";wc.hCursor=LoadCursor(NULL,IDC_ARROW);
    if(!RegisterClassA(&wc)) return 10;
    RECT r={0,0,640,360};AdjustWindowRect(&r,WS_OVERLAPPEDWINDOW,FALSE);
    HWND w=CreateWindowA(wc.lpszClassName,"PlayForge PF353 Direct3D interactive fixture",WS_OVERLAPPEDWINDOW|WS_VISIBLE,80,80,r.right-r.left,r.bottom-r.top,NULL,NULL,instance,NULL);
    if(!w) return 11;
    ShowWindow(w,SW_SHOWNORMAL);UpdateWindow(w);
    DXGI_SWAP_CHAIN_DESC sd={0};
    sd.BufferDesc.Width=640;sd.BufferDesc.Height=360;sd.BufferDesc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
    sd.BufferDesc.RefreshRate.Numerator=60;sd.BufferDesc.RefreshRate.Denominator=1;
    sd.SampleDesc.Count=1;sd.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;sd.BufferCount=1;sd.OutputWindow=w;sd.Windowed=TRUE;sd.SwapEffect=DXGI_SWAP_EFFECT_DISCARD;
    ID3D11Device *dev=NULL;ID3D11DeviceContext *ctx=NULL;IDXGISwapChain *swap=NULL;D3D_FEATURE_LEVEL requested=D3D_FEATURE_LEVEL_9_3,got=0;
    HRESULT hr=D3D11CreateDeviceAndSwapChain(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,&requested,1,D3D11_SDK_VERSION,&sd,&swap,&dev,&got,&ctx);
    if(FAILED(hr)||got!=requested) { fprintf(stderr,"PF353_D3D_DEVICE_FAILED hr=%08lx level=%x\n",(unsigned long)hr,(unsigned)got);return 12; }
    ID3D11Texture2D *back=NULL,*staging=NULL;ID3D11RenderTargetView *rtv=NULL;
    hr=IDXGISwapChain_GetBuffer(swap,0,&IID_ID3D11Texture2D,(void **)&back);if(FAILED(hr))return 13;
    hr=ID3D11Device_CreateRenderTargetView(dev,(ID3D11Resource *)back,NULL,&rtv);if(FAILED(hr))return 14;
    D3D11_TEXTURE2D_DESC desc;ID3D11Texture2D_GetDesc(back,&desc);
    if(desc.Format!=DXGI_FORMAT_R8G8B8A8_UNORM||desc.Width!=640||desc.Height!=360)return 15;
    desc.Usage=D3D11_USAGE_STAGING;desc.BindFlags=0;desc.MiscFlags=0;desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    hr=ID3D11Device_CreateTexture2D(dev,&desc,NULL,&staging);if(FAILED(hr))return 16;
    int stage=-1,rc=0;ULONGLONG start=GetTickCount64(),after_click=0;
    while(GetTickCount64()-start<1200000ULL) {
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
            stage=active;
        }
        hr=IDXGISwapChain_Present(swap,0,0);
        if(FAILED(hr)){rc=22;goto done;}
        if(after_click && GetTickCount64()-after_click>=240000ULL)break;
        Sleep(50);
    }
    if(stage!=1)rc=23;
done:
    ID3D11Texture2D_Release(staging);ID3D11RenderTargetView_Release(rtv);ID3D11Texture2D_Release(back);IDXGISwapChain_Release(swap);ID3D11DeviceContext_Release(ctx);ID3D11Device_Release(dev);DestroyWindow(w);
    return rc;
}
