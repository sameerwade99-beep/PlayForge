/* Exact original workload is included by the build from a pinned source.
 * No libc startup, no brk request, no external data. Only standard x86 Linux
 * write, clock_gettime and exit syscalls; denial remains a visible failure. */
#include <stdint.h>
#include <stddef.h>
#include "workload.h"
static long sc3(long n,long a,long b,long c){
  long r;__asm__ volatile("syscall":"=a"(r):"0"(n),"D"(a),"S"(b),"d"(c):"rcx","r11","memory");return r;
}
static void die(long c){sc3(60,c,0,0);__builtin_trap();}
static void emit(const char*s){size_t n=0;while(s[n])n++;while(n){long r=sc3(1,1,(long)s,(long)n);if(r<=0||(unsigned long)r>n)die(71);s+=r;n-=r;}}
static void decimal(uint64_t n){char b[32];unsigned i=sizeof(b)-1;b[i]=0;do{b[--i]='0'+n%10;n/=10;}while(n);emit(b+i);}
static void hex64(uint64_t n){static const char x[]="0123456789abcdef";char b[17];b[16]=0;for(int i=15;i>=0;i--){b[i]=x[n&15];n>>=4;}emit(b);}
struct ts{int64_t sec,nsec;};
static uint64_t clock_now(void){struct ts t;long r=sc3(228,1,(long)&t,0);if(r||t.sec<0||t.nsec<0||t.nsec>=1000000000){emit("PF398_FREESTANDING_CLOCK_REJECTED\n");die(73);}return (uint64_t)t.sec*UINT64_C(1000000000)+(uint64_t)t.nsec;}
static void verified(uint64_t h,uint64_t f){if(h!=UINT64_C(0x73a565af87967ad7)||f!=UINT64_C(1024539309)){emit("PF398_FREESTANDING_WORKLOAD_MISMATCH\n");die(72);}}
int bench_main(void){
  emit("PF398_FREESTANDING_ENTRY_OK\n");
  emit("PF398_FREESTANDING_UNTIMED_WORK_BEGIN\n");
  uint64_t f=0,h=workload(&f);verified(h,f);
  emit("PF398_FREESTANDING_UNTIMED_WORK_OK hash=");hex64(h);emit(" fp=");decimal(f);emit("\n");
  emit("PF398_FREESTANDING_CLOCK_BEGIN\n");(void)clock_now();emit("PF398_FREESTANDING_CLOCK_OK\n");
  for(int i=1;i<=ROUNDS;i++){
    emit("PF398_FREESTANDING_TIMED_ROUND_BEGIN=");decimal(i);emit("\n");
    uint64_t a=clock_now();f=0;h=workload(&f);verified(h,f);uint64_t b=clock_now();
    if(b<=a){emit("PF398_FREESTANDING_CLOCK_ORDER_FAILED\n");die(74);}
    emit("PF396_CPU round=");decimal(i);emit(" hash=");hex64(h);emit(" fp=");decimal(f);emit(" elapsed_ns=");decimal(b-a);emit("\n");
  }
  emit("PF398_FREESTANDING_COMPLETE\n");return 0;
}
