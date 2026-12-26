/* Controlled negative test only: Wine UID must never attach to actual screen SHM. No pixel access. */
#define _GNU_SOURCE
#include <sys/shm.h>
#include <unistd.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
int main(int argc,char**argv){
    if(argc!=2||getuid()!=1000||geteuid()!=1000||getgid()!=1000||getegid()!=1000||getgroups(0,NULL)!=0)return 1;
    unsigned id=0;const unsigned char*pnum=(const unsigned char*)argv[1];
    if(!*pnum)return 2;
    for(;*pnum;pnum++){if(*pnum<'0'||*pnum>'9'||id>((unsigned)INT_MAX-(unsigned)(*pnum-'0'))/10U)return 2;id=id*10U+(unsigned)(*pnum-'0');}
    errno=0;void*p=shmat((int)id,NULL,SHM_RDONLY);
    if(p!=(void*)-1){(void)shmdt(p);puts("PF418_WINE_UID_SHM_SECURITY_FAILURE");return 3;}
    if(errno!=EACCES&&errno!=EPERM){printf("PF418_WINE_UID_SHM_DENIAL_UNQUALIFIED errno=%d\n",errno);return 4;}
    printf("PF418_WINE_UID_SHM_ATTACH_DENIED errno=%d\n",errno);return 0;
}
