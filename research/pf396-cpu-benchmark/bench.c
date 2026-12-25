/* Fixed CPU workload. No game, network or external data; exact expected output
 * is compared across native ARM64 and x86-64 TCG using identical source. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>
#include <inttypes.h>
#include <unistd.h>
#define N 262144u
#define ROUNDS 3
static uint32_t a[N];
static uint64_t now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))abort();return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
static uint64_t workload(uint64_t *fp){
  uint64_t x=UINT64_C(0x9e3779b97f4a7c15),h=UINT64_C(1469598103934665603);
  for(uint32_t i=0;i<N;i++){x^=x<<13;x^=x>>7;x^=x<<17;a[i]=(uint32_t)x;}
  for(unsigned pass=0;pass<64;pass++) {
    for(uint32_t i=0;i<N;i++){
      uint32_t j=(a[i]^((uint32_t)x))&(N-1);
      x=x*UINT64_C(6364136223846793005)+UINT64_C(1442695040888963407);
      a[j]^=(uint32_t)(x>>32)+i+pass;
      h=(h^a[j])*UINT64_C(1099511628211);
    }
  }
  volatile double d=0.0;
  for(uint32_t i=0;i<2000000u;i++)d=d+(double)((a[i&(N-1)]&1023u)+1u)*0.125;
  *fp=(uint64_t)(d*8.0);
  for(uint32_t i=0;i<N;i++)h=(h^a[i])*UINT64_C(1099511628211);
  return h;
}
int main(void){
  for(int i=1;i<=ROUNDS;i++){
    uint64_t f=0,t=now(),h=workload(&f),elapsed=now()-t;
    if(!elapsed)return 2;
    printf("PF396_CPU round=%d hash=%016" PRIx64 " fp=%" PRIu64 " elapsed_ns=%" PRIu64 "\n",i,h,f,elapsed);fflush(stdout);
  }
  return 0;
}
