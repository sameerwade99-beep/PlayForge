/* Win64 console fixture: actual Wine PE load and data reads from a read-only FUSE tree. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
int main(void){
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
    puts("PF355_WIN64_DIRECT_SOURCE_EXEC_OK");return 0;
}
