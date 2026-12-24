"""Layer PF347 diagnostic controls over the exact PF346 probe. Offline only."""
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parents[2]
old=root/"research/pf346-local-readback"
subprocess.run([sys.executable,"-B",str(old/"prepare.py")],check=True)
base=(old/"probe.c").read_text(encoding="utf-8")
def once(text,anchor,replacement):
    assert text.count(anchor)==1, anchor
    return text.replace(anchor,replacement,1)

controls=r'''
/* PF347: explicit CPU writes and readback, independent of shader creation. */
static void pf347_write_read(ID3D11DeviceContext *ctx, ID3D11Resource *res,
                             const unsigned char *pattern, BOOL texture, const char *label)
{
    D3D11_MAPPED_SUBRESOURCE map = {0};
    HRESULT hr = ID3D11DeviceContext_Map(ctx,res,0,D3D11_MAP_WRITE,0,&map);
    unsigned pitch = map.RowPitch;
    if (FAILED(hr) || !map.pData || (texture && pitch < 256)) {
        printf("PF347_MAP_WRITE %s HRESULT=0x%08lx pitch=%u\n",label,(unsigned long)hr,pitch);
        if(SUCCEEDED(hr)) ID3D11DeviceContext_Unmap(ctx,res,0);
        fflush(stdout); return;
    }
    if(texture) {
        for(unsigned y=0;y<64;++y) memcpy((unsigned char*)map.pData+y*pitch,pattern+y*256,256);
    } else memcpy(map.pData,pattern,16384);
    ID3D11DeviceContext_Unmap(ctx,res,0);
    printf("PF347_MAP_WRITE %s HRESULT=0x%08lx pitch=%u\n",label,(unsigned long)hr,pitch);
    fflush(stdout);
    memset(&map,0,sizeof(map));
    hr=ID3D11DeviceContext_Map(ctx,res,0,D3D11_MAP_READ,0,&map);
    if(FAILED(hr) || !map.pData || (texture && map.RowPitch<256)) {
        printf("PF347_MAP_READ %s INVALID HRESULT=0x%08lx\n",label,(unsigned long)hr);
        if(SUCCEEDED(hr)) ID3D11DeviceContext_Unmap(ctx,res,0);
        fflush(stdout); return;
    }
    unsigned mismatch=0,zero=0;
    for(unsigned y=0;y<64;++y) for(unsigned x=0;x<64;++x) {
        const unsigned char *p=(const unsigned char*)map.pData+y*(texture?map.RowPitch:256)+x*4;
        mismatch+=memcmp(p,pattern+(y*64+x)*4,4)!=0;
        zero+=p[0]==0 && p[1]==0 && p[2]==0 && p[3]==0;
    }
    printf("PF347_MAP_READ %s HRESULT=0x%08lx mismatch=%u zero=%u\n",label,(unsigned long)hr,mismatch,zero);
    fflush(stdout);
    ID3D11DeviceContext_Unmap(ctx,res,0);
}
static void pf347_controls(ID3D11Device *device, ID3D11DeviceContext *ctx, ID3D11Texture2D *target)
{
    unsigned char pattern[16384], copy[16384];
    for(unsigned y=0;y<64;++y) for(unsigned x=0;x<64;++x) {
        unsigned i=(y*64+x)*4;
        pattern[i]=(unsigned char)(x+1);pattern[i+1]=(unsigned char)(y+1);
        pattern[i+2]=0xa7;pattern[i+3]=0xff;
    }
    memcpy(copy,pattern,sizeof(copy));
    unsigned mismatch=0,zero=0;
    for(unsigned i=0;i<16384;i+=4) {
        mismatch+=copy[i]!=(unsigned char)((i/4)%64+1) || copy[i+1]!=(unsigned char)((i/4)/64+1) || copy[i+2]!=0xa7 || copy[i+3]!=0xff;
        zero+=copy[i]==0 && copy[i+1]==0 && copy[i+2]==0 && copy[i+3]==0;
    }
    printf("PF347_CPU_LOCAL mismatch=%u zero=%u\n",mismatch,zero);fflush(stdout);
    D3D11_TEXTURE2D_DESC td;
    ID3D11Texture2D_GetDesc(target,&td);
    td.Usage=D3D11_USAGE_STAGING;td.BindFlags=0;td.CPUAccessFlags=D3D11_CPU_ACCESS_READ|D3D11_CPU_ACCESS_WRITE;td.MiscFlags=0;
    ID3D11Texture2D *tex=NULL;
    HRESULT hr=ID3D11Device_CreateTexture2D(device,&td,NULL,&tex);
    printf("PF347_CREATE CPU_TEXTURE HRESULT=0x%08lx\n",(unsigned long)hr);fflush(stdout);
    if(SUCCEEDED(hr)&&tex){pf347_write_read(ctx,(ID3D11Resource*)tex,pattern,TRUE,"CPU_TEXTURE");ID3D11Texture2D_Release(tex);}
    D3D11_BUFFER_DESC bd={0};
    bd.ByteWidth=sizeof(pattern);bd.Usage=D3D11_USAGE_STAGING;
    bd.CPUAccessFlags=D3D11_CPU_ACCESS_READ|D3D11_CPU_ACCESS_WRITE;
    ID3D11Buffer *buf=NULL;
    hr=ID3D11Device_CreateBuffer(device,&bd,NULL,&buf);
    printf("PF347_CREATE CPU_BUFFER HRESULT=0x%08lx\n",(unsigned long)hr);fflush(stdout);
    if(SUCCEEDED(hr)&&buf){pf347_write_read(ctx,(ID3D11Resource*)buf,pattern,FALSE,"CPU_BUFFER");ID3D11Buffer_Release(buf);}
}
'''
candidate=once(base,"int main(int argc, char **argv)",controls+"\nint main(int argc, char **argv)")
anchor="    pf346_controls(device, ctx, target);\n"
candidate=once(candidate,anchor,"    pf347_controls(device, ctx, target);\n"+anchor)
assert candidate.replace(controls+"\n","",1).replace("    pf347_controls(device, ctx, target);\n","",1)==base
assert candidate.index("pf347_controls(device, ctx, target);") < candidate.index("D3DCompile(shader")
out=Path(__file__).with_name("probe.c")
with out.open("x",encoding="utf-8",newline="\n") as f:f.write(candidate)
# Keep original script except segregate exact Wine probe stdout from stderr. Preserve both.
v=(root/"research/pf341-d3d-levels/verify.py").read_text(encoding="utf-8")
v=once(v,'    with logfile.open("wb") as log:\n        p = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,\n                             stdout=log, stderr=subprocess.STDOUT,',
'''    with logfile.open("wb") as log, logfile.with_suffix(".stderr.log").open("wb") as trace:
        p = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                             stdout=log, stderr=trace,''')
v=once(v,'                    output = log.read_text(errors="replace")','                    output = log.read_text(errors="replace") + "\\n" + log.with_suffix(".stderr.log").read_text(errors="replace")')
with Path(__file__).with_name("verify.py").open("x",encoding="utf-8",newline="\n") as f:f.write(v)
print("PF347_DIAGNOSTIC_STAGED: CPU local, direct staging texture and buffer write/read, stdout/trace separate")
print("PF347_ORIGINAL_PF346_CONTROLS_PRESERVED; NOT_ANDROID_VERIFIED")
