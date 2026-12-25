/* Fixed offline Wine PE/CMD guardian, no arbitrary guest commands.
 * Public Linux/NDK process lifecycle APIs only. Fail closed if unavailable. */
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
#include <time.h>
#include <unistd.h>
#include <fcntl.h>

static volatile sig_atomic_t cancelled;
static void stop_request(int sig){(void)sig;cancelled=1;}
static long long ms(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;return (long long)t.tv_sec*1000+t.tv_nsec/1000000;}
static void pause50(void){struct timespec t={0,50000000};while(nanosleep(&t,&t)&&errno==EINTR&&!cancelled){}}
static int append(char *dst,size_t n,const char *root,const char *suffix){int r=snprintf(dst,n,"%s/%s",root,suffix);return r>0&&(size_t)r<n;}
static int fixed(const char*p,int owner,int dir,int executable){
    struct stat st;char real[PATH_MAX];
    if(!p||p[0]!='/'||!realpath(p,real)||strcmp(real,p)||lstat(p,&st))return 0;
    if(owner&&st.st_uid!=getuid())return 0;
    if(dir)return S_ISDIR(st.st_mode)&&(st.st_mode&07777)==0700;
    return S_ISREG(st.st_mode)&&(!executable||(st.st_mode&S_IXUSR))&&(!owner||(st.st_mode&07777)==(executable?0700:0600));
}
static int env_eq(const char *key,const char *value){const char*v=getenv(key);return v&&!strcmp(v,value);}
static int children(pid_t *p,size_t max){
    char path[96],buf[8192];int k=snprintf(path,sizeof(path),"/proc/self/task/%ld/children",(long)getpid());
    if(k<0||(size_t)k>=sizeof(path))return -1;
    int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return -1;
    ssize_t n=read(fd,buf,sizeof(buf)-1);int saved=errno;close(fd);errno=saved;if(n<0||n==(ssize_t)sizeof(buf)-1)return -1;
    buf[n]=0;char*q=buf;size_t count=0;
    while(*q){
        while(*q==' '||*q=='\n'||*q=='\t')q++;
        if(!*q)break;
        char*end;errno=0;long v=strtol(q,&end,10);
        if(errno||end==q||v<=1||v>INT_MAX||count>=max)return -1;
        p[count++]=(pid_t)v;q=end;
    }
    return (int)count;
}
static void report_wait(const char*label,int status){
    if(WIFEXITED(status))printf("PF404_%s_NORMAL_EXIT=%d\n",label,WEXITSTATUS(status));
    else if(WIFSIGNALED(status))printf("PF404_%s_SIGNAL=%d\n",label,WTERMSIG(status));
    else printf("PF404_%s_WAIT_UNEXPECTED\n",label);
}
static int okay(int status){return WIFEXITED(status)&&WEXITSTATUS(status)==0;}
static pid_t spawn(char *const argv[],pid_t group){
    pid_t parent=getpid(),pid=fork();
    if(pid<0)return -1;
    if(!pid){
        if(getppid()!=parent||prctl(PR_SET_PDEATHSIG,SIGKILL,0,0,0)||getppid()!=parent)_exit(126);
        if(setpgid(0,group?group:0))_exit(126);
        signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);
        execv(argv[0],argv);_exit(127);
    }
    if(setpgid(pid,group?group:pid)&&errno!=EACCES&&errno!=ESRCH){kill(pid,SIGKILL);return -1;}
    return pid;
}
/* Wait specific process; no timeout, signal or failure is converted to success. */
static int wait_until(pid_t pid,int*status,long long deadline){
    for(;;){pid_t r=waitpid(pid,status,WNOHANG);if(r==pid)return 1;if(r<0&&errno!=EINTR)return -1;if(cancelled||ms()<0||ms()>=deadline)return 0;pause50();}
}
static int reap_all(long long deadline){
    for(;;){
        int st;pid_t p=waitpid(-1,&st,WNOHANG);
        if(p>0){report_wait("ADOPTED_CHILD",st);continue;}
        if(p<0&&errno==ECHILD)return 1;
        if(p<0&&errno!=EINTR)return 0;
        if(cancelled||ms()<0||ms()>=deadline)return 0;
        pause50();
    }
}
/* Kill only verified own children, and a group only while owned child membership
 * is verified. A subreaper adopts descendants even if they create a new group. */
