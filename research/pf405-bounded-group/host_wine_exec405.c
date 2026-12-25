#define _GNU_SOURCE
#include <unistd.h>
#include <stdio.h>
/* Host-only transparent exec of exact x86 Wine bytes, never shipped. */
int main(int argc,char**argv){if(argc<2)return 125;execv(argv[1],argv+1);perror("host Wine exec");return 127;}
