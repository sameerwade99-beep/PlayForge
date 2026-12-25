/* Separate version-only diagnostic ABI compatibility. No private Android API,
 * no security policy change. Non-C locales are explicitly unsupported. */
#define _GNU_SOURCE
#include <errno.h>
#include <locale.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ctype399_tables.h"
static _Thread_local const uint16_t *pf399_b_slot;
static _Thread_local const int32_t *pf399_lower_slot;
int *pf399_errno_location(void){return &errno;}
_Noreturn void pf399_assert_fail(const char *assertion,const char *file,unsigned int line,const char *function){
    fprintf(stderr,"%s:%u: %s: Assertion \x60%s' failed.\n",
            file?file:"(unknown)",line,function?function:"(unknown)",assertion?assertion:"(unknown)");
    fflush(stderr);abort();
}
int pf399_is_c_global_locale(void){
    const char *n=setlocale(LC_CTYPE,NULL);
    return n && (!strcmp(n,"C")||!strcmp(n,"POSIX")) && uselocale((locale_t)0)==LC_GLOBAL_LOCALE;
}
static void require_c(void){
    if(!pf399_is_c_global_locale()){
        fputs("PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED\n",stderr);fflush(stderr);abort();
    }
}
const uint16_t **pf399_ctype_b_loc(void){
    require_c();pf399_b_slot=pf399_b_data+128;return &pf399_b_slot;
}
const int32_t **pf399_ctype_tolower_loc(void){
    require_c();pf399_lower_slot=pf399_lower_data+128;return &pf399_lower_slot;
}
