#include "control436.h"
#include <assert.h>
#include <stdio.h>
static void init(unsigned char*a,unsigned op,unsigned x,unsigned y){memset(a,0,24);memcpy(a,"PFK2",4);a[5]=2;a[7]=24;a[15]=1;a[17]=(unsigned char)op;a[18]=(unsigned char)(x>>8);a[19]=(unsigned char)x;a[20]=(unsigned char)(y>>8);a[21]=(unsigned char)y;}
int main(void){
 unsigned char a[24];struct pf436_control out;
 unsigned keys=0;for(unsigned x=0;x<=65535;x++){init(a,3,x,0);int valid=pf436_control_parse(a,sizeof a,1,&out);assert(valid==pf436_key(x));if(valid){assert(out.op==3&&out.x==x&&out.y==0);keys++;}}
 assert(keys==97);
 init(a,0,0,0);assert(pf436_control_parse(a,24,1,&out));assert(!pf436_control_parse(a,23,1,&out));assert(!pf436_control_parse(a,25,1,&out));assert(!pf436_control_parse(a,24,0,&out));assert(!pf436_control_parse(a,24,2,&out));assert(!pf436_control_parse(NULL,24,1,&out));assert(!pf436_control_parse(a,24,1,NULL));
 a[3]=1;assert(!pf436_control_parse(a,24,1,&out));init(a,0,0,0);a[5]=1;assert(!pf436_control_parse(a,24,1,&out));init(a,0,0,0);a[7]=23;assert(!pf436_control_parse(a,24,1,&out));init(a,0,0,0);a[23]=1;assert(!pf436_control_parse(a,24,1,&out));
 init(a,1,1279,719);assert(pf436_control_parse(a,24,1,&out));init(a,1,1280,719);assert(!pf436_control_parse(a,24,1,&out));init(a,1,1279,720);assert(!pf436_control_parse(a,24,1,&out));
 init(a,2,0,0);assert(pf436_control_parse(a,24,1,&out));init(a,2,1,0);assert(!pf436_control_parse(a,24,1,&out));init(a,0,0,1);assert(!pf436_control_parse(a,24,1,&out));init(a,3,65,1);assert(!pf436_control_parse(a,24,1,&out));init(a,4,0,0);assert(!pf436_control_parse(a,24,1,&out));
 init(a,0,0,0);memcpy(a,"PFA1",4);assert(!pf436_control_parse(a,24,1,&out));
 puts("PF436_C_CONTROL_ALL_65536_CODES_AND_17_STRUCTURAL_NEGATIVES_PASS");
}
