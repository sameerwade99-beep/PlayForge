/* Wine11 version-only, exact fixed private layout, no shell or arguments supplied to guest. */
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
static int fixed_file(const char*p,int owner,int executable){
    struct stat st;char real[PATH_MAX];
    return p&&p[0]=='/'&&realpath(p,real)&&!strcmp(real,p)&&!lstat(p,&st)&&S_ISREG(st.st_mode)&&
        (!owner||st.st_uid==getuid())&&(!executable||!access(p,X_OK));
}
static int root_ok(const char*p){
    struct stat st;char real[PATH_MAX];
    return p&&p[0]=='/'&&realpath(p,real)&&!strcmp(real,p)&&!lstat(p,&st)&&S_ISDIR(st.st_mode)&&st.st_uid==getuid()&&(st.st_mode&077)==0;
}
int main(int argc,char**argv){
    if(getuid()!=geteuid()||argc!=4||!fixed_file(argv[1],0,1)||!root_ok(argv[2])||
       strcmp(strrchr(argv[1],'/')+1,"libbox64.so")||
       (strcmp(argv[3],"wine")&&strcmp(argv[3],"wineserver"))){
        puts("PF399_SUPERVISOR_FIXED_INPUT_REJECTED");return 125;
    }
    char exe[PATH_MAX];int n=snprintf(exe,sizeof(exe),"%s/wine-wow64/bin/%s",argv[2],argv[3]);
    if(n<=0||(size_t)n>=sizeof(exe)||!fixed_file(exe,1,0)){
        puts("PF399_SUPERVISOR_FIXED_INPUT_REJECTED");return 125;
    }
    pid_t parent=getpid(),child=fork();
    if(child<0){puts("PF399_SUPERVISOR_FORK_FAILED");return 126;}
    if(!child){
        if(getppid()!=parent||prctl(PR_SET_PDEATHSIG,SIGKILL,0,0,0)||getppid()!=parent)_exit(126);
        char *const childargs[]={argv[1],exe,"--version",NULL};
        execv(argv[1],childargs);_exit(127);
    }
    int st;pid_t r;do{r=waitpid(child,&st,0);}while(r<0&&errno==EINTR);
    if(r!=child){kill(child,SIGKILL);puts("PF399_SUPERVISOR_WAIT_FAILED");return 126;}
    if(WIFSIGNALED(st)){int s=WTERMSIG(st);printf("PF399_SUPERVISOR_CHILD_SIGNAL=%d\n",s);return 128+s;}
    if(WIFEXITED(st)){int e=WEXITSTATUS(st);printf("PF399_SUPERVISOR_CHILD_EXIT=%d\n",e);return e;}
    puts("PF399_SUPERVISOR_WAIT_STATE_UNEXPECTED");return 126;
}
