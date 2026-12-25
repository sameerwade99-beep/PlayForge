/* Fixed tiny x86_64 glibc diagnostic, no Wine/game/network/files. */
#define _GNU_SOURCE
#include <ctype.h>
#include <locale.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static const unsigned short **main_b;
static const int **main_l,**main_u;
static int named_c(const char*s){return s&&(!strcmp(s,"C")||!strcmp(s,"POSIX"));}
static uint64_t add(uint64_t h,uint32_t x,int n){for(int i=0;i<n;i++){h^=(x>>(8*i))&255u;h*=UINT64_C(1099511628211);}return h;}
static __attribute__((noinline)) int tables(const char *stage){
    const unsigned short *b=*__ctype_b_loc();
    const int *l=*__ctype_tolower_loc(),*u=*__ctype_toupper_loc();
    uint64_t bh=UINT64_C(14695981039346656037),lh=bh,uh=bh;
    for(int i=-128;i<=255;i++){bh=add(bh,b[i],2);lh=add(lh,(uint32_t)l[i],4);uh=add(uh,(uint32_t)u[i],4);}
    volatile int a='A',z='z',n='7',hi=255;
    if(!isalpha(a)||isalpha(n)||isalpha(hi)||tolower(a)!='a'||toupper(z)!='Z'||u[-1]!=-1||l[-1]!=-1)return 0;
    printf("PF406_GUEST_CTYPE_TABLES stage=%s b=%016llx lower=%016llx upper=%016llx\n",stage,(unsigned long long)bh,(unsigned long long)lh,(unsigned long long)uh);fflush(stdout);return 1;
}
static void* thread(void*x){
    (void)x;
    if(!named_c(setlocale(LC_CTYPE,NULL))||uselocale((locale_t)0)!=LC_GLOBAL_LOCALE||MB_CUR_MAX!=1||
       __ctype_b_loc()==main_b||__ctype_tolower_loc()==main_l||__ctype_toupper_loc()==main_u||!tables("pthread"))return (void*)1;
    return NULL;
}
int main(int argc,char**argv){
    setvbuf(stdout,NULL,_IONBF,0);
    if(argc!=2)return 125;
    if(!strcmp(argv[1],"positive")){
       const char*n=setlocale(LC_CTYPE,NULL);int initial_c=named_c(n);
       printf("PF406_GUEST_INITIAL locale=%s thread_global=%d mb_cur_max=%zu\n",n?n:"NULL",uselocale((locale_t)0)==LC_GLOBAL_LOCALE,(size_t)MB_CUR_MAX);
       /* Force actual guest ctype binding before checking initial locale. */
       if(!tables("initial")||!initial_c||uselocale((locale_t)0)!=LC_GLOBAL_LOCALE||MB_CUR_MAX!=1)return 10;
       if(!named_c(setlocale(LC_CTYPE,""))||!named_c(setlocale(LC_ALL,""))||MB_CUR_MAX!=1||!tables("env_empty"))return 11;
       main_b=__ctype_b_loc();main_l=__ctype_tolower_loc();main_u=__ctype_toupper_loc();
       pthread_t t;void*ret=(void*)1;if(pthread_create(&t,NULL,thread,NULL)||pthread_join(t,&ret)||ret)return 12;
       puts("PF406_GUEST_CTYPE_POSITIVE_COMPLETE");return 0;
    }
    if(!strcmp(argv[1],"utf8")){
       const char*r=setlocale(LC_ALL,"C.UTF-8");if(!r)return 13;
       puts("PF406_GUEST_EXPLICIT_UTF8_SELECTED");
       /* Must abort only on the reviewed Android C-only wrapper. */
       volatile const unsigned short **p=(volatile const unsigned short **)__ctype_b_loc();printf("PF406_NEGATIVE_UNEXPECTED_RETURN %u\n",(*p)['A']);return 14;
    }
    if(!strcmp(argv[1],"thread")){
       locale_t l=newlocale(LC_ALL_MASK,"C",0);if(!l||!uselocale(l))return 15;
       puts("PF406_GUEST_EXPLICIT_THREAD_LOCALE_SELECTED");
       volatile const int **p=(volatile const int **)__ctype_toupper_loc();printf("PF406_NEGATIVE_UNEXPECTED_RETURN %d\n",(*p)['a']);return 16;
    }
    return 125;
}
