#ifndef PF_CONTROL439_H
#define PF_CONTROL439_H
#include <stdint.h>
#include <stddef.h>
#include <string.h>
struct pf439_control {unsigned op,x,y;};
static inline unsigned pf439_u16(const unsigned char*p){return ((unsigned)p[0]<<8)|p[1];}
static inline uint64_t pf439_u64(const unsigned char*p){uint64_t x=0;for(unsigned i=0;i<8;i++)x=(x<<8)|p[i];return x;}
static inline int pf439_key(unsigned x){return x==8||x==13||x==27||(x>=32&&x<=126);}
static inline int pf439_control_parse(const unsigned char*a,size_t n,uint64_t seq,struct pf439_control*out){
 if(!a||!out||n!=24||!seq||memcmp(a,"PFK3",4)||pf439_u16(a+4)!=3||pf439_u16(a+6)!=24||pf439_u64(a+8)!=seq||pf439_u16(a+22))return 0;
 unsigned op=pf439_u16(a+16),x=pf439_u16(a+18),y=pf439_u16(a+20);
 if(op>3||(op==1?(x>=1280||y>=720):op==3?(!pf439_key(x)||y!=0):(x!=0||y!=0)))return 0;
 out->op=op;out->x=x;out->y=y;return 1;
}
#endif
