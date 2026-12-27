#define _POSIX_C_SOURCE 200809L
#include "raw442.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <limits.h>
static uint64_t now(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
static void pixel(unsigned char*p,size_t i,unsigned k){p[i*4u+(k%4u)]^=(unsigned char)(1u+k);}
static unsigned char *bank(size_t n){unsigned char*p=calloc(1,n);assert(p);return p;}
int main(void){
 unsigned char*src=bank(R442_RAW),*ref=bank(R442_RGB),*refprev=bank(R442_RGB),*rgb=bank(R442_RGB),*prev=bank(R442_RGB);
 struct raw442 raw={bank(R442_RAW),bank(R442_RAW),0,0};
 for(size_t i=0;i<R442_RAW;i++)src[i]=(unsigned char)(i*17u+i/997u);
 assert(!snapshot442(&raw,src,R442_RAW-1,R442_W*4,1));
 assert(!snapshot442(&raw,src,R442_RAW,R442_W*4+4,1));
 assert(!snapshot442(&raw,raw.committed,R442_RAW,R442_W*4,1));
 assert(!snapshot442(&raw,src,R442_RAW,R442_W*4,2));
 uint64_t totals[4][2]={{0}},counts[4]={0};
 for(unsigned seq=1;seq<=601;seq++){
   unsigned type=seq%4;int key=(seq-1)%60==0;
   if(type==1){pixel(src,0,2);pixel(src,(R442_W*R442_H)-1,0);}
   if(type==2){for(size_t i=0;i<R442_RAW/4u;i+=137u)pixel(src,i,1);}
   if(type==3){pixel(src,17,3);pixel(src,(R442_W*R442_H)-2,3);}
   uint64_t a=now();for(unsigned y=0;y<R442_H;y++)for(unsigned x=0;x<R442_W;x++){size_t i=(size_t)y*R442_W+x;ref[3*i]=src[4*i+2];ref[3*i+1]=src[4*i+1];ref[3*i+2]=src[4*i];}struct result442 want={.first_dirty=R442_H};
   if(seq>1)for(unsigned id=0;id<R442_TILES;id++)compare442(ref,refprev,id,&want);
   uint64_t b=now();assert(snapshot442(&raw,src,R442_RAW,R442_W*4,seq));assert(!snapshot442(&raw,src,R442_RAW,R442_W*4,seq));
   struct result442 got;assert(build442(&raw,rgb,prev,key,1,&got));
   assert(got.count==want.count&&got.payload==want.payload&&got.first_dirty==want.first_dirty&&!memcmp(got.changed,want.changed,R442_TILES));
   assert(!memcmp(rgb,ref,R442_RGB));
   assert(!commit442(&raw,prev,rgb,&got,key,seq+1u));assert(raw.seq==seq-1u&&raw.ready);
   assert(commit442(&raw,prev,rgb,&got,key||got.payload>=R442_RGB,seq));uint64_t c=now();
   assert(!memcmp(prev,ref,R442_RGB)&&!memcmp(raw.committed,src,R442_RAW));
   assert(!commit442(&raw,prev,rgb,&got,key,seq));
   memcpy(refprev,ref,R442_RGB);
   if(seq>20&&!key){counts[type]++;totals[type][0]+=b-a;totals[type][1]+=c-b;}
 }
 for(unsigned i=0;i<4;i++)printf("type=%u n=%llu baseline_ns=%llu optimized_with_oracle_ns=%llu\n",i,(unsigned long long)counts[i],(unsigned long long)(totals[i][0]/counts[i]),(unsigned long long)(totals[i][1]/counts[i]));
 puts("PF442_EXACT_601_RAW_RGB_PADDING_EDGE_DENSE_STATIC_ACK_NEGATIVES_PASS");return 0;
}
