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
#include <linux/wait.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stddef.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <arpa/inet.h>
int pf405_filter(void);
int pf405_protect(int anchor,int guardian);
static pid_t anchor=-1;
static int anchor_control=-1;
static int adopted_bad=0;
static int status_fd=-1;
static uint32_t clean_flags=0;
static int server_status=-1,client_status=-1,drain_status=-1;
static unsigned adopted_reaped=0,cleanup_reaped=0;

static volatile sig_atomic_t cancelled;
static void stop_request(int sig){(void)sig;cancelled=1;}
static long long ms(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;return (long long)t.tv_sec*1000+t.tv_nsec/1000000;}
/* Fixed local status channel only. No guest input, no network, no policy changes. */
static int status_connect(const char *name,pid_t parent){
    const char *prefix="pf408-";size_t len=strlen(name);
    if(len!=38||strncmp(name,prefix,6)||parent<=1||getppid()!=parent)return 0;
    for(size_t i=6;i<len;i++)if(!((name[i]>='0'&&name[i]<='9')||(name[i]>='a'&&name[i]<='f')))return 0;
    int fd=socket(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);if(fd<0)return 0;
    struct sockaddr_un a;memset(&a,0,sizeof(a));a.sun_family=AF_UNIX;memcpy(a.sun_path+1,name,len);
    int r=connect(fd,(struct sockaddr*)&a,(socklen_t)(offsetof(struct sockaddr_un,sun_path)+1+len));
    if(r<0&&errno==EINPROGRESS){struct pollfd q={.fd=fd,.events=POLLOUT};int e=0;socklen_t n=sizeof(e);
        if(poll(&q,1,3000)!=1||getsockopt(fd,SOL_SOCKET,SO_ERROR,&e,&n)||e){close(fd);return 0;}}
    else if(r<0){close(fd);return 0;}
    struct ucred u;socklen_t n=sizeof(u);memset(&u,0,sizeof(u));
    if(getsockopt(fd,SOL_SOCKET,SO_PEERCRED,&u,&n)||n!=sizeof(u)||u.uid!=getuid()||u.pid!=parent||getppid()!=parent){close(fd);return 0;}
    status_fd=fd;return 1;
}
static void status_close(void){if(status_fd>=0){close(status_fd);status_fd=-1;}}
/* Before any guest/anchor, exclusive stdout identifies this ProcessBuilder
 * child. The authenticated parent must acknowledge exactly the nonce once,
 * then half-close its write side. No descendant inherits the control FD. */
