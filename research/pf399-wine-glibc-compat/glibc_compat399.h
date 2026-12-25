#ifndef PF399_GLIBC_COMPAT_H
#define PF399_GLIBC_COMPAT_H
#include <stdint.h>
int *pf399_errno_location(void);
_Noreturn void pf399_assert_fail(const char*,const char*,unsigned int,const char*);
int pf399_is_c_global_locale(void);
const uint16_t **pf399_ctype_b_loc(void);
const int32_t **pf399_ctype_tolower_loc(void);
#endif
