#define _GNU_SOURCE
#include <assert.h>
#include <ctype.h>
#include <pthread.h>
#include <signal.h>
#include <sys/wait.h>
#include <unistd.h>
#include "pf399_glibc_compat_impl.c"
#include "pf403_ctype_upper_impl.c"
static const uint16_t **main_b;
static const int32_t **main_upper,**main_lower;
static void tables(void){
    const uint16_t *a=*pf399_ctype_b_loc(),*b=*__ctype_b_loc();
    const int32_t *l=*pf399_ctype_tolower_loc(),*r=*__ctype_tolower_loc(),*u=*pf403_ctype_toupper_loc(),*v=*__ctype_toupper_loc();
    for(int i=-128;i<=255;i++){assert(a[i]==b[i]);assert(l[i]==r[i]);assert(u[i]==v[i]);}
}
static void* thread(void*unused){(void)unused;assert(pf406_global_c_verified());tables();assert(pf399_ctype_b_loc()!=main_b&&pf399_ctype_tolower_loc()!=main_lower&&pf403_ctype_toupper_loc()!=main_upper);return NULL;}
static void expect_abort(int mode){
    pid_t p=fork();assert(p>=0);
    if(!p){
        if(mode==0){assert(pf406_guest_setlocale(LC_ALL,"C.UTF-8"));assert(!pf406_global_c_verified());(void)pf399_ctype_b_loc();}
        else {locale_t l=newlocale(LC_ALL_MASK,"C",0);assert(l);assert(uselocale(l)!=0);assert(!pf406_global_c_verified());(void)pf403_ctype_toupper_loc();}
        _exit(99);
    }
    int st;assert(waitpid(p,&st,0)==p&&WIFSIGNALED(st)&&WTERMSIG(st)==SIGABRT);
}
int main(void){
    /* Emulate the actual Bionic initial *locale state* using real host glibc;
     * this is not execution of Bionic. Prior guard must reject this state. */
    assert(!setenv("LC_ALL","C",1)&&!setenv("LANG","C.UTF-8",1)&&!setenv("LC_CTYPE","C.UTF-8",1));
    assert(setlocale(LC_ALL,"C.UTF-8")&&!pf399_is_c_global_locale());
    assert(pf406_startup_c()==1&&pf399_is_c_global_locale());tables();
    assert(pf406_named_c(setlocale(LC_ALL,"")));assert(pf406_named_c(pf406_guest_setlocale(LC_ALL,"")));
    assert(pf406_named_c(pf406_guest_setlocale(LC_CTYPE,"")));assert(pf406_global_c_verified());tables();
    main_b=pf399_ctype_b_loc();main_upper=pf403_ctype_toupper_loc();main_lower=pf399_ctype_tolower_loc();
    pthread_t t;assert(!pthread_create(&t,NULL,thread,NULL)&&!pthread_join(t,NULL));
    assert(!setenv("LC_ALL","POSIX",1));assert(pf406_startup_c()==1&&pf406_named_c(pf406_guest_setlocale(LC_ALL,"")));tables();
    expect_abort(0);expect_abort(1);
    assert(!setenv("LC_ALL","C.UTF-8",1));assert(setlocale(LC_ALL,"C.UTF-8"));assert(pf406_startup_c()==0&&!pf399_is_c_global_locale());
    assert(pf406_guest_setlocale(LC_ALL,"")&&!pf399_is_c_global_locale());
    assert(!unsetenv("LC_ALL"));assert(pf406_startup_c()==0&&!pf399_is_c_global_locale());
    puts("PF406_REAL_GLIBC_C_POSIX_ENV_PRECEDENCE_384_TABLES_TLS_EXPLICIT_UTF8_THREAD_NEGATIVES_OK");
    return 0;
}