static int cleanup(pid_t group){
    long long began=ms();if(began<0)return 0;
    for(;;){
        int st;pid_t r;
        while((r=waitpid(-1,&st,WNOHANG))>0)report_wait("CLEANUP_CHILD",st);
        if(r<0&&errno==ECHILD)return 1;
        pid_t p[512];int n=children(p,512);if(n<0)return 0;
        int sig=ms()-began<2000?SIGTERM:SIGKILL,hasgroup=0;
        for(int i=0;i<n;i++){
            r=waitpid(p[i],&st,WNOHANG);
            if(r==p[i]){report_wait("CLEANUP_CHILD",st);continue;}
            if(r==0){if(group>1&&getpgid(p[i])==group)hasgroup=1;kill(p[i],sig);}
        }
        if(hasgroup)kill(-group,sig);
        if(ms()-began>=8000)return 0;
        struct timespec delay={0,50000000};nanosleep(&delay,NULL);
    }
}
static int private_dir(const char*path){struct stat st;if(lstat(path,&st))return errno==ENOENT?0:-1;
    return S_ISDIR(st.st_mode)&&st.st_uid==getuid()&&(st.st_mode&07777)==0700?1:-1;}
static int socket_ready(const char*base,const char*dir,const char*path){
    int a=private_dir(base),b=private_dir(dir);if(a<0||b<0)return -1;if(!a||!b)return 0;
    struct stat st;if(lstat(path,&st))return errno==ENOENT?0:-1;
    return S_ISSOCK(st.st_mode)&&st.st_uid==getuid()?1:-1;
}
int main(int argc,char**argv){
    setvbuf(stdout,NULL,_IONBF,0);
    if(argc!=4||getuid()!=geteuid()||!fixed(argv[1],0,0,1)||strcmp(strrchr(argv[1],'/')+1,"libbox64.so")||!fixed(argv[2],1,1,0)||
       (strcmp(argv[3],"pe64")&&strcmp(argv[3],"cmd"))){puts("PF404_FIXED_INPUT_REJECTED");return 125;}
    char prefix[PATH_MAX],wine[PATH_MAX],ws[PATH_MAX],home[PATH_MAX],tmp[PATH_MAX],libs[PATH_MAX],unixlib[PATH_MAX],search[PATH_MAX*2],base[PATH_MAX],dir[PATH_MAX],sock[PATH_MAX];
    if(!append(prefix,sizeof(prefix),argv[2],"prefix")||!append(wine,sizeof(wine),argv[2],"wine-wow64/bin/wine")||
       !append(ws,sizeof(ws),argv[2],"wine-wow64/bin/wineserver")||!append(home,sizeof(home),argv[2],"home")||!append(tmp,sizeof(tmp),argv[2],"tmp")||
       !append(libs,sizeof(libs),argv[2],"guest-libs")||!append(unixlib,sizeof(unixlib),argv[2],"wine-wow64/lib/wine/x86_64-unix")||
       !fixed(prefix,1,1,0)||!fixed(wine,1,0,1)||!fixed(ws,1,0,1)||!fixed(home,1,1,0)||!fixed(tmp,1,1,0)){puts("PF404_FIXED_LAYOUT_REJECTED");return 125;}
    int n=snprintf(search,sizeof(search),"%s:%s",libs,unixlib);
    if(n<=0||(size_t)n>=sizeof(search)||!env_eq("WINEPREFIX",prefix)||!env_eq("HOME",home)||!env_eq("TMPDIR",tmp)||!env_eq("BOX64_LD_LIBRARY_PATH",search)||!env_eq("LC_ALL","C")||
       !env_eq("WINEDLLOVERRIDES","mscoree,mshtml=;dnsapi=;winex11.drv=")){puts("PF404_FIXED_ENV_REJECTED");return 125;}
    struct stat pre;if(lstat(prefix,&pre)||!append(base,sizeof(base),prefix,".wineserver")){puts("PF404_PREFIX_REJECTED");return 125;}
    n=snprintf(dir,sizeof(dir),"%s/server-%llx-%llx",base,(unsigned long long)pre.st_dev,(unsigned long long)pre.st_ino);
    if(n<=0||(size_t)n>=sizeof(dir)||!append(sock,sizeof(sock),dir,"socket")||socket_ready(base,dir,sock)!=0){puts("PF404_PREEXISTING_SOCKET_REJECTED");return 125;}
    struct sigaction sa;memset(&sa,0,sizeof(sa));sa.sa_handler=stop_request;sigemptyset(&sa.sa_mask);
    int is_sub=0;pid_t parent=getppid(),probe[512];
    const char*preflight=NULL;int probe_count=-1;
    if(sigaction(SIGTERM,&sa,NULL)||sigaction(SIGINT,&sa,NULL))preflight="signals";
    else if(prctl(PR_SET_PDEATHSIG,SIGTERM,0,0,0))preflight="parent_death";
    else if(getppid()!=parent)preflight="parent_changed";
    else if(prctl(PR_SET_CHILD_SUBREAPER,1,0,0,0))preflight="subreaper_set";
    else if(prctl(PR_GET_CHILD_SUBREAPER,&is_sub,0,0,0)||is_sub!=1)preflight="subreaper_get";
    else if((probe_count=children(probe,512))!=0)preflight="own_children_inventory";
    if(preflight){printf("PF404_LIFECYCLE_PREFLIGHT_STAGE=%s errno=%d children_count=%d\n",preflight,errno,probe_count);puts("PF404_LIFECYCLE_PREFLIGHT_REJECTED");return 126;}
    puts("PF404_LIFECYCLE_PREFLIGHT_OK");
    char*server_args[]={argv[1],ws,"-f","-p10",NULL};
    char*cmd_args[]={argv[1],wine,"C:\\windows\\system32\\cmd.exe","/d","/c","echo","PF403_WINDOWS_CMD_OK",NULL};
    char*pe_args[]={argv[1],wine,"C:\\pf401.exe",NULL};
    char*drain_args[]={argv[1],ws,"-w",NULL};
    pid_t group=spawn(server_args,0);int passed=0,st,server_reaped=0;const char*failure="server_spawn";
    if(group<0)goto done;
    long long deadline=ms()+20000;failure="server_socket";
    while(!cancelled&&ms()>=0&&ms()<deadline){
        int ready=socket_ready(base,dir,sock);if(ready==1)break;if(ready<0)goto done;
        pid_t r=waitpid(group,&st,WNOHANG);if(r==group){report_wait("SERVER",st);server_reaped=1;goto done;}if(r<0&&errno!=EINTR)goto done;
        pause50();
    }
    if(cancelled||socket_ready(base,dir,sock)!=1)goto done;
    puts("PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK");
    failure="client_spawn";if(cancelled)goto done;
    pid_t client=spawn(!strcmp(argv[3],"pe64")?pe_args:cmd_args,group);if(client<0)goto done;
    failure="client_exit";
    if(wait_until(client,&st,ms()+120000)!=1)goto done;
    report_wait("CLIENT",st);if(!okay(st))goto done;
    failure="server_exit";
    if(!server_reaped){if(wait_until(group,&st,ms()+50000)!=1)goto done;report_wait("SERVER",st);server_reaped=1;if(!okay(st))goto done;}
    failure="descendants";
    if(!reap_all(ms()+20000))goto done;
    if(socket_ready(base,dir,sock)!=0)goto done;
    puts("PF404_SERVER_SOCKET_ABSENT_DESCENDANTS_ZERO");
    failure="drain";if(cancelled)goto done;
    pid_t drain=spawn(drain_args,0);if(drain<0)goto done;
    group=drain;
    if(wait_until(drain,&st,ms()+10000)!=1)goto done;
    report_wait("DRAIN",st);if(!okay(st)||!reap_all(ms()+3000)||socket_ready(base,dir,sock)!=0)goto done;
    passed=1;
done:
    if(!passed)printf("PF404_SESSION_FAILED_STAGE=%s\n",cancelled?"cancelled":failure);
    int clean=cleanup(group);
    printf("PF404_CLEANUP_DESCENDANTS_ZERO=%d\n",clean);
    printf("PF404_FINAL_SOCKET_ABSENT=%d\n",socket_ready(base,dir,sock)==0);
    if(passed&&clean&&!cancelled&&socket_ready(base,dir,sock)==0){puts("PF404_FIXED_SESSION_NORMAL_COMPLETE");return 0;}
    return 1;
}
