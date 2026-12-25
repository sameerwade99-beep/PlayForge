/* Fixed Windows x64 console arithmetic proof, no CRT, no networking/storage. */
#include <windows.h>
static volatile unsigned long long seed=0x123456789abcdef0ULL;
void mainCRTStartup(void){
    unsigned long long x=seed;
    for(unsigned i=0;i<1000;i++)x=(x^((unsigned long long)i*0x9e3779b97f4a7c15ULL))*0xbf58476d1ce4e5b9ULL;
    static const char passed[]="PF401_PE64_FIXED_ARITHMETIC_OK\r\n";
    static const char failed[]="PF401_PE64_FIXED_ARITHMETIC_FAILED\r\n";
    DWORD n=0;BOOL ok=x==0xa7234270de601440ULL;
    const char *text=ok?passed:failed;DWORD length=ok?sizeof(passed)-1:sizeof(failed)-1;
    BOOL write=WriteFile(GetStdHandle(STD_OUTPUT_HANDLE),text,length,&n,NULL);
    ExitProcess(ok&&write&&n==length?0:41);
}
