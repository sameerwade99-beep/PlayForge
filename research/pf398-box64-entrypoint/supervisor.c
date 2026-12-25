/* Diagnostic process supervisor: exact fixed filenames only; no shell,
 * no privilege changes; reports real host waitpid termination distinction. */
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
static const char* leaf(const char*p){const char*s=strrchr(p,'/');return s?s+1:p;}
static int fixed_path(const char*p,const char*name,int owner,int executable){
  struct stat st;char real[PATH_MAX];
  return p&&p[0]=='/'&&!strcmp(leaf(p),name)&&realpath(p,real)&&!strcmp(real,p)&&
     !lstat(p,&st)&&S_ISREG(st.st_mode)&&(!owner||st.st_uid==getuid())&&(!executable||!access(p,X_OK));
}
static int same_parent(const char*a,const char*b){const char*x=strrchr(a,'/'),*y=strrchr(b,'/');return x&&y&&x-a==y-b&&!memcmp(a,b,(size_t)(x-a));}
int main(int argc,char**argv){
  if(getuid()!=geteuid()||argc<3||argc>4||!fixed_path(argv[1],"libbox64.so",0,1)){
    puts("PF398_SUPERVISOR_FIXED_INPUT_REJECTED");return 125;}
  int dynamic=!strcmp(leaf(argv[2]),"pf396-dynamic.elf");
  if(dynamic){
    if(argc!=4||!fixed_path(argv[2],"pf396-dynamic.elf",1,0)||!fixed_path(argv[3],"libpf396_fixture.so",1,0)||!same_parent(argv[2],argv[3])){
      puts("PF398_SUPERVISOR_FIXED_INPUT_REJECTED");return 125;}
  }else if(argc!=3||!fixed_path(argv[2],"bench398.elf",1,0)){puts("PF398_SUPERVISOR_FIXED_INPUT_REJECTED");return 125;}
  pid_t parent=getpid(),child=fork();
  if(child<0){puts("PF398_SUPERVISOR_FORK_FAILED");return 126;}
  if(!child){
    if(getppid()!=parent||prctl(PR_SET_PDEATHSIG,SIGKILL,0,0,0)||getppid()!=parent)_exit(126);
    execv(argv[1],argv+1);_exit(127);
  }
  int st=0;pid_t r;do{r=waitpid(child,&st,0);}while(r<0&&errno==EINTR);
  if(r!=child){kill(child,SIGKILL);puts("PF398_SUPERVISOR_WAIT_FAILED");return 126;}
  if(WIFSIGNALED(st)){int s=WTERMSIG(st);printf("PF398_SUPERVISOR_CHILD_SIGNAL=%d\n",s);return 128+s;}
  if(WIFEXITED(st)){int e=WEXITSTATUS(st);printf("PF398_SUPERVISOR_CHILD_EXIT=%d\n",e);return e;}
  puts("PF398_SUPERVISOR_WAIT_STATE_UNEXPECTED");return 126;
}
