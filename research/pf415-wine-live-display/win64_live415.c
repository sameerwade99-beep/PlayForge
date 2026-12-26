/* Win64 console fixture: actual Wine PE load and data reads from a read-only FUSE tree. */
#define WIN32_LEAN_AND_MEAN
#define COBJMACROS
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <d3d11.h>
#include <dxgi.h>
static int gui(void);
int main(void){
    puts("PF415_WIN64_ENTRY");fflush(stdout);
    WCHAR exe[MAX_PATH],path[MAX_PATH];
    DWORD n=GetModuleFileNameW(NULL,exe,MAX_PATH);
    if(!n||n>=MAX_PATH)return 2;
    while(n&&exe[n-1]!=L'\\'&&exe[n-1]!=L'/')n--;
    if(n+15>=MAX_PATH)return 2;
    for(DWORD i=0;i<n;i++)path[i]=exe[i];
    lstrcpyW(path+n,L"data\\large.rpf");
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(file==INVALID_HANDLE_VALUE){printf("PF355_WINE_OPEN_FAILED error=%lu\n",(unsigned long)GetLastError());return 3;}
    LARGE_INTEGER bytes,offset; if(!GetFileSizeEx(file,&bytes)||bytes.QuadPart!=2097152+777)return 4;
    offset.QuadPart=1048576-99;
    if(!SetFilePointerEx(file,offset,NULL,FILE_BEGIN))return 5;
    unsigned char data[400];DWORD got=0;
    if(!ReadFile(file,data,sizeof data,&got,NULL)||got!=sizeof data)return 6;
    for(unsigned i=0;i<sizeof data;i++)if(data[i]!=(unsigned char)((offset.QuadPart+i)*19))return 7;
    puts("PF355_WIN64_SOURCE_RANDOM_READ_OK");
    HANDLE section=CreateFileMappingW(file,NULL,PAGE_READONLY,0,0,NULL);
    if(!section){printf("PF355_WIN64_MAPPING_UNAVAILABLE error=%lu\n",(unsigned long)GetLastError());return 8;}
    const unsigned char *view=MapViewOfFile(section,FILE_MAP_READ,0,0,2097152+777);
    if(!view){printf("PF355_WIN64_MMAP_UNAVAILABLE error=%lu\n",(unsigned long)GetLastError());return 9;}
    for(unsigned i=0;i<400;i++)if(view[offset.QuadPart+i]!=data[i])return 10;
    if(view[2097152+776]!=(unsigned char)((2097152+776)*19ULL))return 11;
    UnmapViewOfFile(view);CloseHandle(section);CloseHandle(file);
    puts("PF355_WIN64_SOURCE_MAPPING_READ_OK");
    HANDLE denied=CreateFileW(path,GENERIC_WRITE,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(denied!=INVALID_HANDLE_VALUE){CloseHandle(denied);return 12;}
    puts("PF355_WIN64_SOURCE_WRITE_REJECTED");
    puts("PF355_WIN64_DIRECT_SOURCE_EXEC_OK");fflush(stdout);return gui();
}

/* Synthetic Windows app. Real D3D11 clear/copy/present; no file or Internet use. */
static int clicked;
static ULONGLONG click_ms;
static LRESULT CALLBACK wndproc(HWND win,UINT msg,WPARAM w,LPARAM l){
    if(msg==WM_LBUTTONDOWN&&!clicked){
        clicked=1;click_ms=GetTickCount64();puts("PF415_WIN64_REAL_LEFT_CLICK");fflush(stdout);return 0;
    }
    if(msg==WM_CLOSE){DestroyWindow(win);return 0;}
    if(msg==WM_DESTROY){PostQuitMessage(0);return 0;}
    return DefWindowProcW(win,msg,w,l);
}
static int gui(void){
    HINSTANCE instance=GetModuleHandleW(NULL);
    WNDCLASSW wc={0};wc.lpfnWndProc=wndproc;wc.hInstance=instance;wc.lpszClassName=L"PF415Window";wc.hCursor=LoadCursor(NULL,IDC_ARROW);
    int metric_w=GetSystemMetrics(SM_CXSCREEN),metric_h=GetSystemMetrics(SM_CYSCREEN);
    printf("PF415_GUI_METRICS width=%d height=%d\n",metric_w,metric_h);fflush(stdout);
    ATOM cls=RegisterClassW(&wc);
    if(!cls||metric_w!=1280||metric_h!=720){printf("PF415_GUI_STAGE_FAIL stage=register_or_metrics code=%lu\n",(unsigned long)GetLastError());fflush(stdout);return 20;}
    HWND win=CreateWindowExW(WS_EX_TOPMOST,wc.lpszClassName,L"PF415 genuine Windows D3D11",WS_POPUP|WS_VISIBLE,0,0,1280,720,NULL,NULL,instance,NULL);
    if(!win){printf("PF415_GUI_STAGE_FAIL stage=window code=%lu\n",(unsigned long)GetLastError());fflush(stdout);return 21;}
    puts("PF415_GUI_WINDOW_CREATED");fflush(stdout);
    ShowWindow(win,SW_SHOW);UpdateWindow(win);SetForegroundWindow(win);
    DXGI_SWAP_CHAIN_DESC sd={0};sd.BufferDesc.Width=1280;sd.BufferDesc.Height=720;sd.BufferDesc.Format=DXGI_FORMAT_R8G8B8A8_UNORM;
    sd.SampleDesc.Count=1;sd.BufferUsage=DXGI_USAGE_RENDER_TARGET_OUTPUT;sd.BufferCount=1;sd.OutputWindow=win;sd.Windowed=TRUE;sd.SwapEffect=DXGI_SWAP_EFFECT_DISCARD;
    ID3D11Device*device=NULL;ID3D11DeviceContext*ctx=NULL;IDXGISwapChain*swap=NULL;D3D_FEATURE_LEVEL actual=0,wanted=D3D_FEATURE_LEVEL_11_0;
    HRESULT hr=D3D11CreateDeviceAndSwapChain(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,&wanted,1,D3D11_SDK_VERSION,&sd,&swap,&device,&actual,&ctx);
    printf("PF415_GUI_DEVICE hr=%08lx fl=%04x\n",(unsigned long)hr,(unsigned)actual);fflush(stdout);
    if(FAILED(hr)||actual!=D3D_FEATURE_LEVEL_11_0)return 22;
    ID3D11Texture2D *back=NULL,*accent=NULL;ID3D11RenderTargetView*rt=NULL;
    hr=IDXGISwapChain_GetBuffer(swap,0,&IID_ID3D11Texture2D,(void**)&back);printf("PF415_GUI_STAGE stage=buffer hr=%08lx\n",(unsigned long)hr);fflush(stdout);if(FAILED(hr))return 23;
    hr=ID3D11Device_CreateRenderTargetView(device,(ID3D11Resource*)back,NULL,&rt);printf("PF415_GUI_STAGE stage=rtv hr=%08lx\n",(unsigned long)hr);fflush(stdout);if(FAILED(hr))return 24;
    D3D11_TEXTURE2D_DESC td={0};td.Width=64;td.Height=64;td.MipLevels=1;td.ArraySize=1;td.Format=DXGI_FORMAT_R8G8B8A8_UNORM;td.SampleDesc.Count=1;td.Usage=D3D11_USAGE_IMMUTABLE;td.BindFlags=D3D11_BIND_SHADER_RESOURCE;
    uint32_t pixels[64*64];for(unsigned i=0;i<64*64;i++)pixels[i]=0xff1a33e6U;
    D3D11_SUBRESOURCE_DATA initial={0};initial.pSysMem=pixels;initial.SysMemPitch=64*4;
    hr=ID3D11Device_CreateTexture2D(device,&td,&initial,&accent);printf("PF415_GUI_STAGE stage=texture hr=%08lx\n",(unsigned long)hr);fflush(stdout);if(FAILED(hr))return 25;
    ULONGLONG start=GetTickCount64();unsigned frames=0;
    while(GetTickCount64()-start<180000ULL){
        MSG m;while(PeekMessageW(&m,NULL,0,0,PM_REMOVE)){if(m.message==WM_QUIT){puts("PF415_GUI_STAGE_FAIL stage=wm_quit code=26");fflush(stdout);return 26;}TranslateMessage(&m);DispatchMessageW(&m);}
        const FLOAT blue[4]={0.1f,0.2f,0.8f,1.0f},green[4]={0.0f,0.75f,0.1f,1.0f};
        ID3D11DeviceContext_ClearRenderTargetView(ctx,rt,clicked?green:blue);
        ID3D11DeviceContext_CopySubresourceRegion(ctx,(ID3D11Resource*)back,0,64+(frames%8)*64,96,0,(ID3D11Resource*)accent,0,NULL);
        hr=IDXGISwapChain_Present(swap,0,0);if(FAILED(hr)){printf("PF415_GUI_STAGE stage=present hr=%08lx\n",(unsigned long)hr);fflush(stdout);return 27;}
        if(!frames){puts("PF415_WIN64_D3D11_GUI_READY fl=b000");fflush(stdout);}
        frames++;
        if(clicked&&GetTickCount64()-click_ms>=15000ULL)break;
        Sleep(200);
    }
    ID3D11Texture2D_Release(accent);ID3D11RenderTargetView_Release(rt);ID3D11Texture2D_Release(back);IDXGISwapChain_Release(swap);ID3D11DeviceContext_Release(ctx);ID3D11Device_Release(device);
    DestroyWindow(win);
    if(!clicked){puts("PF415_GUI_STAGE_FAIL stage=click_timeout code=28");fflush(stdout);return 28;}
    printf("PF415_WIN64_GUI_EXIT_OK present_count=%u\n",frames);fflush(stdout);return 0;
}
