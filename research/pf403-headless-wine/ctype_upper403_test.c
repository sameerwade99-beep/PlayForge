#define _GNU_SOURCE
#include <assert.h>
#include <ctype.h>
#include <locale.h>
#include <pthread.h>
#include <stdint.h>
#include <signal.h>
#include <stdio.h>
#include <sys/wait.h>
#include <unistd.h>
#include "glibc_compat399.h"
extern const int32_t **pf403_ctype_toupper_loc(void);
static const int32_t **main_slot;
static void *thread_test(void *p){
    (void)p;assert(pf403_ctype_toupper_loc()!=main_slot);assert((*pf403_ctype_toupper_loc())['a']=='A');return NULL;
}
static void reject(int thread_local){
    pid_t p=fork();assert(p>=0);
    if(!p){if(thread_local){locale_t loc=newlocale(LC_CTYPE_MASK,"C",0);assert(loc);assert(uselocale(loc));}else{assert(setlocale(LC_CTYPE,"C.UTF-8"));}
        pf403_ctype_toupper_loc();_exit(99);}
    int st;assert(waitpid(p,&st,0)==p);assert(WIFSIGNALED(st)&&WTERMSIG(st)==SIGABRT);
}
int main(void){
    assert(setlocale(LC_CTYPE,"C"));main_slot=pf403_ctype_toupper_loc();
    for(int x=-128;x<256;x++)assert((*main_slot)[x]==(*__ctype_toupper_loc())[x]);
    pthread_t t;assert(!pthread_create(&t,NULL,thread_test,NULL));assert(!pthread_join(t,NULL));
    reject(0);reject(1);
    puts("PF403_REAL_GLIBC_384_UPPER_INDICES_TLS_AND_UNSUPPORTED_LOCALE_OK");
}
