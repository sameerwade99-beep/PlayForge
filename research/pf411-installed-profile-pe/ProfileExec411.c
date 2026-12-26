/* Synthetic Windows-installed executable probe, no networking or external data. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
int main(void){
    static const char marker[]="PF411_SYNTHETIC_PROFILE_PE_WRITE_OK\n";
    HANDLE f=CreateFileW(L"C:\\PlayForgeSynthetic\\proof.txt",GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    if(f==INVALID_HANDLE_VALUE){printf("PF411_PROFILE_PE_CREATE_FAILED error=%lu\n",(unsigned long)GetLastError());return 2;}
    DWORD n=0;BOOL ok=WriteFile(f,marker,(DWORD)(sizeof marker-1),&n,NULL)&&n==sizeof marker-1&&FlushFileBuffers(f);CloseHandle(f);
    if(!ok)return 3;
    puts("PF411_PROFILE_INSTALLED_PE_EXEC_OK");return 0;
}