#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <sched.h>
#include <signal.h>
int pf405_filter(void);
static int reject(void){
    errno=0;if(setsid()!=-1||errno!=EPERM)return 0;
    errno=0;if(setpgid(0,0)!=-1||errno!=EPERM)return 0;
    errno=0;if(unshare(CLONE_NEWUSER)!=-1||errno!=EPERM)return 0;
    errno=0;if(setns(-1,CLONE_NEWPID)!=-1||errno!=EPERM)return 0;
    errno=0;if(syscall(SYS_clone,CLONE_NEWPID|SIGCHLD,0,0,0,0)!=-1||errno!=EPERM)return 0;
    return 1;
}
int main(int argc,char**argv){
    if(argc<2)return 125;
    if(pf405_filter()){perror("PF405_FILTER_REJECTED");return 126;}
    if(!reject()){fprintf(stderr,"PF405_SCOPE_NEGATIVE_FAILED\n");return 126;}
    pid_t p=fork();if(p<0)return 126;
    if(!p)_exit(reject()?0:1);
    int st;if(waitpid(p,&st,0)!=p||!WIFEXITED(st)||WEXITSTATUS(st))return 126;
    fprintf(stderr,"PF405_INHERITED_GROUP_ESCAPE_NEGATIVES_OK\n");
    execv(argv[1],argv+1);perror("PF405_EXEC");return 127;
}
