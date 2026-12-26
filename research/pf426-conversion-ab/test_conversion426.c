#define main reporter426_main
#include "capture426.c"
#undef main
#include <sys/mman.h>
static unsigned char *guarded426(size_t bytes,void**mapping,size_t*length){
 size_t pg=(size_t)sysconf(_SC_PAGESIZE),sz=(bytes+pg-1)/pg*pg;
 if(!pg)abort();
 *length=sz+pg;
 *mapping=mmap(NULL,*length,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(*mapping==MAP_FAILED||mprotect((unsigned char*)*mapping+sz,pg,PROT_NONE))abort();
 return (unsigned char*)*mapping+sz-bytes;
}
int main(void){
 __builtin_cpu_init();int has=!!__builtin_cpu_supports("ssse3");size_t strides[]={W*4,W*4+1,W*4+31};uint32_t rnd=123;
 for(unsigned k=0;k<3;k++){
  size_t stride=strides[k],len=(H-1)*stride+W*4;void *mi,*mo;size_t li,lo;unsigned char*p=guarded426(len,&mi,&li),*out=guarded426(BYTES,&mo,&lo),*ref=malloc(BYTES);if(!ref)abort();
  for(size_t j=0;j<len;j++){rnd=rnd*1664525u+1013904223u;p[j]=(unsigned char)(rnd>>24);}
  for(unsigned i=0;i<256;i++){p[i*4]=i;p[i*4+1]=255-i;p[i*4+2]=(i*3)&255;p[i*4+3]=i^0x5a;}
  XImage im={0};im.width=W;im.height=H;im.bits_per_pixel=32;im.depth=24;im.bytes_per_line=(int)stride;im.red_mask=0xff0000;im.green_mask=0xff00;im.blue_mask=0xff;im.byte_order=LSBFirst;im.data=(char*)p;
  if(!rgb_from_image(&im,ref)||!rgb_selected426(&im,out,1,0)||memcmp(ref,out,BYTES))return 3;
  if(!rgb_selected426(&im,out,1,has)||memcmp(ref,out,BYTES)||!rgb_selected426(&im,out,0,has)||memcmp(ref,out,BYTES))return 4;
  im.byte_order=MSBFirst;if(rgb_selected426(&im,out,1,has)||rgb_selected426(&im,out,1,0))return 5;
  free(ref);munmap(mi,li);munmap(mo,lo);
 }
 printf("PF426_EXACT_GUARDED_STRIDES_AND_FALLBACK_PASS actual_host_ssse3=%d\n",has);
 return 0;
}
