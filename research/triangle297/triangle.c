#include <intrin.h>
#define COBJMACROS
#include <windows.h>
#include <d3d11.h>
#include "vs.h"
#include "ps.h"

int _fltused;
static void logline(const char *s) {
    DWORD n = 0, written;
    while (s[n]) ++n;
    WriteFile(GetStdHandle(STD_ERROR_HANDLE), s, n, &written, NULL);
}
static void failure(const char *stage, HRESULT hr) {
    char text[] = " HRESULT=0x00000000\r\n";
    for (int i=0; i<8; ++i) text[11+i] = "0123456789abcdef"[((UINT)hr >> (28-4*i)) & 15];
    logline(stage);
    logline(text);
    ExitProcess(1);
}
#define CHECK(stage, call) do { HRESULT h_ = (call); if (FAILED(h_)) failure("PF272_FAILED=" stage, h_); } while (0)

// Integer pixel offsets preserve the original coverage mask.
#define TRI(x) { -0.8f+(x)/32.0f,-0.8f,0,1 }, { (x)/32.0f,0.8f,0,1 }, { 0.8f+(x)/32.0f,-0.8f,0,1 }
static const float vertices[][4] = {
    TRI(0), TRI(3), TRI(6), TRI(4), TRI(1), TRI(-2), TRI(-5), TRI(-3)
};
static void duration(const char *label, ULONGLONG micros) {
    char text[24];
    int i=23;
    text[i]=0;
    do { text[--i]=(char)('0'+micros%10); micros/=10; } while(micros);
    logline(label);
    logline(text+i);
    logline("\r\n");
}
static const D3D11_BUFFER_DESC bd = {sizeof(vertices), D3D11_USAGE_IMMUTABLE, D3D11_BIND_VERTEX_BUFFER,0,0,0};
static const D3D11_SUBRESOURCE_DATA data = {vertices,0,0};
static const D3D11_INPUT_ELEMENT_DESC element = {"POSITION",0,DXGI_FORMAT_R32G32B32A32_FLOAT,0,0,D3D11_INPUT_PER_VERTEX_DATA,0};
static const D3D11_VIEWPORT viewport = {0,0,64,64,0,1};
static const FLOAT blue[] = {0,0,1,1};
static D3D11_TEXTURE2D_DESC td = {64,64,1,1,DXGI_FORMAT_R8G8B8A8_UNORM,{1,0},D3D11_USAGE_DEFAULT,D3D11_BIND_RENDER_TARGET,0,0};
static D3D11_RASTERIZER_DESC raster;
void mainCRTStartup(void) {
    ID3D11Device *dev;
    ID3D11DeviceContext *ctx;
    D3D_FEATURE_LEVEL wanted = D3D_FEATURE_LEVEL_9_3, got;
#ifdef CONTROL
    const D3D_DRIVER_TYPE driver = D3D_DRIVER_TYPE_WARP;
#else
    const D3D_DRIVER_TYPE driver = D3D_DRIVER_TYPE_HARDWARE;
#endif
    CHECK("DEVICE",D3D11CreateDevice(NULL,driver,NULL,0,&wanted,1,D3D11_SDK_VERSION,&dev,&got,&ctx));
    if (got != wanted) failure("PF272_FAILED=LEVEL",E_FAIL);
    logline("PF272_DEVICE_FL93_OK\r\n");
    ID3D11VertexShader *vs;
    ID3D11PixelShader *ps;
    ID3D11InputLayout *layout;
    ID3D11Buffer *buffer;
    CHECK("VS",ID3D11Device_CreateVertexShader(dev,vsCode,sizeof(vsCode),NULL,&vs));
    CHECK("PS",ID3D11Device_CreatePixelShader(dev,psCode,sizeof(psCode),NULL,&ps));
    CHECK("LAYOUT",ID3D11Device_CreateInputLayout(dev,&element,1,vsCode,sizeof(vsCode),&layout));
    CHECK("BUFFER",ID3D11Device_CreateBuffer(dev,&bd,&data,&buffer));
    logline("PF272_SHADERS_OK\r\n");
    ID3D11Texture2D *target,*stage[2];
    ID3D11RenderTargetView *view;
    CHECK("TARGET",ID3D11Device_CreateTexture2D(dev,&td,NULL,&target));
    CHECK("VIEW",ID3D11Device_CreateRenderTargetView(dev,(ID3D11Resource*)target,NULL,&view));
    td.Height = 128; // Two independent draws per readback.
    td.Usage = D3D11_USAGE_STAGING;
    td.BindFlags = 0;
    td.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    CHECK("STAGING",ID3D11Device_CreateTexture2D(dev,&td,NULL,&stage[0]));
    CHECK("STAGING2",ID3D11Device_CreateTexture2D(dev,&td,NULL,&stage[1]));
    raster.FillMode=D3D11_FILL_SOLID;
    raster.CullMode=D3D11_CULL_NONE;
    raster.DepthClipEnable=TRUE;
    ID3D11RasterizerState *rs;
    CHECK("RASTER",ID3D11Device_CreateRasterizerState(dev,&raster,&rs));
    UINT stride=sizeof(vertices[0]),offset=0;

    ID3D11DeviceContext_OMSetRenderTargets(ctx,1,&view,NULL);
    ID3D11DeviceContext_RSSetViewports(ctx,1,&viewport);
    ID3D11DeviceContext_RSSetState(ctx,rs);
    ID3D11DeviceContext_IASetInputLayout(ctx,layout);
    ID3D11DeviceContext_IASetVertexBuffers(ctx,0,1,&buffer,&stride,&offset);
    ID3D11DeviceContext_IASetPrimitiveTopology(ctx,D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    ID3D11DeviceContext_VSSetShader(ctx,vs,NULL,0);
    ID3D11DeviceContext_PSSetShader(ctx,ps,NULL,0);
    LARGE_INTEGER start,drawn,end,freq;
    static BYTE rgba[32768];
    ULONGLONG encode=0,pack=0,unmap=0,draw=0,copy=0,read=0,write=0;
    if (!QueryPerformanceFrequency(&freq) || freq.QuadPart<=0) failure("PF272_FAILED=CLOCK",E_FAIL);
    LARGE_INTEGER epoch={0};
    ULONGLONG paced=0;
    // Submit one pair ahead and drain pair 31 on the final pass.
    for (UINT pair=0; pair<=32; ++pair) {
        // Pace the producer from the first output, without accumulating sleep drift.
        if (pair>1) {
            QueryPerformanceCounter(&start);
            // Advance the schedule once by 8 ms. Keep the subsequent 40 ms cadence.
            LONGLONG deadline=epoch.QuadPart+((pair-1)*40LL-8LL)*freq.QuadPart/1000;
            LONGLONG left=deadline-start.QuadPart;
            if (left>0) {
                LONGLONG ms=left*1000/freq.QuadPart;
                if (ms>0 && ms<=40) Sleep((DWORD)ms);
            }
            QueryPerformanceCounter(&end);
            paced += end.QuadPart-start.QuadPart;
        }
        if (pair<32) for (UINT slot=0; slot<2; ++slot) {
            UINT frame=pair*2+slot;
            QueryPerformanceCounter(&start);
            ID3D11DeviceContext_ClearRenderTargetView(ctx,view,blue);
            ID3D11DeviceContext_Draw(ctx,3,(frame % 8) * 3);
            QueryPerformanceCounter(&drawn);
            ID3D11DeviceContext_CopySubresourceRegion(ctx,(ID3D11Resource*)stage[pair%2],0,0,slot*64,0,(ID3D11Resource*)target,0,NULL);
            QueryPerformanceCounter(&end);
            draw += drawn.QuadPart-start.QuadPart;
            copy += end.QuadPart-drawn.QuadPart;
        }
        if (!pair) continue;
        ID3D11Resource *previous=(ID3D11Resource*)stage[(pair-1)%2];
        D3D11_MAPPED_SUBRESOURCE map;
        QueryPerformanceCounter(&start);
        CHECK("MAP",ID3D11DeviceContext_Map(ctx,previous,0,D3D11_MAP_READ,0,&map));
        QueryPerformanceCounter(&end);
        read += end.QuadPart-start.QuadPart;
        QueryPerformanceCounter(&start);
        if (!map.pData || map.RowPitch<256) failure("PF272_FAILED=PITCH",E_FAIL);
        if (map.RowPitch == 256) {
            __movsb(rgba,(const BYTE*)map.pData,sizeof(rgba));
        } else {
            for (UINT y=0; y<128; ++y)
                __movsb(rgba+y*256,(const BYTE*)map.pData+(SIZE_T)y*map.RowPitch,256);
        }
        QueryPerformanceCounter(&end);
        pack += end.QuadPart-start.QuadPart;
        QueryPerformanceCounter(&start);
        ID3D11DeviceContext_Unmap(ctx,previous,0);
        QueryPerformanceCounter(&end);
        unmap += end.QuadPart-start.QuadPart;
        static BYTE bits[4096];
        QueryPerformanceCounter(&start);
        for (UINT i=0; i<sizeof(bits); ++i) {
            UINT v=0;
            for (UINT k=0; k<8; ++k) {
                BYTE channel=rgba[i*8+k];
                if (channel!=0 && channel!=255) failure("PF272_FAILED=CHANNEL",E_FAIL);
                v |= (channel & 1u)<<k;
            }
            bits[i]=(BYTE)v;
        }
        QueryPerformanceCounter(&end);
        encode += end.QuadPart-start.QuadPart;
        // Keep the original pair epoch. Space the two complete frame writes.
        const DWORD bytes = sizeof(bits)/2;
        for (UINT slot=0; slot<2; ++slot) {
            DWORD written=0;
            QueryPerformanceCounter(&start);
            if (!WriteFile(GetStdHandle(STD_OUTPUT_HANDLE),bits+slot*bytes,bytes,&written,NULL) || written!=bytes)
                failure("PF272_FAILED=WRITE",E_FAIL);
            QueryPerformanceCounter(&end);
            if (pair==1 && !slot) epoch=end;
            write += end.QuadPart-start.QuadPart;
            if (!slot) {
                start=end;
                Sleep(12);
                QueryPerformanceCounter(&end);
                paced += end.QuadPart-start.QuadPart;
            }
        }
    }
    duration("PF272_DRAW_MAP_US=",(draw+copy+read)*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_DRAW_US=",draw*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_COPY_US=",copy*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_MAP_US=",read*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_PACK_US=",pack*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_UNMAP_US=",unmap*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_ENCODE_US=",encode*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_PACE_US=",paced*1000000ull/(ULONGLONG)freq.QuadPart);
    duration("PF272_WRITE_US=",write*1000000ull/(ULONGLONG)freq.QuadPart);
    ID3D11DeviceContext_ClearState(ctx);
    ID3D11RasterizerState_Release(rs);
    ID3D11Texture2D_Release(stage[0]);
    ID3D11Texture2D_Release(stage[1]);
    ID3D11RenderTargetView_Release(view);
    ID3D11Texture2D_Release(target);
    ID3D11Buffer_Release(buffer);
    ID3D11InputLayout_Release(layout);
    ID3D11PixelShader_Release(ps);
    ID3D11VertexShader_Release(vs);
    ID3D11DeviceContext_Release(ctx);
    ID3D11Device_Release(dev);
    logline("PF272_DRAW_READBACK_OK\r\n");
    ExitProcess(0);
}
