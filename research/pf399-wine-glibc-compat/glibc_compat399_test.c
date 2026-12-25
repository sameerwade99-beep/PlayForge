#define _GNU_SOURCE
#include <assert.h>
#include <ctype.h>
#include <errno.h>
#include <locale.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#include "glibc_compat399.h"
static const uint16_t **main_b;
static const int32_t **main_lower;
static int *main_errno;
static void *thread_test(void *unused){
    (void)unused;
    assert(pf399_ctype_b_loc()!=main_b);
    assert(pf399_ctype_tolower_loc()!=main_lower);
    assert(pf399_errno_location()!=main_errno);
    assert(pf399_errno_location()==&errno);
    *pf399_errno_location()=EDOM;
    assert(errno==EDOM);
    return NULL;
}
static void reject(int mode,const char *expected){
    int p[2];assert(pipe(p)==0);
    pid_t pid=fork();assert(pid>=0);
    if(!pid){
        close(p[0]);assert(dup2(p[1],STDERR_FILENO)==STDERR_FILENO);close(p[1]);
        if(mode==0)pf399_assert_fail("1==0","synthetic.c",42,"selftest");
        if(mode==1){assert(setlocale(LC_CTYPE,"C.UTF-8"));assert(!pf399_is_c_global_locale());pf399_ctype_b_loc();}
        if(mode==2){locale_t loc=newlocale(LC_CTYPE_MASK,"C",0);assert(loc);assert(uselocale(loc));assert(!pf399_is_c_global_locale());pf399_ctype_tolower_loc();}
        _exit(99);
    }
    close(p[1]);char buf[1024];size_t total=0;ssize_t n;
    while((n=read(p[0],buf+total,sizeof(buf)-1-total))>0)total+=(size_t)n;
    assert(n==0);buf[total]=0;close(p[0]);
    int st;assert(waitpid(pid,&st,0)==pid);assert(WIFSIGNALED(st)&&WTERMSIG(st)==SIGABRT);assert(strstr(buf,expected));
}
int main(void){
    assert(setlocale(LC_CTYPE,"C"));assert(pf399_is_c_global_locale());
    main_b=pf399_ctype_b_loc();main_lower=pf399_ctype_tolower_loc();main_errno=pf399_errno_location();
    assert(main_errno==&errno);
    int mismatch=0;
    for(int x=-128;x<256;x++){
        uint16_t actual=(*main_b)[x],expected=(*__ctype_b_loc())[x];
        int32_t al=(*main_lower)[x],el=(*__ctype_tolower_loc())[x];
        if(actual!=expected||al!=el){fprintf(stderr,"CTYPE mismatch x=%d b=%04x expected=%04x lower=%d expected=%d\n",x,actual,expected,al,el);mismatch++;}
    }
    assert(!mismatch);puts("PF399_CTYPE_REAL_GLIBC_384_INDICES_EXACT_BOTH_TABLES");
    errno=ERANGE;pthread_t t;assert(!pthread_create(&t,NULL,thread_test,NULL));assert(!pthread_join(t,NULL));assert(errno==ERANGE);
    puts("PF399_ERRNO_REAL_TLS_CTYPE_POINTER_TLS_OK");
    reject(0,"synthetic.c:42: selftest: Assertion \x60" "1==0' failed.");
    puts("PF399_ASSERT_ACTUAL_SIGABRT_OK");
    reject(1,"PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED");
    reject(2,"PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED");
    puts("PF399_UNSUPPORTED_LOCALES_FAIL_CLOSED_BOTH");
    return 0;
}
