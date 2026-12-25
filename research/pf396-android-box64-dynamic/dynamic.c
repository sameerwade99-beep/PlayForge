/* Android Box64 next-boundary probe: x86-64 dynamic ELF, TLS/pthread, exact
 * local DSO and process/AF_UNIX socketpair only. No network or Wine. This is
 * an inert fixed probe, not arbitrary execution. */
#define _POSIX_C_SOURCE 200809L
#include <dlfcn.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
static __thread uint64_t tls;
struct data {uint64_t seed, result;};
static void *worker(void *p){struct data*d=p;tls=d->seed;for(int i=0;i<100000;i++)tls=tls*UINT64_C(6364136223846793005)+1;d->result=tls;return 0;}
static uint64_t expected(uint64_t x){for(int i=0;i<100000;i++)x=x*UINT64_C(6364136223846793005)+1;return x;}
static int fail(const char*s){puts(s);return 1;}
int main(int argc,char**argv){
  alarm(15);
  if(argc!=2)return fail("PF396_X86_DYNAMIC_BAD_ARGUMENT");
  puts("PF396_X86_DYNAMIC_BEGIN");fflush(stdout);
  struct data a={17,0},b={29,0};pthread_t t,u;tls=71;
  if(pthread_create(&t,0,worker,&a)||pthread_create(&u,0,worker,&b)||pthread_join(t,0)||pthread_join(u,0)||tls!=71||a.result!=expected(17)||b.result!=expected(29))return fail("PF396_X86_DYNAMIC_TLS_PTHREAD_FAILED");
  puts("PF396_X86_DYNAMIC_TLS_PTHREAD_OK");fflush(stdout);
  void *h=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!h)return fail("PF396_X86_DYNAMIC_DSO_OPEN_FAILED");
  uint64_t (*f)(uint64_t)=0;*(void**)(&f)=dlsym(h,"pf396_transform");
  if(!f||f(UINT64_C(0x0123456789abcdef))!=UINT64_C(0xfedcba9876543210)||dlclose(h))return fail("PF396_X86_DYNAMIC_DSO_SYMBOL_FAILED");
  puts("PF396_X86_DYNAMIC_DSO_OK");fflush(stdout);
  /* Separate private ordinary data mapping, never execute allocated memory. */
  char path[]="pf396-data-XXXXXX";int fd=mkstemp(path);
  if(fd<0||unlink(path)||ftruncate(fd,4096))return fail("PF396_X86_DYNAMIC_DATA_OPEN_FAILED");
  uint8_t *m=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
  if(m==MAP_FAILED)return fail("PF396_X86_DYNAMIC_DATA_MAP_FAILED");
  m[0]=0x5a;m[4095]=0xa5;
  if(msync(m,4096,MS_SYNC)||mprotect(m,4096,PROT_READ)||m[0]!=0x5a||m[4095]!=0xa5||munmap(m,4096)||close(fd))return fail("PF396_X86_DYNAMIC_DATA_VERIFY_FAILED");
  puts("PF396_X86_DYNAMIC_DATA_MAP_OK");fflush(stdout);
  int s[2];if(socketpair(AF_UNIX,SOCK_STREAM,0,s))return fail("PF396_X86_DYNAMIC_IPC_SOCKET_FAILED");
  pid_t child=fork();if(child<0)return fail("PF396_X86_DYNAMIC_FORK_FAILED");
  if(!child){close(s[0]);char c=0;int ok=read(s[1],&c,1)==1&&c=='Q'&&write(s[1],"A",1)==1;close(s[1]);_exit(ok?0:2);}
  close(s[1]);char c=0;int st=0;
  if(write(s[0],"Q",1)!=1||read(s[0],&c,1)!=1||c!='A'||close(s[0])||waitpid(child,&st,0)!=child||!WIFEXITED(st)||WEXITSTATUS(st))return fail("PF396_X86_DYNAMIC_IPC_FAILED");
  puts("PF396_X86_DYNAMIC_FORK_UNIX_IPC_OK");puts("PF396_X86_DYNAMIC_COMPLETE");return 0;
}
