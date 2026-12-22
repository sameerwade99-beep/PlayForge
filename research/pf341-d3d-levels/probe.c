#define COBJMACROS
#include <windows.h>
#include <d3d11.h>
#include <d3dcompiler.h>
#include <dxgi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(call) do { HRESULT hr_ = (call); if (FAILED(hr_)) { \
    printf("PF341_STAGE_FAILED %s HRESULT=0x%08lx\n", #call, (unsigned long)hr_); \
    return 2; } } while (0)

static int save_blob(const char *filename, ID3DBlob *blob)
{
    size_t length = blob->lpVtbl->GetBufferSize(blob);
    if (!length || length > 1024*1024) return 5;
    FILE *f = fopen(filename, "wb");
    if (!f) return 5;
    size_t written = fwrite(blob->lpVtbl->GetBufferPointer(blob), 1, length, f);
    int close_status = fclose(f);
    return written == length && close_status == 0 ? 0 : 5;
}

static int readback(ID3D11Device *device, ID3D11DeviceContext *ctx, ID3D11Texture2D *target,
                    const char *filename, const char *marker)
{
    D3D11_TEXTURE2D_DESC td;
    ID3D11Texture2D *staging = NULL;
    ID3D11Texture2D_GetDesc(target, &td);
    td.Usage = D3D11_USAGE_STAGING; td.BindFlags = 0; td.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    CHECK(ID3D11Device_CreateTexture2D(device, &td, NULL, &staging));
    ID3D11DeviceContext_CopyResource(ctx, (ID3D11Resource *)staging, (ID3D11Resource *)target);
    D3D11_MAPPED_SUBRESOURCE map = {0};
    CHECK(ID3D11DeviceContext_Map(ctx, (ID3D11Resource *)staging, 0, D3D11_MAP_READ, 0, &map));
    if (map.RowPitch < 64*4) return 4;
    unsigned char pixels[64*64*4];
    for (unsigned y=0; y<64; ++y)
        memcpy(pixels+y*64*4, (const unsigned char *)map.pData+y*map.RowPitch, 64*4);
    ID3D11DeviceContext_Unmap(ctx, (ID3D11Resource *)staging, 0);
    FILE *f = fopen(filename, "wb");
    if (!f) return 5;
    size_t written = fwrite(pixels, 1, sizeof(pixels), f);
    int close_status = fclose(f);
    if (written != sizeof(pixels) || close_status != 0) return 5;
    printf("%s bytes=%u\n", marker, (unsigned)written);
    ID3D11Texture2D_Release(staging);
    return 0;
}

static size_t load_fixed(const char *filename, unsigned char *data, size_t capacity)
{
    FILE *file = fopen(filename, "rb");
    if (!file) return 0;
    size_t size = fread(data, 1, capacity, file);
    int valid = size && feof(file) && !ferror(file);
    fclose(file);
    return valid ? size : 0;
}