static int status_handshake(const char *name,pid_t parent){
    if(status_fd<0||getppid()!=parent||cancelled)return 0;
    char expected[64];int len=snprintf(expected,sizeof(expected),"PF410_ACK %s\n",name);
    if(len!=49||printf("PF410_HELLO pid=%ld parent=%ld uid=%lu token=%s\n",
       (long)getpid(),(long)parent,(unsigned long)getuid(),name)<0||ferror(stdout))return 0;
    unsigned char buf[64];size_t got=0;long long began=ms();if(began<0)return 0;
    for(;;){
        long long now=ms();
        if(now<0||now-began>=5000||cancelled||getppid()!=parent)return 0;
        ssize_t n=recv(status_fd,buf+got,(size_t)len+1-got,0);
        if(n>0){got+=(size_t)n;if(got>(size_t)len||memcmp(buf,expected,got))return 0;continue;}
        if(n==0)return got==(size_t)len && !memcmp(buf,expected,got) && !cancelled && getppid()==parent;
        if(errno==EINTR)continue;
        if(errno!=EAGAIN&&errno!=EWOULDBLOCK)return 0;
        struct pollfd q={.fd=status_fd,.events=POLLIN};int r=poll(&q,1,100);
        if(r<0&&errno!=EINTR)return 0;
    }
}
static int status_terminal(pid_t parent,int result,int socket_absent){
    /* Network byte order; exact 64-byte record: eight-byte magic + 14 u32s.
     * Linux raw wait status, UINT32_MAX if not observed. No path or guest bytes. */
    unsigned char packet[64];memcpy(packet,"PF408ST1",8);
    uint32_t fields[14]={1,64,(uint32_t)getpid(),(uint32_t)parent,(uint32_t)getuid(),
        (uint32_t)result,clean_flags,(uint32_t)socket_absent,(uint32_t)client_status,
        (uint32_t)server_status,(uint32_t)drain_status,adopted_reaped,cleanup_reaped,
        (uint32_t)((adopted_bad?1:0)|(cancelled?2:0)|(ferror(stdout)?4:0))};
    for(size_t i=0;i<14;i++){uint32_t n=htonl(fields[i]);memcpy(packet+8+4*i,&n,4);}
    if(status_fd<0||clean_flags!=3||getppid()!=parent)return 0;
    size_t sent=0;long long began=ms();if(began<0)return 0;
    while(sent<sizeof(packet)){
        ssize_t n=send(status_fd,packet+sent,sizeof(packet)-sent,MSG_NOSIGNAL);
        if(n>0){sent+=(size_t)n;continue;}
        if(n<0&&errno==EINTR&&ms()-began<3000)continue;
        if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK)&&ms()-began<3000){struct pollfd q={.fd=status_fd,.events=POLLOUT};if(poll(&q,1,100)>0)continue;}
        return 0;
    }
    return shutdown(status_fd,SHUT_WR)==0;
}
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
/* Private session prevents unrelated process-group membership. The unreaped
 * anchor reserves its PID/PGID until the last group signal. It owns the
 * read side of a close-on-exec pipe: guardian death closes the sole writer,
 * and the anchor kills its own group, including itself. */
static int anchor_start(void){
    if(setsid()!=getpid()||getsid(0)!=getpid())return 0;
    int c[2],r[2];
    if(pipe2(c,O_CLOEXEC))return 0;
    if(pipe2(r,O_CLOEXEC)){close(c[0]);close(c[1]);return 0;}
    pid_t p=fork();
    if(p==0){
        status_close();signal(SIGPIPE,SIG_DFL);
        close(c[1]);close(r[0]);
        if(setpgid(0,0)||getpgrp()!=getpid())_exit(126);
        signal(SIGTERM,SIG_IGN);signal(SIGINT,SIG_IGN);signal(SIGHUP,SIG_IGN);
        char ready='R';if(write(r[1],&ready,1)!=1)_exit(126);close(r[1]);
        char cmd;ssize_t n;
        do n=read(c[0],&cmd,1);while(n<0&&errno==EINTR);
        /* EOF, unexpected data or read error: fail closed, kill own group. */
        kill(-getpgrp(),SIGKILL);_exit(126);
    }
    close(c[0]);close(r[1]);
    if(p<0){close(c[1]);close(r[0]);return 0;}
    anchor=p;anchor_control=c[1];
    struct pollfd q={.fd=r[0],.events=POLLIN};
    int n=poll(&q,1,3000);char b=0;ssize_t m=n==1?read(r[0],&b,1):-1;close(r[0]);
    if(m!=1||b!='R'||getpgid(p)!=p||getsid(p)!=getpid())return 0;
    puts("PF405_PRIVATE_SESSION_ANCHOR_READY");return 1;
}
static int anchor_owned(void){
    siginfo_t u;memset(&u,0,sizeof(u));
    if(anchor<=1||waitid(P_PID,(id_t)anchor,&u,WEXITED|WNOHANG|WNOWAIT|__WALL))return 0;
    /* WNOWAIT verifies own unreaped child even if already a zombie. */
    return !u.si_pid||u.si_pid==anchor;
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
        status_close();signal(SIGPIPE,SIG_DFL);
        if(getppid()!=parent||prctl(PR_SET_PDEATHSIG,SIGKILL,0,0,0)||getppid()!=parent)_exit(126);
        if(anchor_control>=0)close(anchor_control);
        if(group!=anchor||setpgid(0,group)||getpgrp()!=group||getsid(0)!=parent)_exit(126);
        if(pf405_filter()||pf405_protect(anchor,parent)){printf("PF405_INHERITED_SCOPE_REJECTED errno=%d\n",errno);_exit(126);}
        puts("PF405_INHERITED_SCOPE_ACTIVE");
        signal(SIGTERM,SIG_DFL);signal(SIGINT,SIG_DFL);
        execv(argv[0],argv);_exit(127);
    }
    if(group!=anchor||(setpgid(pid,group)&&errno!=EACCES&&errno!=ESRCH)){kill(pid,SIGKILL);return -1;}
    return pid;
}
/* Wait specific process; no timeout, signal or failure is converted to success. */
static int wait_until(pid_t pid,int*status,long long deadline){
    for(;;){pid_t r=waitpid(pid,status,WNOHANG);if(r==pid)return 1;if(r<0&&errno!=EINTR)return -1;if(cancelled||ms()<0||ms()>=deadline)return 0;pause50();}
}
/* Harvest completed children without ever reaping the anchor early. A
 * running anchor means ECHILD is only asserted after final group kill. */
