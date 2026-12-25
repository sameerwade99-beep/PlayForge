/* Same bounded C global locale semantics as reviewed PF399; no private API. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "glibc_compat399.h"
#include "ctype403_upper_table.h"
static _Thread_local const int32_t *pf403_upper_slot;
const int32_t **pf403_ctype_toupper_loc(void){
    if(!pf399_is_c_global_locale()){
        fputs("PF403_CTYPE_UPPER_UNSUPPORTED_LOCALE_FAIL_CLOSED\n",stderr);fflush(stderr);abort();
    }
    pf403_upper_slot=pf403_upper_data+128;
    return &pf403_upper_slot;
}