int main(int argc, char **argv)
{
    if (argc != 2) return 64;
    D3D_FEATURE_LEVEL wanted = 0, returned = 0;
    const char *vs_model = NULL, *ps_model = NULL;
    if (!strcmp(argv[1], "b000")) { wanted = D3D_FEATURE_LEVEL_11_0; vs_model = "vs_5_0"; ps_model = "ps_5_0"; }
    else if (!strcmp(argv[1], "a100")) { wanted = D3D_FEATURE_LEVEL_10_1; vs_model = "vs_4_1"; ps_model = "ps_4_1"; }
    else if (!strcmp(argv[1], "a000")) { wanted = D3D_FEATURE_LEVEL_10_0; vs_model = "vs_4_0"; ps_model = "ps_4_0"; }
    else if (!strcmp(argv[1], "9300")) { wanted = D3D_FEATURE_LEVEL_9_3; vs_model = "vs_4_0_level_9_3"; ps_model = "ps_4_0_level_9_3"; }
    else if (!strcmp(argv[1], "9200")) { wanted = D3D_FEATURE_LEVEL_9_2; vs_model = "vs_4_0_level_9_1"; ps_model = "ps_4_0_level_9_1"; }
    else if (!strcmp(argv[1], "9100")) { wanted = D3D_FEATURE_LEVEL_9_1; vs_model = "vs_4_0_level_9_1"; ps_model = "ps_4_0_level_9_1"; }
    else return 64;
    setvbuf(stdout, NULL, _IONBF, 0);
    ID3D11Device *device = NULL;
    ID3D11DeviceContext *ctx = NULL;
    HRESULT hr = D3D11CreateDevice(NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0,
        &wanted, 1, D3D11_SDK_VERSION, &device, &returned, &ctx);
    printf("PF341_DEVICE requested=%04x returned=%04x HRESULT=0x%08lx\n",
        (unsigned)wanted, (unsigned)returned, (unsigned long)hr);
    if (FAILED(hr)) return 1;
    if (returned != wanted || !device || !ctx) return 3;
    IDXGIDevice *dxgi = NULL;
    IDXGIAdapter *adapter = NULL;
    DXGI_ADAPTER_DESC desc = {0};
    CHECK(ID3D11Device_QueryInterface(device, &IID_IDXGIDevice, (void **)&dxgi));
    CHECK(IDXGIDevice_GetAdapter(dxgi, &adapter));
    CHECK(IDXGIAdapter_GetDesc(adapter, &desc));
    char name[256] = {0};
    WideCharToMultiByte(CP_UTF8, 0, desc.Description, -1, name, sizeof(name), NULL, NULL);
    printf("PF341_ADAPTER vendor=%04x device=%04x name=%s\n",
        (unsigned)desc.VendorId, (unsigned)desc.DeviceId, name);

    D3D11_TEXTURE2D_DESC td = {0};
    td.Width = 64; td.Height = 64; td.MipLevels = 1; td.ArraySize = 1;
    td.Format = DXGI_FORMAT_R8G8B8A8_UNORM; td.SampleDesc.Count = 1;
    td.BindFlags = D3D11_BIND_RENDER_TARGET;
    ID3D11Texture2D *target = NULL;
    ID3D11RenderTargetView *view = NULL;
    CHECK(ID3D11Device_CreateTexture2D(device, &td, NULL, &target));
    CHECK(ID3D11Device_CreateRenderTargetView(device, (ID3D11Resource *)target, NULL, &view));
    const FLOAT blue[4] = {0, 0, 1, 1};
    ID3D11DeviceContext_ClearRenderTargetView(ctx, view, blue);
    int clear_status = readback(device, ctx, target, "clear.bin", "PF341_CLEAR_READBACK");
    if (clear_status) return clear_status;

    /* Explicit vertex buffer avoids SV_VertexID, which is not a FL9.x shader input. */
    static const float vertices[6] = { -0.8f, -0.8f, 0.0f, 0.8f, 0.8f, -0.8f };
    static unsigned char shader[4096], vs_fixed[65536], ps_fixed[65536];
    size_t source_size = load_fixed("triangle.hlsl", shader, sizeof(shader));
    if (!source_size) return 5;
    ID3DBlob *vs_blob = NULL, *ps_blob = NULL;
    CHECK(D3DCompile(shader, source_size, NULL,NULL,NULL,"vs",vs_model,0,0,&vs_blob,NULL));
    CHECK(D3DCompile(shader, source_size, NULL,NULL,NULL,"ps",ps_model,0,0,&ps_blob,NULL));
    if (save_blob("vs.dxbc", vs_blob) || save_blob("ps.dxbc", ps_blob)) return 5;
    printf("PF341_SHADER_MODELS %s %s\n", vs_model, ps_model);
    ID3D11VertexShader *vs = NULL;
    ID3D11PixelShader *ps = NULL;
    const void *vs_data = vs_blob->lpVtbl->GetBufferPointer(vs_blob);
    const void *ps_data = ps_blob->lpVtbl->GetBufferPointer(ps_blob);
    size_t vs_size = vs_blob->lpVtbl->GetBufferSize(vs_blob);
    size_t ps_size = ps_blob->lpVtbl->GetBufferSize(ps_blob);
    if (wanted <= D3D_FEATURE_LEVEL_9_3) {
        HRESULT vhr = ID3D11Device_CreateVertexShader(device, vs_data, vs_size, NULL, &vs);
        HRESULT phr = ID3D11Device_CreatePixelShader(device, ps_data, ps_size, NULL, &ps);
        printf("PF341_WINE_SHADER_CREATE vs=0x%08lx ps=0x%08lx\n", (unsigned long)vhr, (unsigned long)phr);
        if (vs) { ID3D11VertexShader_Release(vs); vs = NULL; }
        if (ps) { ID3D11PixelShader_Release(ps); ps = NULL; }
        vs_size = load_fixed("fxc-vs.dxbc", vs_fixed, sizeof(vs_fixed));
        ps_size = load_fixed("fxc-ps.dxbc", ps_fixed, sizeof(ps_fixed));
        if (!vs_size || !ps_size) return 5;
        vs_data = vs_fixed;
        ps_data = ps_fixed;
        puts("PF341_DRAW_COMPILER FXC");
    } else {
        puts("PF341_DRAW_COMPILER WINE");
    }
    CHECK(ID3D11Device_CreateVertexShader(device, vs_data, vs_size, NULL, &vs));
    CHECK(ID3D11Device_CreatePixelShader(device, ps_data, ps_size, NULL, &ps));
    D3D11_INPUT_ELEMENT_DESC element = {
        "POSITION", 0, DXGI_FORMAT_R32G32_FLOAT, 0, 0, D3D11_INPUT_PER_VERTEX_DATA, 0
    };
    ID3D11InputLayout *layout = NULL;
    CHECK(ID3D11Device_CreateInputLayout(device, &element, 1,
        vs_data, vs_size, &layout));
    D3D11_BUFFER_DESC bd = {0};
    bd.ByteWidth = sizeof(vertices);
    bd.Usage = D3D11_USAGE_IMMUTABLE;
    bd.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    D3D11_SUBRESOURCE_DATA initial = {0};
    initial.pSysMem = vertices;
    ID3D11Buffer *vb = NULL;
    CHECK(ID3D11Device_CreateBuffer(device, &bd, &initial, &vb));
    ID3D11DeviceContext_OMSetRenderTargets(ctx, 1, &view, NULL);
    D3D11_VIEWPORT viewport = {0,0,64,64,0,1};
    ID3D11DeviceContext_RSSetViewports(ctx, 1, &viewport);
    D3D11_RASTERIZER_DESC rd = {0};
    rd.FillMode = D3D11_FILL_SOLID; rd.CullMode = D3D11_CULL_NONE; rd.DepthClipEnable = TRUE;
    ID3D11RasterizerState *rs = NULL;
    CHECK(ID3D11Device_CreateRasterizerState(device, &rd, &rs));
    ID3D11DeviceContext_RSSetState(ctx, rs);
    UINT stride = 2 * sizeof(float), offset = 0;
    ID3D11DeviceContext_IASetInputLayout(ctx, layout);
    ID3D11DeviceContext_IASetVertexBuffers(ctx, 0, 1, &vb, &stride, &offset);
    ID3D11DeviceContext_IASetPrimitiveTopology(ctx, D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    ID3D11DeviceContext_VSSetShader(ctx, vs, NULL, 0);
    ID3D11DeviceContext_PSSetShader(ctx, ps, NULL, 0);
    ID3D11DeviceContext_Draw(ctx, 3, 0);
    ID3D11DeviceContext_OMSetRenderTargets(ctx, 0, NULL, NULL);
    int read_status = readback(device, ctx, target, "rgba.bin", "PF341_READBACK");
    if (read_status) return read_status;
    ID3D11DeviceContext_ClearState(ctx);
    ID3D11RasterizerState_Release(rs); ID3D11RenderTargetView_Release(view);
    ID3D11Texture2D_Release(target);
    ID3D11Buffer_Release(vb); ID3D11InputLayout_Release(layout);
    ID3D11VertexShader_Release(vs); ID3D11PixelShader_Release(ps);
    vs_blob->lpVtbl->Release(vs_blob); ps_blob->lpVtbl->Release(ps_blob);
    IDXGIAdapter_Release(adapter); IDXGIDevice_Release(dxgi);
    ID3D11DeviceContext_Release(ctx); ID3D11Device_Release(device);
    return 0;
}
