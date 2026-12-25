/* Host-only fixture: standard local AF_UNIX socket + real descendants.
 * Not shipped, never simulates Wine result or Android runtime. */
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <unistd.h>
#include <fcntl.h>
#include <time.h>
static int join(char*d,size_t n,const char*r,const char*s){int v=snprintf(d,n,"%s/%s",r,s);return v>0&&(size_t)v<n;}
static void sleepms(void){struct timespec t={0,20000000};nanosleep(&t,NULL);}
int main(int argc,char**argv){
    if(argc<3)return 90;
    struct sigaction sig; if(sigaction(SIGPIPE,NULL,&sig)||sig.sa_handler!=SIG_DFL)return 108;
    /* exec must not retain any guardian/anchor/status FD. */
    for(int fd=3;fd<128;fd++){errno=0;if(fcntl(fd,F_GETFD)!=-1||errno!=EBADF)return 109;}
    const char*p=getenv("WINEPREFIX");struct stat st;
    char base[PATH_MAX],dir[PATH_MAX],sock[PATH_MAX],mark[PATH_MAX];
    if(!p||stat(p,&st)||!join(base,sizeof(base),p,".wineserver")||!join(mark,sizeof(mark),p,"mock-client-done"))return 91;
    int n=snprintf(dir,sizeof(dir),"%s/server-%llx-%llx",base,(unsigned long long)st.st_dev,(unsigned long long)st.st_ino);
    if(n<=0||(size_t)n>=sizeof(dir)||!join(sock,sizeof(sock),dir,"socket"))return 92;
    if(!strcmp(argv[2],"-w"))return access(sock,F_OK)==0?93:0;
    if(!strcmp(argv[2],"-f")){
        if(argc!=4||strcmp(argv[3],"-p10"))return 94;
        if(mkdir(base,0700)&&errno!=EEXIST)return 95;
        if(mkdir(dir,0700)&&errno!=EEXIST)return 96;
        if(chdir(dir))return 97;
        int fd=socket(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0);struct sockaddr_un a={0};a.sun_family=AF_UNIX;strcpy(a.sun_path,"socket");
        if(fd<0||bind(fd,(struct sockaddr*)&a,sizeof(a))||listen(fd,1))return 98;
        for(int i=0;i<500;i++){if(!access(mark,F_OK)){close(fd);unlink("socket");return 0;}sleepms();}
        close(fd);unlink("socket");return 99;
    }
    if(getenv("PF404_MOCK_ESCAPED_CHILD")){
        pid_t c=fork();if(c<0)return 102;
        if(!c){
            errno=0;if(setsid()!=-1||errno!=EPERM)_exit(103);
            errno=0;if(setpgid(0,0)!=-1||errno!=EPERM)_exit(104);
            errno=0;if(kill(getpgrp(),0)!=-1||errno!=EPERM)_exit(105);
            errno=0;if(kill(getsid(0),0)!=-1||errno!=EPERM)_exit(106);
            errno=0;if(kill(-getpgrp(),0)!=-1||errno!=EPERM)_exit(107);
            puts("PF405_HOSTILE_CHILD_GROUP_AND_ANCHOR_ESCAPE_BLOCKED");fflush(stdout);
            signal(SIGTERM,SIG_IGN);for(;;)pause();
        }
        usleep(100000);if(getenv("PF405_MOCK_PARENT_DEATH"))for(;;)pause();return 5;
    }
    if(getenv("PF404_MOCK_HANG"))for(;;)pause();
    if(strcmp(argv[2],"C:\\pf401.exe")&&strcmp(argv[2],"C:\\windows\\system32\\cmd.exe"))return 100;
    if(getenv("PF408_MOCK_OVERFLOW")){
        char block[4096];memset(block,'X',sizeof(block));
        for(int i=0;i<180;i++){if(write(STDOUT_FILENO,block,sizeof(block))!=(ssize_t)sizeof(block))return 110;}
        puts("");
    }
    int fd=open(mark,O_WRONLY|O_CREAT|O_EXCL,0600);if(fd<0)return 101;close(fd);
    puts("PF404_MOCK_FIXED_CLIENT_NOT_WINE");return 0;
}
