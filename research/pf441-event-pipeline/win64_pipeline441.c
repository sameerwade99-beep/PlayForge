/* Win64 console fixture: actual Wine PE load and data reads from a read-only FUSE tree. */
#define WIN32_LEAN_AND_MEAN
#define COBJMACROS
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <d3d11.h>
#include <dxgi.h>
static int gui(void);
/* Fixed synthetic relative user folder: no real game data. */
static int denied437(const WCHAR *path,DWORD access,DWORD creation){
    HANDLE h=CreateFileW(path,access,0,NULL,creation,FILE_ATTRIBUTE_NORMAL,NULL);
    if(h!=INVALID_HANDLE_VALUE){CloseHandle(h);return 0;}
    return 1;
}
static int storage437(void){
    WCHAR cwd[MAX_PATH];DWORD n=GetCurrentDirectoryW(MAX_PATH,cwd);
    if(!n||n>=MAX_PATH||lstrcmpiW(cwd,L"Z:\\mnt\\pf438-view"))return 40;
    DWORD attr=GetFileAttributesW(L".\\user");
    if(attr==INVALID_FILE_ATTRIBUTES||!(attr&FILE_ATTRIBUTE_DIRECTORY))return 41;
    if(!CreateDirectoryW(L".\\user\\profile-dir",NULL))return 42;
    const char marker[]="PF438_WINDOWS_PROFILE_STATE";DWORD got=0;
    HANDLE h=CreateFileW(L".\\user\\profile-dir\\state.tmp",GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    if(h==INVALID_HANDLE_VALUE)return 43;
    if(!WriteFile(h,marker,(DWORD)(sizeof(marker)-1),&got,NULL)||got!=sizeof(marker)-1||!FlushFileBuffers(h)){CloseHandle(h);return 44;}
    if(!CloseHandle(h)||!MoveFileExW(L".\\user\\profile-dir\\state.tmp",L".\\user\\profile.txt",MOVEFILE_WRITE_THROUGH)||!RemoveDirectoryW(L".\\user\\profile-dir"))return 45;
    char actual[sizeof marker]={0};
    h=CreateFileW(L".\\user\\profile.txt",GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(h==INVALID_HANDLE_VALUE)return 46;
    LARGE_INTEGER bytes;
    if(!GetFileSizeEx(h,&bytes)||bytes.QuadPart!=(LONGLONG)(sizeof(marker)-1)||!ReadFile(h,actual,(DWORD)(sizeof(marker)-1),&got,NULL)||got!=sizeof(marker)-1||memcmp(actual,marker,sizeof(marker)-1)){CloseHandle(h);return 47;}
    CloseHandle(h);puts("PF438_WIN64_RELATIVE_USER_CREATE_ATOMIC_RENAME_READBACK_PASS");
    if(!denied437(L".\\data\\large.rpf",GENERIC_WRITE,OPEN_EXISTING)||
       !denied437(L".\\user\\..\\data\\large.rpf",GENERIC_WRITE,OPEN_EXISTING)||
       !denied437(L".\\new-denied",GENERIC_WRITE,CREATE_NEW)||
       !denied437(L"Z:\\mnt\\game355\\data\\large.rpf",GENERIC_WRITE,OPEN_EXISTING))return 48;
    puts("PF438_WIN64_SOURCE_TRAVERSAL_ROOT_WRITE_DENIED");
    static unsigned char block[1048576];memset(block,0xa7,sizeof block);
    h=CreateFileW(L".\\user\\cap.bin",GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    if(h==INVALID_HANDLE_VALUE)return 49;
    DWORD total=0,error=0;
    for(unsigned i=0;i<16;i++){
        got=0;
        if(!WriteFile(h,block,sizeof block,&got,NULL)){error=GetLastError();break;}
        if(!got||got>sizeof block){CloseHandle(h);return 50;}
        total+=got;
        if(!FlushFileBuffers(h)){error=GetLastError();break;}
    }
    CloseHandle(h);
    if(!DeleteFileW(L".\\user\\cap.bin")||!total||total>8388608||
       (error!=ERROR_DISK_FULL&&error!=ERROR_HANDLE_DISK_FULL))return 51;
    printf("PF438_WIN64_PRIVATE_CAP_ENOSPC_PASS bytes=%lu error=%lu\n",(unsigned long)total,(unsigned long)error);fflush(stdout);
    return 0;
}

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
    puts("PF355_WIN64_DIRECT_SOURCE_EXEC_OK");fflush(stdout);int storage=storage437();if(storage){printf("PF438_WIN64_STORAGE_FAIL code=%d\n",storage);fflush(stdout);return storage;}return gui();
}

/* Synthetic Windows app. Real D3D11 clear/copy/present; no file or Internet use. */
static int clicked,input_verified,input_failure;
static HWND edit436;
static WNDPROC edit_proc436;
static uint64_t clock_last,clock_freq;
static int stamp(uint64_t *out){LARGE_INTEGER t;if(!QueryPerformanceCounter(&t)||t.QuadPart<=0||(uint64_t)t.QuadPart<clock_last)return 0;*out=clock_last=(uint64_t)t.QuadPart;return 1;}
static uint64_t microseconds(uint64_t ticks){return (ticks/clock_freq)*1000000ULL+((ticks%clock_freq)*1000000ULL)/clock_freq;}
static int sample_compare(const void*a,const void*b){uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return x<y?-1:x>y?1:0;}
#define SAMPLE_CAP 4096
/* Actual Windows edit control, fixed synthetic text only. Never emit the text. */
static LRESULT CALLBACK edit436_proc(HWND win,UINT msg,WPARAM w,LPARAM l){
    if(msg==WM_KEYDOWN&&w==VK_RETURN&&!input_verified){
        WCHAR actual[128];int n=GetWindowTextW(win,actual,128);
        int ok=n==95&&GetWindowTextLengthW(win)==95;
        for(int i=0;i<n&&ok;i++)if(actual[i]!=(WCHAR)(32+i))ok=0;
        SecureZeroMemory(actual,sizeof actual);
        if(!ok){input_failure=1;puts("PF436_WIN32_EDIT_EXACT_INPUT_FAILED");fflush(stdout);return 0;}
        input_verified=1;SetWindowTextW(win,L"");
        puts("PF436_WIN32_EDIT_EXACT_ASCII_BACKSPACE_ENTER_PASS chars=95");fflush(stdout);return 0;
    }
    if(msg==WM_CHAR&&w==L'\r')return 0;
    return CallWindowProcW(edit_proc436,win,msg,w,l);
}
static LRESULT CALLBACK wndproc(HWND win,UINT msg,WPARAM w,LPARAM l){
    if(msg==WM_LBUTTONDOWN&&!clicked){
        clicked=1;puts("PF415_WIN64_REAL_LEFT_CLICK");fflush(stdout);
        edit436=CreateWindowExW(WS_EX_CLIENTEDGE,L"EDIT",L"",WS_CHILD|WS_VISIBLE|WS_BORDER|ES_AUTOHSCROLL,160,540,960,48,win,NULL,GetModuleHandleW(NULL),NULL);
        if(!edit436){input_failure=1;return 0;}
        SendMessageW(edit436,EM_SETLIMITTEXT,120,0);
        edit_proc436=(WNDPROC)SetWindowLongPtrW(edit436,GWLP_WNDPROC,(LONG_PTR)edit436_proc);
        if(!edit_proc436){input_failure=1;return 0;}
        SetFocus(edit436);
        if(GetFocus()!=edit436){input_failure=1;return 0;}
        puts("PF436_WIN32_EDIT_FOCUS_READY");fflush(stdout);return 0;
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
    HWND win=CreateWindowExW(WS_EX_TOPMOST,wc.lpszClassName,L"PlayForge benchmark - tap to start",WS_POPUP|WS_VISIBLE|WS_CLIPCHILDREN,0,0,1280,720,NULL,NULL,instance,NULL);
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
    static uint32_t pixels[64*64];for(unsigned y=0;y<64;y++)for(unsigned x=0;x<64;x++)pixels[y*64+x]=0xffe6331aU;
    D3D11_SUBRESOURCE_DATA initial={0};initial.pSysMem=pixels;initial.SysMemPitch=64*4;
    hr=ID3D11Device_CreateTexture2D(device,&td,&initial,&accent);printf("PF415_GUI_STAGE stage=texture hr=%08lx\n",(unsigned long)hr);fflush(stdout);if(FAILED(hr))return 25;
#ifndef PF_DEPTH
#define PF_DEPTH 1
#endif
#if PF_DEPTH != 1 && PF_DEPTH != 3
#error exact depth required
#endif
    ID3D11Query *event[3]={0};D3D11_QUERY_DESC qd={D3D11_QUERY_EVENT,0};
    for(unsigned i=0;i<3;i++){
        hr=ID3D11Device_CreateQuery(device,&qd,&event[i]);
        if(hr!=S_OK||!event[i])return 29;
    }
    printf("PF417_BENCH_QUERY hr=%08lx\n",(unsigned long)hr);fflush(stdout);
    LARGE_INTEGER freq;
    uint64_t start,frame_begin,frame_end,warm_start=0,warm_us=0,measured_start=0,elapsed_us=0;
    uint64_t samples[SAMPLE_CAP],latencies[SAMPLE_CAP],sum_us=0,latency_sum=0;
    uint64_t pending_begin[3]={0},last_complete=0,submit_end=0;
    unsigned head=0,pending=0,max_pending=0;int draining=0;
    unsigned frames=0,count=0,measured_presents=0,sparse_a=0,dense_count=0,sparse_b=0;int failure=0;
    if(!QueryPerformanceFrequency(&freq)||freq.QuadPart<=0||freq.QuadPart>1000000000000LL){failure=30;goto cleanup;}
    clock_freq=(uint64_t)freq.QuadPart;
    if(!stamp(&start)){failure=30;goto cleanup;}
    printf("PF417_BENCH_QPC frequency=%llu\n",(unsigned long long)clock_freq);fflush(stdout);
    for(;;){
        MSG m;
        while(PeekMessageW(&m,NULL,0,0,PM_REMOVE)){
            if(m.message==WM_QUIT){failure=26;goto cleanup;}
            TranslateMessage(&m);DispatchMessageW(&m);
        }
        if(input_failure){failure=36;goto cleanup;}
        if(input_verified&&edit436){if(!DestroyWindow(edit436)){failure=37;goto cleanup;}edit436=NULL;SetFocus(win);}
        if(!stamp(&frame_begin)){failure=30;goto cleanup;}
        if(!input_verified&&microseconds(frame_begin-start)>=90000000ULL){failure=28;goto cleanup;}
        if(input_verified&&!warm_start){warm_start=frame_begin;puts("PF417_BENCH_WARMUP_BEGIN");fflush(stdout);}
        if(measured_start && microseconds(frame_begin-measured_start)>=12000000ULL){
            if(!draining){draining=1;submit_end=frame_begin;}
            if(!pending){elapsed_us=microseconds(frame_begin-measured_start);break;}
        }
        unsigned retire=0;
        if(draining)goto retire_oldest;
        FLOAT blue[4]={0.1f,0.2f,0.8f,1.0f},green[4]={0.0f,0.75f,0.1f,1.0f};
        uint64_t phase_us=clicked&&measured_start?microseconds(frame_begin-measured_start):0;
         int dense=phase_us>=4000000ULL&&phase_us<8000000ULL;
        if(dense)green[1]=(FLOAT)(189+frames%5)/255.0f;
        ID3D11DeviceContext_ClearRenderTargetView(ctx,rt,clicked?green:blue);
        if(!dense)ID3D11DeviceContext_CopySubresourceRegion(ctx,(ID3D11Resource*)back,0,(frames%2)*64,0,0,(ID3D11Resource*)accent,0,NULL);
        if(pending>=3){failure=33;goto cleanup;}
        unsigned slot=(head+pending)%3;
        ID3D11DeviceContext_End(ctx,(ID3D11Asynchronous*)event[slot]);
        ID3D11DeviceContext_Flush(ctx);
        hr=IDXGISwapChain_Present(swap,0,0);
        if(hr!=S_OK){printf("PF417_BENCH_PRESENT_FAIL hr=%08lx\n",(unsigned long)hr);fflush(stdout);failure=27;goto cleanup;}
        pending_begin[slot]=frame_begin;pending++;
        if(measured_start){
            measured_presents++;if(dense)dense_count++;else if(phase_us>=8000000ULL)sparse_b++;else sparse_a++;
            if(measured_presents>SAMPLE_CAP){failure=33;goto cleanup;}
            if(pending>max_pending)max_pending=pending;
        }
        if(measured_start&&pending<PF_DEPTH){frames++;continue;}
retire_oldest:
        retire=head;
        uint64_t now;
        if(!pending){failure=33;goto cleanup;}
        for(;;){
            BOOL done=FALSE;
            hr=ID3D11DeviceContext_GetData(ctx,(ID3D11Asynchronous*)event[retire],&done,sizeof(done),D3D11_ASYNC_GETDATA_DONOTFLUSH);
            if(!stamp(&now)){failure=30;goto cleanup;}
            if(hr==S_OK&&done){if(microseconds(now-pending_begin[retire])>2000000ULL){failure=32;goto cleanup;}break;}
            if(FAILED(hr)){printf("PF417_BENCH_EVENT_FAIL hr=%08lx\n",(unsigned long)hr);fflush(stdout);failure=31;goto cleanup;}
            if(microseconds(now-pending_begin[retire])>=2000000ULL){failure=32;goto cleanup;}
            Sleep(1);
        }
        if(!stamp(&frame_end)){failure=30;goto cleanup;}
        uint64_t latency=microseconds(frame_end-pending_begin[retire]);pending_begin[retire]=0;head=(head+1)%3;pending--;
        if(!frames){puts("PF415_WIN64_D3D11_GUI_READY fl=b000");fflush(stdout);}
        if(!draining)frames++;
        if(measured_start){
            uint64_t us=microseconds(frame_end-last_complete);
            if(!latency||count>=SAMPLE_CAP){failure=33;goto cleanup;}
            samples[count]=us;latencies[count++]=latency;sum_us+=us;latency_sum+=latency;last_complete=frame_end;
            elapsed_us=microseconds(frame_end-measured_start);
            if(draining&&!pending)break;
        }else if(input_verified){
            warm_us=microseconds(frame_end-warm_start);
            if(warm_us>=2000000ULL){
                if(warm_us>4000000ULL){failure=34;goto cleanup;}
                measured_start=last_complete=frame_end;puts("PF417_BENCH_MEASURE_BEGIN");fflush(stdout);
            }
        }else Sleep(clicked?25:200);
    }
    if(!input_verified||!sparse_a||!dense_count||!sparse_b||sparse_a+dense_count+sparse_b!=count||!count||measured_presents!=count||elapsed_us<12000000ULL||elapsed_us>15000000ULL||sum_us>elapsed_us||pending||max_pending!=PF_DEPTH||!submit_end){failure=35;goto cleanup;}
cleanup:
    for(unsigned i=0;i<3;i++){ID3D11Query_Release(event[i]);}
    ID3D11Texture2D_Release(accent);ID3D11RenderTargetView_Release(rt);ID3D11Texture2D_Release(back);IDXGISwapChain_Release(swap);ID3D11DeviceContext_Release(ctx);ID3D11Device_Release(device);
    if(IsWindow(win))DestroyWindow(win);
    if(failure){printf("PF417_BENCHMARK_FAIL code=%d\n",failure);fflush(stdout);return failure;}
    qsort(samples,count,sizeof(samples[0]),sample_compare);
    uint64_t p50=(count%2)?samples[count/2]:(samples[count/2-1]+samples[count/2])/2;
    uint64_t p95=samples[(95U*count+99U)/100U-1U];
    uint64_t fps1000=((uint64_t)count*1000000000ULL+elapsed_us/2)/elapsed_us;
    uint64_t mean=(sum_us+count/2)/count;
    qsort(latencies,count,sizeof(latencies[0]),sample_compare);
    uint64_t lp50=(count%2)?latencies[count/2]:(latencies[count/2-1]+latencies[count/2])/2;
    printf("PF441_EVENT_PIPELINE_PASS depth=%u submitted=%u completed=%u max_pending=%u submit_elapsed_us=%llu completed_elapsed_us=%llu latency_min_us=%llu latency_p50_us=%llu latency_p95_us=%llu latency_max_us=%llu latency_mean_us=%llu\n",(unsigned)PF_DEPTH,measured_presents,count,max_pending,(unsigned long long)microseconds(submit_end-measured_start),(unsigned long long)elapsed_us,(unsigned long long)latencies[0],(unsigned long long)lp50,(unsigned long long)latencies[(95U*count+99U)/100U-1U],(unsigned long long)latencies[count-1],(unsigned long long)((latency_sum+count/2)/count));
    printf("PF417_BENCHMARK_PASS schema=1 completed=%u presents=%u elapsed_us=%llu warmup_us=%llu fps_x1000=%llu min_us=%llu p50_us=%llu p95_us=%llu max_us=%llu mean_us=%llu gpu_event=1 present_interval=0\n",
        count,measured_presents,(unsigned long long)elapsed_us,(unsigned long long)warm_us,(unsigned long long)fps1000,
        (unsigned long long)samples[0],(unsigned long long)p50,(unsigned long long)p95,(unsigned long long)samples[count-1],(unsigned long long)mean);
    printf("PF433_MIXED_PHASE_PASS sparse_a=%u dense=%u sparse_b=%u\n",sparse_a,dense_count,sparse_b);fflush(stdout);return 0;
}
