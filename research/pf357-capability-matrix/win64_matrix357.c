/* Synthetic PF357 Win64 Direct3D capability matrix, no game/launcher/auth files. */
#define COBJMACROS
#define main pf355_source_test
#include "../pf355-direct-storage/win64_direct355.c"
#undef main
#include <d3d11.h>
#include <dxgi.h>
static unsigned count_green(const D3D11_MAPPED_SUBRESOURCE *m) {
    unsigned good=0;
    for (unsigned y=0;y<4;y++) {
        const unsigned char *row=(const unsigned char*)m->pData+y*m->RowPitch;
        for(unsigned x=0;x<4;x++) {
            const unsigned char *px=row+x*4;
            if(px[0]==0 && px[1]==255 && px[2]==0 && px[3]==255) good++;
        }
    }
    return good;
}
static void probe(D3D_FEATURE_LEVEL requested) {
    ID3D11Device *d=NULL;
    ID3D11DeviceContext *ctx=NULL;
    ID3D11Texture2D *texture=NULL,*staging=NULL;
    ID3D11RenderTargetView *view=NULL;
    D3D_FEATURE_LEVEL actual=0;
    HRESULT hr=D3D11CreateDevice(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,&requested,1,D3D11_SDK_VERSION,&d,&actual,&ctx);
    printf("PF357_D3D_DEVICE request=0x%04x hr=0x%08lx actual=0x%04x\n",(unsigned)requested,(unsigned long)(uint32_t)hr,(unsigned)actual); fflush(stdout);
    if(FAILED(hr)) goto done;
    if(actual!=requested) { printf("PF357_D3D_READBACK request=0x%04x stage=feature_mismatch count=0\n",(unsigned)requested);goto done; }
    D3D11_TEXTURE2D_DESC spec={0};
    spec.Width=4;spec.Height=4;spec.MipLevels=1;spec.ArraySize=1;
    spec.Format=DXGI_FORMAT_R8G8B8A8_UNORM;spec.SampleDesc.Count=1;
    spec.Usage=D3D11_USAGE_DEFAULT;spec.BindFlags=D3D11_BIND_RENDER_TARGET;
    hr=ID3D11Device_CreateTexture2D(d,&spec,NULL,&texture);
    const char *stage="texture";
    if(FAILED(hr)) goto failure;
    stage="view";hr=ID3D11Device_CreateRenderTargetView(d,(ID3D11Resource*)texture,NULL,&view);
    if(FAILED(hr))goto failure;
    FLOAT green[4]={0.0f,1.0f,0.0f,1.0f};
    ID3D11DeviceContext_ClearRenderTargetView(ctx,view,green);
    spec.Usage=D3D11_USAGE_STAGING;spec.BindFlags=0;spec.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    stage="staging";hr=ID3D11Device_CreateTexture2D(d,&spec,NULL,&staging);
    if(FAILED(hr))goto failure;
    ID3D11DeviceContext_CopyResource(ctx,(ID3D11Resource*)staging,(ID3D11Resource*)texture);
    D3D11_MAPPED_SUBRESOURCE mapped={0};
    stage="map";hr=ID3D11DeviceContext_Map(ctx,(ID3D11Resource*)staging,0,D3D11_MAP_READ,0,&mapped);
    if(FAILED(hr))goto failure;
    unsigned good=count_green(&mapped);
    ID3D11DeviceContext_Unmap(ctx,(ID3D11Resource*)staging,0);
    printf("PF357_D3D_READBACK request=0x%04x stage=readback count=%u\n",(unsigned)requested,good);
    goto done;
failure:
    printf("PF357_D3D_READBACK request=0x%04x stage=%s hr=0x%08lx count=0\n",(unsigned)requested,stage,(unsigned long)(uint32_t)hr);
done:
    if(view)ID3D11RenderTargetView_Release(view);
    if(staging)ID3D11Texture2D_Release(staging);
    if(texture)ID3D11Texture2D_Release(texture);
    if(ctx)ID3D11DeviceContext_Release(ctx);
    if(d)ID3D11Device_Release(d);
    fflush(stdout);
}
int main(void) {
    char output[MAX_PATH]; DWORD n=GetTempPathA(MAX_PATH,output);
    if(!n || n>=MAX_PATH-20)return 21;
    lstrcpyA(output+n,"pf357-matrix.txt");
    if(!freopen(output,"w",stdout))return 22;
    int rc=pf355_source_test();
    if(rc)return rc;
    puts("PF357_D3D_MATRIX_BEGIN");fflush(stdout);
    const D3D_FEATURE_LEVEL requested[]={D3D_FEATURE_LEVEL_11_0,D3D_FEATURE_LEVEL_10_1,D3D_FEATURE_LEVEL_10_0,D3D_FEATURE_LEVEL_9_3};
    for(unsigned i=0;i<sizeof(requested)/sizeof(requested[0]);++i)probe(requested[i]);
    puts("PF357_D3D_MATRIX_COMPLETE");fflush(stdout);
    if(fclose(stdout)!=0)return 23;
    return 0;
}
