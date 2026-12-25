/* PF406 tiny fixed ctype diagnostic: no guest child processes, thread-only
 * clone and additional inherited confinement. Public Linux/NDK APIs only. */
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <signal.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <linux/wait.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <linux/audit.h>
#include <linux/sched.h>
#include <unistd.h>
int pf405_filter(void);
#if defined(__aarch64__)
#define PF_ARCH AUDIT_ARCH_AARCH64
#elif defined(__x86_64__) && !defined(__ILP32__)
#define PF_ARCH AUDIT_ARCH_X86_64
#else
#error unsupported architecture
#endif
#define DENY(n,e) BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(n),0,1),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|(e))
static int no_processes(void){
    struct sock_filter b[]={
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
       BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,PF_ARCH,1,0),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
#if defined(__x86_64__)
       BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,0x40000000U,0,1),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
#endif
#ifdef SYS_fork
       DENY(SYS_fork,EPERM),
#endif
#ifdef SYS_vfork
       DENY(SYS_vfork,EPERM),
#endif
#ifdef SYS_clone3
       DENY(SYS_clone3,ENOSYS),
#endif
       BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,SYS_clone,0,3),
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,args[0])),
       BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,CLONE_THREAD,1,0),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW),
    };
    struct sock_fprog p={.len=(unsigned short)(sizeof(b)/sizeof(*b)),.filter=b};
    return prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p);
}
static volatile sig_atomic_t cancelled;
static void stop(int sig){(void)sig;cancelled=1;}
static int fixed(const char*p,int owner,int dir,int executable){
    struct stat st;char real[PATH_MAX];
    if(!p||p[0]!='/'||!realpath(p,real)||strcmp(real,p)||lstat(p,&st))return 0;
    if(owner&&st.st_uid!=getuid())return 0;
    if(dir)return S_ISDIR(st.st_mode)&&(st.st_mode&07777)==0700;
    return S_ISREG(st.st_mode)&&(!executable||(st.st_mode&S_IXUSR))&&(!owner||(st.st_mode&07777)==0700);
}
static int eq(const char*k,const char*v){const char*s=getenv(k);return s&&!strcmp(s,v);}
int main(int argc,char**argv){
    setvbuf(stdout,NULL,_IONBF,0);
    if(argc!=4||getuid()!=geteuid()||!fixed(argv[1],0,0,1)||strcmp(strrchr(argv[1],'/')+1,"libbox64.so")||!fixed(argv[2],1,1,0)||
       (strcmp(argv[3],"positive")&&strcmp(argv[3],"utf8")&&strcmp(argv[3],"thread"))||(!eq("LC_ALL","C")&&!eq("LC_ALL","POSIX"))){puts("PF406_SUPERVISOR_INPUT_REJECTED");return 125;}
    char exe[PATH_MAX],home[PATH_MAX],tmp[PATH_MAX];int n=snprintf(exe,sizeof(exe),"%s/guest-ctype406",argv[2]),h=snprintf(home,sizeof(home),"%s/home",argv[2]),t=snprintf(tmp,sizeof(tmp),"%s/tmp",argv[2]);
    if(n<=0||(size_t)n>=sizeof(exe)||h<=0||(size_t)h>=sizeof(home)||t<=0||(size_t)t>=sizeof(tmp)||!fixed(exe,1,0,1)||!fixed(home,1,1,0)||!fixed(tmp,1,1,0)||!eq("HOME",home)||!eq("TMPDIR",tmp)){puts("PF406_SUPERVISOR_LAYOUT_REJECTED");return 125;}
    struct sigaction sa;memset(&sa,0,sizeof(sa));sa.sa_handler=stop;sigemptyset(&sa.sa_mask);
    pid_t parent=getppid();int st;
    if(sigaction(SIGTERM,&sa,NULL)||sigaction(SIGINT,&sa,NULL)||prctl(PR_SET_PDEATHSIG,SIGTERM,0,0,0)||getppid()!=parent||
       waitpid(-1,&st,WNOHANG|__WALL)!=-1||errno!=ECHILD){puts("PF406_SUPERVISOR_LIFECYCLE_REJECTED");return 126;}
    pid_t me=getpid(),child=fork();
    if(child<0){puts("PF406_SUPERVISOR_FORK_FAILED");return 126;}
    if(!child){
        if(getppid()!=me||prctl(PR_SET_PDEATHSIG,SIGKILL,0,0,0)||getppid()!=me)_exit(126);
        struct rlimit core={0,0};if(setrlimit(RLIMIT_CORE,&core))_exit(126);
        if(pf405_filter()||no_processes()){printf("PF406_SCOPE_REJECTED errno=%d\n",errno);_exit(126);}
        puts("PF406_SCOPE_THREAD_ONLY_ACTIVE");
        signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);
        char *const args[]={argv[1],exe,argv[3],NULL};execv(argv[1],args);_exit(127);
    }
    pid_t r;
    for(;;){if(cancelled)kill(child,SIGKILL);r=waitpid(child,&st,0);if(r==child)break;if(r<0&&errno==EINTR)continue;kill(child,SIGKILL);puts("PF406_WAIT_FAILED");return 126;}
    int st2;pid_t nochild=waitpid(-1,&st2,WNOHANG|__WALL);
    if(nochild!=-1||errno!=ECHILD){puts("PF406_DESCENDANT_INVARIANT_FAILED");return 126;}
    puts("PF406_KERNEL_NO_CHILDREN");
    if(cancelled){puts("PF406_SUPERVISOR_CANCELLED");return 126;}
    if(WIFSIGNALED(st)){int s=WTERMSIG(st);printf("PF406_SUPERVISOR_CHILD_SIGNAL=%d\n",s);return 128+s;}
    if(WIFEXITED(st)){int e=WEXITSTATUS(st);printf("PF406_SUPERVISOR_CHILD_EXIT=%d\n",e);return e;}
    puts("PF406_WAIT_UNEXPECTED");return 126;
}
