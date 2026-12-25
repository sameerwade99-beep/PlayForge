/* PF357 standalone synthetic Win64 Direct3D probe. No game files, network, or writes. */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <d3d11.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef struct {
    unsigned requested,actual,green;
    uint32_t create_hr,read_hr;
    char stage;
} Result;
static unsigned green_count(const D3D11_MAPPED_SUBRESOURCE *m) {
    unsigned good=0;
    for(unsigned y=0;y<4;y++) {
        const unsigned char *row=(const unsigned char*)m->pData+y*m->RowPitch;
        for(unsigned x=0;x<4;x++) {
            const unsigned char *px=row+x*4;
            if(px[0]==0 && px[1]==255 && px[2]==0 && px[3]==255)good++;
        }
    }
    return good;
}
static Result probe(D3D_FEATURE_LEVEL request) {
    Result result={0};result.requested=request;result.stage='C';
    ID3D11Device *device=NULL;ID3D11DeviceContext *context=NULL;
    ID3D11Texture2D *target=NULL,*staging=NULL;ID3D11RenderTargetView *view=NULL;
    D3D_FEATURE_LEVEL actual=0;
    HRESULT hr=D3D11CreateDevice(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,&request,1,D3D11_SDK_VERSION,&device,&actual,&context);
    result.create_hr=(uint32_t)hr;result.actual=actual;
    if(FAILED(hr))goto done;
    if(actual!=request){result.stage='F';goto done;}
    D3D11_TEXTURE2D_DESC spec={0};spec.Width=4;spec.Height=4;spec.MipLevels=1;spec.ArraySize=1;
    spec.Format=DXGI_FORMAT_R8G8B8A8_UNORM;spec.SampleDesc.Count=1;
    spec.Usage=D3D11_USAGE_DEFAULT;spec.BindFlags=D3D11_BIND_RENDER_TARGET;
    result.stage='T';hr=ID3D11Device_CreateTexture2D(device,&spec,NULL,&target);result.read_hr=(uint32_t)hr;
    if(FAILED(hr))goto done;
    result.stage='V';hr=ID3D11Device_CreateRenderTargetView(device,(ID3D11Resource*)target,NULL,&view);result.read_hr=(uint32_t)hr;
    if(FAILED(hr))goto done;
    FLOAT green[4]={0,1,0,1};ID3D11DeviceContext_ClearRenderTargetView(context,view,green);
    spec.Usage=D3D11_USAGE_STAGING;spec.BindFlags=0;spec.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    result.stage='S';hr=ID3D11Device_CreateTexture2D(device,&spec,NULL,&staging);result.read_hr=(uint32_t)hr;
    if(FAILED(hr))goto done;
    ID3D11DeviceContext_CopyResource(context,(ID3D11Resource*)staging,(ID3D11Resource*)target);
    D3D11_MAPPED_SUBRESOURCE mapped={0};
    result.stage='M';hr=ID3D11DeviceContext_Map(context,(ID3D11Resource*)staging,0,D3D11_MAP_READ,0,&mapped);result.read_hr=(uint32_t)hr;
    if(FAILED(hr))goto done;
    result.green=green_count(&mapped);result.stage='R';
    ID3D11DeviceContext_Unmap(context,(ID3D11Resource*)staging,0);
done:
    if(view)ID3D11RenderTargetView_Release(view);
    if(staging)ID3D11Texture2D_Release(staging);
    if(target)ID3D11Texture2D_Release(target);
    if(context)ID3D11DeviceContext_Release(context);
    if(device)ID3D11Device_Release(device);
    return result;
}
static const char title[]="PF357 Direct3D probe";
static BOOL CALLBACK close_own_dialog(HWND hwnd,LPARAM ignored) {
    (void)ignored;
    DWORD pid=0;char name[64]={0};
    GetWindowThreadProcessId(hwnd,&pid);
    if(pid==GetCurrentProcessId() && GetWindowTextA(hwnd,name,sizeof name)>0 && strcmp(name,title)==0)
        PostMessageA(hwnd,WM_CLOSE,0,0);
    return TRUE;
}
static DWORD WINAPI dismiss(LPVOID ignored) {
    (void)ignored;
    Sleep(10000);
    for(unsigned i=0;i<5;i++){EnumWindows(close_own_dialog,0);Sleep(1000);}
    return 0;
}
int main(void) {
    char text[256]="PF357_D3D_DIALOG";size_t offset=strlen(text);
    const D3D_FEATURE_LEVEL levels[]={D3D_FEATURE_LEVEL_11_0,D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_10_0,D3D_FEATURE_LEVEL_9_3};
    for(unsigned i=0;i<sizeof(levels)/sizeof(levels[0]);i++){
        Result r=probe(levels[i]);
        int n=snprintf(text+offset,sizeof(text)-offset," %04x:%08lx/%04x/%c/%08lx/%02u",r.requested,(unsigned long)r.create_hr,r.actual,r.stage,(unsigned long)r.read_hr,r.green);
        if(n<0 || (size_t)n>=sizeof(text)-offset)return 2;
        offset+=(size_t)n;
    }
    puts(text);fflush(stdout);
    HANDLE thread=CreateThread(NULL,0,dismiss,NULL,0,NULL);if(!thread)return 3;
    int shown=MessageBoxA(NULL,text,title,MB_OK|MB_ICONINFORMATION);
    CloseHandle(thread);
    return shown ? 0 : 4;
}
