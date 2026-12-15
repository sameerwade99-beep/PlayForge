/* Fixed, standalone Win32/D3D11 windowed sample. Windows SDK x64.
   No external files, network, launchers or Android policy changes. */
#define WIN32_LEAN_AND_MEAN
#define COBJMACROS
#include <windows.h>
#include <d3d11.h>
#include <dxgi.h>
#include <stdio.h>
#include <string.h>
static BOOL quit = FALSE;
static UINT clicks = 0, keys = 0;
static LRESULT CALLBACK window_proc(HWND w, UINT m, WPARAM a, LPARAM b) {
    switch(m) {
        case WM_CLOSE: quit=TRUE; return 0;
        case WM_DESTROY: quit=TRUE; PostQuitMessage(0); return 0;
        case WM_LBUTTONDOWN: ++clicks; return 0;
        case WM_KEYDOWN:
            if (a==VK_ESCAPE) quit=TRUE;
            else if (a==VK_SPACE && !(b & (1L<<30))) ++keys;
            return 0;
        case WM_PAINT: { PAINTSTRUCT ps; BeginPaint(w,&ps); EndPaint(w,&ps); return 0; }
    }
    return DefWindowProcW(w,m,a,b);
}
int main(int argc, char **argv) {
    HRESULT hr=E_FAIL;
    const char *stage="WINDOW";
    int result=1;
    UINT presented=0, occluded=0, attempts=0, input_presents=0;
    BOOL control=argc==2 && strcmp(argv[1],"--warp")==0;
    HWND w=NULL;
    IDXGISwapChain *swap=NULL;
    ID3D11Device *dev=NULL;
    ID3D11DeviceContext *ctx=NULL;
    ID3D11Texture2D *back=NULL;
    ID3D11RenderTargetView *view=NULL;
    D3D_FEATURE_LEVEL requested=D3D_FEATURE_LEVEL_9_3, actual=0;
    WNDCLASSW wc={0};
    DXGI_SWAP_CHAIN_DESC desc={0};
    const DWORD style=WS_CAPTION|WS_SYSMENU|WS_MINIMIZEBOX;
    RECT rect={0,0,640,480};
    MSG msg;
    ULONGLONG start=0;
    wc.lpfnWndProc=window_proc;
    wc.hInstance=GetModuleHandleW(NULL);
    wc.lpszClassName=L"PlayForgeWindow282";
    wc.hCursor=LoadCursorW(NULL,IDC_ARROW);
    if(argc>2 || (argc==2 && !control)) return 2;
    if(!RegisterClassW(&wc) || !AdjustWindowRect(&rect,style,FALSE)) goto done;
    w=CreateWindowW(wc.lpszClassName,L"PlayForge 282 - Click or Space changes color",
      style,CW_USEDEFAULT,CW_USEDEFAULT,rect.right-rect.left,rect.bottom-rect.top,
      NULL,NULL,wc.hInstance,NULL);
    if(!w) goto done;
    desc.BufferDesc.Width=640; desc.BufferDesc.Height=480;
    desc.BufferDesc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
    desc.SampleDesc.Count=1;
    desc.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;
    desc.BufferCount=1; desc.OutputWindow=w; desc.Windowed=TRUE;
    desc.SwapEffect=DXGI_SWAP_EFFECT_DISCARD;
    stage="DEVICE_SWAPCHAIN";
    hr=D3D11CreateDeviceAndSwapChain(NULL,control?D3D_DRIVER_TYPE_WARP:D3D_DRIVER_TYPE_HARDWARE,
       NULL,0,&requested,1,D3D11_SDK_VERSION,&desc,&swap,&dev,&actual,&ctx);
    if(FAILED(hr)) goto done;
    if(actual!=requested || !swap || !dev || !ctx) { hr=E_FAIL; goto done; }
    stage="BACKBUFFER";
    hr=IDXGISwapChain_GetBuffer(swap,0,&IID_ID3D11Texture2D,(void**)&back);
    if(FAILED(hr)) goto done;
    stage="RTV";
    hr=ID3D11Device_CreateRenderTargetView(dev,(ID3D11Resource*)back,NULL,&view);
    if(FAILED(hr)) goto done;
    ShowWindow(w,SW_SHOW);
    UpdateWindow(w);
    printf("PF282_WINDOW_READY width=640 height=480 level=9_3 driver_request=%s\n",control?"WARP":"HARDWARE");
    fflush(stdout);
    start=GetTickCount64();
    stage="PRESENT";
    while(!quit && attempts<1200 && GetTickCount64()-start<20000) {
        while(PeekMessageW(&msg,NULL,0,0,PM_REMOVE)) {
            if(msg.message==WM_QUIT) quit=TRUE;
            TranslateMessage(&msg); DispatchMessageW(&msg);
            if(quit) break;
        }
        if(quit) break;
        const BOOL changed=((clicks+keys)&1)!=0;
        FLOAT color[4]={changed?1.0f:0.0f,changed?0.0f:1.0f,0.0f,1.0f};
        ID3D11DeviceContext_ClearRenderTargetView(ctx,view,color);
        hr=IDXGISwapChain_Present(swap,0,0);
        ++attempts;
        if(hr==S_OK) { ++presented; if(changed) ++input_presents; }
        else if(hr==DXGI_STATUS_OCCLUDED) ++occluded;
        else goto done;
        if(presented>=120 && input_presents>0) break;
        Sleep(16);
    }
    printf("PF282_PRESENT_REPORT attempts=%u successful=%u occluded=%u clicks=%u keys=%u changed_color_presents=%u elapsed_ms=%llu\n",
      attempts,presented,occluded,clicks,keys,input_presents,(unsigned long long)(GetTickCount64()-start));
    if(presented>=120 && input_presents>0) {
        puts("PF282_WINDOW_API_OK"); result=0;
    } else { stage="INCOMPLETE_OR_NO_INPUT"; hr=E_FAIL; }
done:
    if(result) printf("PF282_INCOMPLETE stage=%s hr=0x%08lx\n",stage,(unsigned long)hr);
    if(ctx) ID3D11DeviceContext_ClearState(ctx);
    if(view) ID3D11RenderTargetView_Release(view);
    if(back) ID3D11Texture2D_Release(back);
    if(swap) IDXGISwapChain_Release(swap);
    if(ctx) ID3D11DeviceContext_Release(ctx);
    if(dev) ID3D11Device_Release(dev);
    if(w) DestroyWindow(w);
    return result;
}
