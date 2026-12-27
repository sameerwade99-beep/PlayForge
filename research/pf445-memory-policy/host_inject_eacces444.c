#include <errno.h>
#include <stddef.h>
#include <sys/mman.h>
#include <stdlib.h>
int __wrap_mprotect(void *addr,size_t len,int prot) {
 if(!addr||!len||prot!=(PROT_READ|PROT_EXEC))abort();
 errno=EACCES;return -1;
}