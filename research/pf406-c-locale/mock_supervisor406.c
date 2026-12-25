/* Host-only true pthread and process-creation restriction controls. */
#define _GNU_SOURCE
#include <pthread.h>
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static void* worker(void*p){return p;}
int main(int argc,char**argv){
    if(argc!=3)return 125;
    errno=0;if(fork()!=-1||errno!=EPERM)return 91;
    errno=0;if(setsid()!=-1||errno!=EPERM)return 92;
    pthread_t t;void*ret=NULL;int v=7;
    if(pthread_create(&t,NULL,worker,&v)||pthread_join(t,&ret)||ret!=&v)return 93;
    puts("PF406_HOST_FORK_DENIED_THREAD_PASSED");fflush(stdout);
    if(!strcmp(argv[2],"positive"))return 0;
    if(!strcmp(argv[2],"utf8"))abort();
    if(!strcmp(argv[2],"thread"))for(;;)pause();
    return 125;
}
