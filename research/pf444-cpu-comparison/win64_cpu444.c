/* PF444: same fixed PF398 CPU workload, Windows x64 diagnostic only.
 * No graphics, game, storage, network, or native-execution changes.
 * workload.h is extracted byte-for-byte from the pinned original source. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <inttypes.h>
#include <stdio.h>
#include <stddef.h>
#include "workload.h"
static uint64_t frequency;
static int clock_now(uint64_t *out){
    LARGE_INTEGER t;
    if(!QueryPerformanceCounter(&t)||t.QuadPart<0)return 0;
    *out=(uint64_t)t.QuadPart;return 1;
}
static int verified(uint64_t h,uint64_t f){
    return h==UINT64_C(0x73a565af87967ad7)&&f==UINT64_C(1024539309);
}
static int fail(unsigned code){
    printf("PF444_CPU_FAIL code=%u\n",code);fflush(stdout);return (int)code;
}
int main(void){
    LARGE_INTEGER q;
    puts("PF444_WINDOWS_X64_CPU_BEGIN");fflush(stdout);
    uint64_t f=0,h=workload(&f);
    if(!verified(h,f))return fail(72);
    printf("PF398_FREESTANDING_UNTIMED_WORK_OK hash=%016" PRIx64 " fp=%" PRIu64 "\n",h,f);fflush(stdout);
    if(!QueryPerformanceFrequency(&q)||q.QuadPart<=0||q.QuadPart>1000000000LL)return fail(73);
    frequency=(uint64_t)q.QuadPart;
    uint64_t initial;
    if(!clock_now(&initial))return fail(73);
    printf("PF444_QPC_FREQUENCY=%" PRIu64 "\n",frequency);fflush(stdout);
    for(int i=1;i<=ROUNDS;i++){
        printf("PF398_FREESTANDING_TIMED_ROUND_BEGIN=%d\n",i);fflush(stdout);
        uint64_t start,end;
        if(!clock_now(&start)||start<initial)return fail(73);
        f=0;h=workload(&f);
        if(!verified(h,f))return fail(72);
        if(!clock_now(&end)||end<=start)return fail(74);
        uint64_t delta=end-start;
        /* Reject unbounded/invalid intervals before multiplying. */
        if(delta/frequency>60u)return fail(75);
        uint64_t ns=(delta/frequency)*UINT64_C(1000000000)+(delta%frequency)*UINT64_C(1000000000)/frequency;
        if(!ns)return fail(74);
        printf("PF396_CPU round=%d hash=%016" PRIx64 " fp=%" PRIu64 " elapsed_ns=%" PRIu64 "\n",i,h,f,ns);fflush(stdout);
        initial=end;
    }
    puts("PF444_WINDOWS_X64_CPU_COMPLETE_NO_GAME_OR_FPS");fflush(stdout);return 0;
}