static int harvest(void){
    for(;;){
        siginfo_t u;memset(&u,0,sizeof(u));
        if(waitid(P_ALL,0,&u,WEXITED|WNOHANG|WNOWAIT|__WALL))return 0;
        if(!u.si_pid)return 1;
        if(u.si_pid==anchor)return 0;
        int st;pid_t p=waitpid(u.si_pid,&st,WNOHANG);
        if(p!=u.si_pid)return 0;
        adopted_reaped++;report_wait("ADOPTED_CHILD",st);if(!okay(st))adopted_bad=1;
    }
}
static int cleanup(int normal){
    long long began=ms();if(began<0||!anchor_owned())return 0;
    /* For failure request graceful group-wide termination; anchor ignores it.
     * For success give remaining native children time to exit naturally. */
    if(!normal&&kill(-anchor,SIGTERM)&&errno!=ESRCH)return 0;
    while(ms()-began<2000){if(!harvest())break;struct timespec delay={0,50000000};nanosleep(&delay,NULL);}
    if(!anchor_owned())return 0;
    /* Anchor is still an owned unreaped child, so numeric group cannot be
     * recycled. No unconfined descendant can have left the private session. */
    if(kill(-anchor,SIGKILL)&&errno!=ESRCH)return 0;
    if(anchor_control>=0){close(anchor_control);anchor_control=-1;}
    began=ms();int saw_anchor=0;
    for(;;){
        int st;pid_t p=waitpid(-1,&st,WNOHANG|__WALL);
        if(p>0){
            if(p==anchor){saw_anchor=1;clean_flags|=1;if(!WIFSIGNALED(st)||WTERMSIG(st)!=SIGKILL)adopted_bad=1;puts("PF405_ANCHOR_REAPED");}
            else {cleanup_reaped++;report_wait("CLEANUP_CHILD",st);if(!okay(st))adopted_bad=1;}
            continue;
        }
        if(p<0&&errno==ECHILD){clean_flags|=2;return saw_anchor;}
        if(p<0&&errno!=EINTR)return 0;
        if(ms()<0||ms()-began>=8000)return 0;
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
    if(argc!=6||getuid()!=geteuid()||!fixed(argv[1],0,0,1)||strcmp(strrchr(argv[1],'/')+1,"libbox64.so")||!fixed(argv[2],1,1,0)||
       (strcmp(argv[3],"pe64")&&strcmp(argv[3],"cmd"))){puts("PF404_FIXED_INPUT_REJECTED");return 125;}
    char prefix[PATH_MAX],wine[PATH_MAX],ws[PATH_MAX],home[PATH_MAX],tmp[PATH_MAX],libs[PATH_MAX],unixlib[PATH_MAX],search[PATH_MAX*2],base[PATH_MAX],dir[PATH_MAX],sock[PATH_MAX];
    if(!append(prefix,sizeof(prefix),argv[2],"prefix")||!append(wine,sizeof(wine),argv[2],"wine-wow64/bin/wine")||
       !append(ws,sizeof(ws),argv[2],"wine-wow64/bin/wineserver")||!append(home,sizeof(home),argv[2],"home")||!append(tmp,sizeof(tmp),argv[2],"tmp")||
       !append(libs,sizeof(libs),argv[2],"guest-libs")||!append(unixlib,sizeof(unixlib),argv[2],"wine-wow64/lib/wine/x86_64-unix")||
       !fixed(prefix,1,1,0)||!fixed(wine,1,0,1)||!fixed(ws,1,0,1)||!fixed(home,1,1,0)||!fixed(tmp,1,1,0)){puts("PF404_FIXED_LAYOUT_REJECTED");return 125;}
    int n=snprintf(search,sizeof(search),"%s:%s",libs,unixlib);
    if(n<=0||(size_t)n>=sizeof(search)||!env_eq("WINEPREFIX",prefix)||!env_eq("HOME",home)||!env_eq("TMPDIR",tmp)||!env_eq("BOX64_LD_LIBRARY_PATH",search)||!env_eq("LC_ALL","C")||
       !env_eq("WINEDLLOVERRIDES","mscoree,mshtml=;dnsapi=;winex11.drv=;winemenubuilder.exe=")){puts("PF404_FIXED_ENV_REJECTED");return 125;}
    struct stat pre;if(lstat(prefix,&pre)||!append(base,sizeof(base),prefix,".wineserver")){puts("PF404_PREFIX_REJECTED");return 125;}
    n=snprintf(dir,sizeof(dir),"%s/server-%llx-%llx",base,(unsigned long long)pre.st_dev,(unsigned long long)pre.st_ino);
    if(n<=0||(size_t)n>=sizeof(dir)||!append(sock,sizeof(sock),dir,"socket")||socket_ready(base,dir,sock)!=0){puts("PF404_PREEXISTING_SOCKET_REJECTED");return 125;}
    struct sigaction sa;memset(&sa,0,sizeof(sa));sa.sa_handler=stop_request;sigemptyset(&sa.sa_mask);
    struct sigaction ignore;memset(&ignore,0,sizeof(ignore));ignore.sa_handler=SIG_IGN;sigemptyset(&ignore.sa_mask);
    int is_sub=0,probe_status;pid_t parent=getppid();
    const char*preflight=NULL;int probe_count=-1;
    char parent_text[32];int pn=snprintf(parent_text,sizeof(parent_text),"%ld",(long)parent);
    if(pn<=0||(size_t)pn>=sizeof(parent_text)||strcmp(argv[5],parent_text))preflight="status_parent";
    else if(sigaction(SIGTERM,&sa,NULL)||sigaction(SIGINT,&sa,NULL)||sigaction(SIGPIPE,&ignore,NULL))preflight="signals";
    else if(prctl(PR_SET_PDEATHSIG,SIGTERM,0,0,0))preflight="parent_death";
    else if(getppid()!=parent)preflight="parent_changed";
    else if(prctl(PR_SET_DUMPABLE,0,0,0,0)||prctl(PR_GET_DUMPABLE,0,0,0,0)!=0)preflight="guardian_nondumpable";
    else if(prctl(PR_SET_CHILD_SUBREAPER,1,0,0,0))preflight="subreaper_set";
    else if(prctl(PR_GET_CHILD_SUBREAPER,&is_sub,0,0,0)||is_sub!=1)preflight="subreaper_get";
    else if(waitpid(-1,&probe_status,WNOHANG|__WALL)!=-1||errno!=ECHILD)preflight="own_children_kernel_wait";
    else if(!status_connect(argv[4],parent))preflight="status_peer";
    else if(!status_handshake(argv[4],parent))preflight="status_ack";
    else {probe_count=0;if(!anchor_start())preflight="private_session_anchor";}
    if(preflight){if(anchor>1){if(anchor_control>=0){close(anchor_control);anchor_control=-1;}kill(anchor,SIGKILL);waitpid(anchor,NULL,0);}printf("PF404_LIFECYCLE_PREFLIGHT_STAGE=%s errno=%d children_count=%d\n",preflight,errno,probe_count);puts("PF404_LIFECYCLE_PREFLIGHT_REJECTED");status_close();return 126;}
    puts("PF404_LIFECYCLE_PREFLIGHT_OK");
    char*server_args[]={argv[1],ws,"-f","-p10",NULL};
    char*cmd_args[]={argv[1],wine,"C:\\windows\\system32\\cmd.exe","/d","/c","echo","PF403_WINDOWS_CMD_OK",NULL};
    char*pe_args[]={argv[1],wine,"C:\\pf401.exe",NULL};
    char*drain_args[]={argv[1],ws,"-w",NULL};
    pid_t group=spawn(server_args,anchor);int passed=0,st,server_reaped=0;const char*failure="server_spawn";
    if(group<0)goto done;
    long long deadline=ms()+20000;failure="server_socket";
    while(!cancelled&&ms()>=0&&ms()<deadline){
        int ready=socket_ready(base,dir,sock);if(ready==1)break;if(ready<0)goto done;
        pid_t r=waitpid(group,&st,WNOHANG);if(r==group){server_status=st;report_wait("SERVER",st);server_reaped=1;goto done;}if(r<0&&errno!=EINTR)goto done;
        pause50();
    }
    if(cancelled||socket_ready(base,dir,sock)!=1)goto done;
    puts("PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK");
    failure="client_spawn";if(cancelled)goto done;
    pid_t client=spawn(!strcmp(argv[3],"pe64")?pe_args:cmd_args,anchor);if(client<0)goto done;
    failure="client_exit";
    if(wait_until(client,&st,ms()+120000)!=1)goto done;
    client_status=st;report_wait("CLIENT",st);if(!okay(st))goto done;
    failure="server_exit";
    if(!server_reaped){if(wait_until(group,&st,ms()+50000)!=1)goto done;server_status=st;report_wait("SERVER",st);server_reaped=1;if(!okay(st))goto done;}
    failure="descendants";
    if(!harvest()||adopted_bad)goto done;
    if(socket_ready(base,dir,sock)!=0)goto done;
    puts("PF405_SERVER_SOCKET_ABSENT_BEFORE_DRAIN");
    failure="drain";if(cancelled)goto done;
    pid_t drain=spawn(drain_args,anchor);if(drain<0)goto done;
    if(wait_until(drain,&st,ms()+10000)!=1)goto done;
    drain_status=st;report_wait("DRAIN",st);if(!okay(st)||!harvest()||adopted_bad||socket_ready(base,dir,sock)!=0)goto done;
    passed=1;
done:
    if(!passed)printf("PF404_SESSION_FAILED_STAGE=%s\n",cancelled?"cancelled":failure);
    int clean=cleanup(passed);
    printf("PF404_CLEANUP_DESCENDANTS_ZERO=%d\n",clean);
    printf("PF404_FINAL_SOCKET_ABSENT=%d\n",socket_ready(base,dir,sock)==0);
    if(clean&&socket_ready(base,dir,sock)==0)puts("PF404_SERVER_SOCKET_ABSENT_DESCENDANTS_ZERO");
    int absent=socket_ready(base,dir,sock)==0;
    int result=(passed&&clean&&!adopted_bad&&!cancelled&&absent&&!ferror(stdout))?0:1;
    if(result==0){puts("PF404_FIXED_SESSION_NORMAL_COMPLETE");if(ferror(stdout))result=1;}
    if(!status_terminal(parent,result,absent))result=1;
    status_close();return result;
}
