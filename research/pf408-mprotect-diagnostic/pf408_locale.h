/* PF408 narrow glibc CODESET compatibility for the already verified
 * private C/POSIX diagnostic. No invented locale or arbitrary enum forwarding. */
#ifndef PF408_LOCALE_H
#define PF408_LOCALE_H
#include <langinfo.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "pf406_locale.h"
static inline char *pf408_normalize_codeset(char *native, int verified_c){
    static const char alias[]="ANSI_X3.4-1968";
    if(native&&verified_c&&!strcmp(native,"ASCII"))return (char*)alias;
    return native;
}
static inline char *pf408_guest_nl_langinfo(int item){
    if(item!=14){ /* glibc CODESET, not Bionic's numeric enum */
        static unsigned rejected;
        if(__atomic_fetch_add(&rejected,1,__ATOMIC_RELAXED)<4)
            fprintf(stderr,"PF408_NL_LANGINFO_UNSUPPORTED_GUEST_ITEM=%d\n",item);
        errno=ENOTSUP;return NULL; /* explicitly unsupported narrow diagnostic */
    }
    char *native=nl_langinfo(CODESET); /* native public API */
    int saved_errno=errno;
    int verified=pf406_global_c_verified();
    char *result=pf408_normalize_codeset(native,verified);
    if(native){
        static unsigned logs;
        if(__atomic_fetch_add(&logs,1,__ATOMIC_RELAXED)<8){
            const char *kind=!strcmp(native,"ASCII")?"ASCII":!strcmp(native,"ANSI_X3.4-1968")?"ANSI_X3.4-1968":!strcmp(native,"UTF-8")?"UTF-8":"other";
            fprintf(stderr,"PF408_NL_CODESET native=%s verified_c=%d alias_applied=%d\n",kind,verified,result!=native);
        }
    }
    errno=saved_errno;return result;
}
#endif
