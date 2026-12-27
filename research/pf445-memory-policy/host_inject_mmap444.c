#define _GNU_SOURCE
#include <errno.h>
#include <sys/mman.h>
#include <sys/types.h>
#include <stddef.h>
void *__real_mmap(void*,size_t,int,int,int,off_t);
void *__wrap_mmap(void *a,size_t n,int p,int f,int fd,off_t o) {
 static int calls=0;
 if(++calls==1){errno=ENOMEM;return MAP_FAILED;}
 return __real_mmap(a,n,p,f,fd,o);
}
