#ifndef PF442_RAW_H
#define PF442_RAW_H
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#define R442_W 1280u
#define R442_H 720u
#define R442_RAW (R442_W*R442_H*4u)
#define R442_RGB (R442_W*R442_H*3u)
#define R442_TILES 240u
struct raw442 {unsigned char *committed,*pending;uint64_t seq;unsigned ready;};
struct result442 {unsigned char changed[R442_TILES];unsigned count,payload,first_dirty,raw_tiles,converted_tiles;};
static inline unsigned height442(unsigned id){unsigned y=(id/20u)*64u;return R442_H-y<64u?R442_H-y:64u;}
static inline void convert442(const unsigned char*p,unsigned char*q,unsigned n){
    for(unsigned x=0;x<n;x++){q[3u*x]=p[4u*x+2u];q[3u*x+1u]=p[4u*x+1u];q[3u*x+2u]=p[4u*x];}
}
static inline void full442(const unsigned char*raw,unsigned char*rgb){convert442(raw,rgb,R442_W*R442_H);}
static inline int snapshot442(struct raw442*s,const unsigned char*source,size_t bytes,unsigned stride,uint64_t seq){
    if(!s||!source||!s->committed||!s->pending||s->committed==s->pending||source==s->committed||source==s->pending||bytes!=R442_RAW||stride!=R442_W*4u||!seq||seq!=s->seq+1u||s->ready)return 0;
    memcpy(s->pending,source,R442_RAW);s->ready=1;return 1;
}
static inline void compare442(const unsigned char*rgb,const unsigned char*prev,unsigned id,struct result442*r){
    unsigned x=(id%20u)*64u,y=(id/20u)*64u,h=height442(id);
    for(unsigned row=0;row<h;row++){
        size_t off=((size_t)(y+row)*R442_W+x)*3u;
        if(memcmp(rgb+off,prev+off,64u*3u)){r->changed[id]=1;r->count++;r->payload+=4u+64u*h*3u;if(y+row<r->first_dirty)r->first_dirty=y+row;break;}
    }
}
static inline int build442(struct raw442*s,unsigned char*rgb,const unsigned char*prev,int key,int optimized,struct result442*r){
    if(!s||!s->ready||!rgb||!prev||rgb==prev||!r)return 0;
    memset(r,0,sizeof(*r));r->first_dirty=R442_H;
    unsigned char raw_dirty[R442_TILES]={0};
    if(!optimized||!s->seq||key){r->converted_tiles=R442_TILES;full442(s->pending,rgb);if(s->seq)for(unsigned id=0;id<R442_TILES;id++)compare442(rgb,prev,id,r);return 1;}
    if(!memcmp(s->pending,s->committed,R442_RAW))return 1;
    for(unsigned id=0;id<R442_TILES;id++){
        unsigned x=(id%20u)*64u,y=(id/20u)*64u,h=height442(id);
        for(unsigned row=0;row<h;row++){
            size_t off=((size_t)(y+row)*R442_W+x)*4u;
            if(memcmp(s->pending+off,s->committed+off,64u*4u)){raw_dirty[id]=1;r->raw_tiles++;break;}
        }
    }
    if(r->raw_tiles>=96u){r->converted_tiles=R442_TILES;full442(s->pending,rgb);}
    else for(unsigned id=0;id<R442_TILES;id++)if(raw_dirty[id]){
        unsigned x=(id%20u)*64u,y=(id/20u)*64u,h=height442(id);r->converted_tiles++;
        for(unsigned row=0;row<h;row++){
            size_t off=(size_t)(y+row)*R442_W+x;convert442(s->pending+off*4u,rgb+off*3u,64u);
        }
    }
    for(unsigned id=0;id<R442_TILES;id++)if(raw_dirty[id])compare442(rgb,prev,id,r);
    return 1;
}
/* Only after authentic, successful ACK/TAP/KEY. STOP/failure exits without commit.
 * Both RGB banks become exact copies of the newest verified candidate; old raw bank
 * is otherwise immutable. Candidate raw is a private snapshot, never SHM alias. */
static inline int commit442(struct raw442*s,unsigned char*previous_bank,const unsigned char*current_bank,const struct result442*r,int full,uint64_t seq){
    if(!s||!s->ready||!previous_bank||!current_bank||previous_bank==current_bank||!r||seq!=s->seq+1u)return 0;
    if(full)memcpy(previous_bank,current_bank,R442_RGB);
    else for(unsigned id=0;id<R442_TILES;id++)if(r->changed[id]){
        unsigned x=(id%20u)*64u,y=(id/20u)*64u,h=height442(id);
        for(unsigned row=0;row<h;row++){
            size_t off=((size_t)(y+row)*R442_W+x)*3u;
            memcpy(previous_bank+off,current_bank+off,64u*3u);
        }
    }
    unsigned char *old=s->committed;s->committed=s->pending;s->pending=old;s->seq=seq;s->ready=0;return 1;
}
#endif
