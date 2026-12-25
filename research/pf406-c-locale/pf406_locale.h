/* PF406 bounded deterministic C/POSIX diagnostic. Public locale APIs only.
 * Bionic defaults to C.UTF-8 and does not resolve "" through LC_ALL as glibc
 * does. Do not apply any locale change without explicit C/POSIX LC_ALL. */
#ifndef PF406_LOCALE_H
#define PF406_LOCALE_H
#include <locale.h>
#include <errno.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
static inline int pf406_named_c(const char *s){return s&&(!strcmp(s,"C")||!strcmp(s,"POSIX"));}
static inline int pf406_env_c(void){return pf406_named_c(getenv("LC_ALL"));}
static inline int pf406_global_c_verified(void){
    return pf406_named_c(setlocale(LC_CTYPE,NULL))&&uselocale((locale_t)0)==LC_GLOBAL_LOCALE&&MB_CUR_MAX==1;
}
static inline const char* pf406_safe_locale(const char *s){
    if(!s)return "NULL";
    if(!strcmp(s,"C"))return "C";
    if(!strcmp(s,"POSIX"))return "POSIX";
    if(!strcmp(s,"C.UTF-8")||!strcmp(s,"C.utf8"))return "C.UTF-8";
    return "other";
}
static inline void pf406_locale_report(const char *stage){
    fprintf(stderr,"PF406_LOCALE stage=%s global=%s thread_global=%d mb_cur_max=%zu explicit_c_env=%d\n",stage,
       pf406_safe_locale(setlocale(LC_CTYPE,NULL)),uselocale((locale_t)0)==LC_GLOBAL_LOCALE,(size_t)MB_CUR_MAX,pf406_env_c());
    fflush(stderr);
}
static inline int pf406_startup_c(void){
    if(!pf406_env_c())return 0;  /* no request, preserve original behavior */
    pf406_locale_report("before_startup");
    const char *n=setlocale(LC_ALL,"C"); /* actual public native API */
    if(!pf406_named_c(n)||!pf406_global_c_verified()){
        pf406_locale_report("startup_rejected");return -1;
    }
    pf406_locale_report("startup_c_verified");return 1;
}
static inline char* pf406_guest_setlocale(int category,const char *name){
    if(name&&!*name&&pf406_env_c()){
        char *r=setlocale(category,"C"); /* real native call, honors LC_ALL precedence */
        if(r){int e=errno;fprintf(stderr,"PF406_LOCALE stage=guest_empty_c result=%s thread_global=%d mb_cur_max=%zu\n",pf406_safe_locale(r),uselocale((locale_t)0)==LC_GLOBAL_LOCALE,(size_t)MB_CUR_MAX);fflush(stderr);errno=e;}
        return r;
    }
    /* Query, explicit names and non-C environments retain native behavior. */
    return setlocale(category,name);
}
#endif
