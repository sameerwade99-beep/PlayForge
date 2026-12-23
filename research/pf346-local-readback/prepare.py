from pathlib import Path
import hashlib
import sys

root = Path(__file__).resolve().parents[2]
src = root / "research/pf341-d3d-levels/probe.c"
out = Path(__file__).with_name("probe.c")
base = src.read_text(encoding="utf-8")
print("PF346: original probe SHA256 =", hashlib.sha256(src.read_bytes()).hexdigest(), flush=True)

def once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError("Unexpected original source anchor")
    return source.replace(old, new, 1)

controls = r'''
/* PF346 diagnostic only: separate staging, upload and GPU completion controls. */
static void pf346_compare(ID3D11DeviceContext *ctx, ID3D11Texture2D *staging,
                          const unsigned char *expected, const char *label)
{
    D3D11_MAPPED_SUBRESOURCE map = {0};
    HRESULT hr = ID3D11DeviceContext_Map(ctx, (ID3D11Resource *)staging, 0,
                                        D3D11_MAP_READ, 0, &map);
    if (FAILED(hr)) {
        printf("PF346_MAP %s HRESULT=0x%08lx\n", label, (unsigned long)hr);
        return;
    }
    unsigned mismatch = 0, zero = 0;
    if (map.pData && map.RowPitch >= 256) {
        for (unsigned y=0; y<64; ++y) for (unsigned x=0; x<64; ++x) {
            const unsigned char *p = (const unsigned char *)map.pData + y*map.RowPitch + x*4;
            mismatch += memcmp(p, expected + (y*64+x)*4, 4) != 0;
            zero += p[0]==0 && p[1]==0 && p[2]==0 && p[3]==0;
        }
        printf("PF346_MAP %s HRESULT=0x%08lx row_pitch=%u mismatch=%u zero=%u\n",
               label, (unsigned long)hr, map.RowPitch, mismatch, zero);
    } else {
        printf("PF346_MAP %s INVALID_MAPPING row_pitch=%u\n", label, map.RowPitch);
    }
    ID3D11DeviceContext_Unmap(ctx, (ID3D11Resource *)staging, 0);
}

static HRESULT pf346_wait(ID3D11Device *device, ID3D11DeviceContext *ctx)
{
    D3D11_QUERY_DESC desc = {D3D11_QUERY_EVENT, 0};
    ID3D11Query *query = NULL;
    HRESULT hr = ID3D11Device_CreateQuery(device, &desc, &query);
    if (FAILED(hr) || !query) return FAILED(hr) ? hr : E_FAIL;
    ID3D11DeviceContext_End(ctx, (ID3D11Asynchronous *)query);
    ID3D11DeviceContext_Flush(ctx);
    BOOL done = FALSE;
    DWORD start = GetTickCount();
    do {
        hr = ID3D11DeviceContext_GetData(ctx, (ID3D11Asynchronous *)query,
                                         &done, sizeof(done), 0);
        if (FAILED(hr) || (hr == S_OK && done)) break;
        Sleep(1);
    } while ((DWORD)(GetTickCount()-start) < 3000);
    ID3D11Query_Release(query);
    return hr == S_OK && done ? S_OK : FAILED(hr) ? hr : E_FAIL;
}

static void pf346_controls(ID3D11Device *device, ID3D11DeviceContext *ctx,
                            ID3D11Texture2D *target)
{
    unsigned char pattern[64*64*4], blue[64*64*4];
    for (unsigned y=0; y<64; ++y) for (unsigned x=0; x<64; ++x) {
        unsigned i=(y*64+x)*4;
        pattern[i]=(unsigned char)(x+1); pattern[i+1]=(unsigned char)(y+1);
        pattern[i+2]=0x5a; pattern[i+3]=0xff;
        blue[i]=0; blue[i+1]=0; blue[i+2]=255; blue[i+3]=255;
    }
    D3D11_TEXTURE2D_DESC td;
    ID3D11Texture2D_GetDesc(target, &td);
    td.Usage=D3D11_USAGE_STAGING; td.BindFlags=0; td.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
    D3D11_SUBRESOURCE_DATA initial={0};
    initial.pSysMem=pattern; initial.SysMemPitch=256;
    ID3D11Texture2D *cpu=NULL, *gpu=NULL, *result=NULL;
    HRESULT hr=ID3D11Device_CreateTexture2D(device,&td,&initial,&cpu);
    printf("PF346_CREATE CPU_STAGING HRESULT=0x%08lx\n",(unsigned long)hr);
    if(SUCCEEDED(hr) && cpu) pf346_compare(ctx,cpu,pattern,"CPU_STAGING");
    hr=ID3D11Device_CreateTexture2D(device,&td,NULL,&result);
    printf("PF346_CREATE RESULT_STAGING HRESULT=0x%08lx\n",(unsigned long)hr);
    if(FAILED(hr) || !result) goto cleanup;
    ID3D11DeviceContext_CopyResource(ctx,(ID3D11Resource *)result,(ID3D11Resource *)target);
    hr=pf346_wait(device,ctx);
    printf("PF346_FENCE CLEAR HRESULT=0x%08lx\n",(unsigned long)hr);
    if(hr==S_OK) pf346_compare(ctx,result,blue,"CLEAR_FENCED");
    td.Usage=D3D11_USAGE_DEFAULT; td.CPUAccessFlags=0;
    hr=ID3D11Device_CreateTexture2D(device,&td,&initial,&gpu);
    printf("PF346_CREATE GPU_UPLOAD HRESULT=0x%08lx\n",(unsigned long)hr);
    if(SUCCEEDED(hr) && gpu) {
        ID3D11DeviceContext_CopyResource(ctx,(ID3D11Resource *)result,(ID3D11Resource *)gpu);
        hr=pf346_wait(device,ctx);
        printf("PF346_FENCE GPU_UPLOAD HRESULT=0x%08lx\n",(unsigned long)hr);
        if(hr==S_OK) pf346_compare(ctx,result,pattern,"GPU_UPLOAD_FENCED");
    }
cleanup:
    if(result) ID3D11Texture2D_Release(result);
    if(gpu) ID3D11Texture2D_Release(gpu);
    if(cpu) ID3D11Texture2D_Release(cpu);
}
'''
candidate = once(base, "int main(int argc, char **argv)", controls + "\nint main(int argc, char **argv)")
anchor = "    if (clear_status) return clear_status;\n"
candidate = once(candidate, anchor, anchor + "    pf346_controls(device, ctx, target);\n")
assert candidate.replace(controls + "\n", "", 1).replace("    pf346_controls(device, ctx, target);\n", "", 1) == base
assert hashlib.sha256(bytes(16384)).hexdigest() == "4fe7b59af6de3b665b67788cc2f99892ab827efae3a467342b3bb4e3bc8e5bfe"
assert candidate.index("pf346_controls(device, ctx, target);") < candidate.index("D3DCompile(shader")
assert candidate.count("PF341_CLEAR_READBACK") == 1 and candidate.count("PF341_READBACK") == 1
with out.open("x", encoding="utf-8", newline="\n") as f:
    f.write(candidate)
print("PASS: reported 16384-byte digest exactly equals all-zero buffer", flush=True)
print("PASS: diagnostic controls inserted before shader creation", flush=True)
print("PASS: original probe reconstructs byte-for-text, strict markers preserved", flush=True)
print("STAGED:", out, flush=True)
print("NOT COMPILED: Windows C compiler / Linux Wine not yet configured", flush=True)
print("No APK build or GitHub push was requested by this diagnostic script.", flush=True)
