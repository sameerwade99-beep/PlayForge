/* PF408 diagnostic-only observation after an actual failed mprotect.
 * No protection change, retries, anonymous remapping or fake return.
 * Reads only own maps and exact relevant private-prefix mount; prints no paths.
 * Fixed stack buffers, bounded records/reads, no stdio allocation in wrapper. */
#ifndef PF408_MPROTECT_DIAG_H
#define PF408_MPROTECT_DIAG_H
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#define PF408_MAP_BYTES (256u*1024u)
#define PF408_MOUNT_BYTES (128u*1024u)
struct pf408_buf { char data[384]; size_t n; };
static inline void pf408_put(struct pf408_buf *b,const char *s){while(*s&&b->n<sizeof(b->data))b->data[b->n++]=*s++;}
static inline void pf408_uint(struct pf408_buf *b,uint64_t v,unsigned base){
    static const char digits[]="0123456789abcdef";char rev[32];size_t n=0;
    do{rev[n++]=digits[v%base];v/=base;}while(v&&n<sizeof(rev));
    if(base==16)pf408_put(b,"0x");
    while(n&&b->n<sizeof(b->data))b->data[b->n++]=rev[--n];
}
static inline void pf408_key(struct pf408_buf*b,const char*k,uint64_t v,unsigned base){pf408_put(b,k);pf408_uint(b,v,base);}
static inline void pf408_emit(struct pf408_buf *b){
    if(b->n<sizeof(b->data))b->data[b->n++]='\n';
    /* One small write; bounded retry on EINTR, never wait for extra output. */
    ssize_t n=write(STDERR_FILENO,b->data,b->n);
    if(n<0&&errno==EINTR)n=write(STDERR_FILENO,b->data,b->n);
    (void)n; /* diagnostic is best-effort, no additional retry */
}
static inline void pf408_msg(const char*s){struct pf408_buf b={{0},0};pf408_put(&b,s);pf408_emit(&b);}
static inline int pf408_take_failure(void){
    static unsigned count;unsigned n=__atomic_load_n(&count,__ATOMIC_RELAXED);
    while(n<8){if(__atomic_compare_exchange_n(&count,&n,n+1,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED))return 1;}return 0;
}
static inline int pf408_range(uintptr_t a,unsigned long len,uintptr_t *end){
    if(!len||len>UINTPTR_MAX-a)return 0;
    *end=a+(uintptr_t)len;return 1;
}
static inline int pf408_overlap(uintptr_t a,uintptr_t end,uint64_t lo,uint64_t hi){return lo<(uint64_t)end&&hi>(uint64_t)a;}
static inline void pf408_spaces(const char **p){while(**p==' '||**p=='\t')++*p;}
static inline int pf408_num(const char **p,unsigned base,uint64_t *out){
    uint64_t v=0;size_t n=0;
    for(;;){
        unsigned char c=(unsigned char)**p;unsigned d;
        if(c>='0'&&c<='9')d=c-'0';else if(c>='a'&&c<='f')d=c-'a'+10;else if(c>='A'&&c<='F')d=c-'A'+10;else break;
        if(d>=base)break;
        if(v>(UINT64_MAX-d)/base)return 0;
        v=v*base+d;++*p;++n;
    }
    if(!n)return 0;
    *out=v;return 1;
}
struct pf408_map {uint64_t lo,hi,offset,major,minor,inode;char perms[5];const char *path;};
static inline int pf408_parse_map(const char *p,struct pf408_map *m){
    if(!pf408_num(&p,16,&m->lo)||*p++!='-'||!pf408_num(&p,16,&m->hi)||m->lo>=m->hi||m->hi>UINTPTR_MAX||*p!=' ')return 0;
    pf408_spaces(&p);
    if(strlen(p)<5||(p[0]!='r'&&p[0]!='-')||(p[1]!='w'&&p[1]!='-')||(p[2]!='x'&&p[2]!='-')||(p[3]!='p'&&p[3]!='s')||p[4]!=' ')return 0;
    memcpy(m->perms,p,4);m->perms[4]=0;p+=4;pf408_spaces(&p);
    if(!pf408_num(&p,16,&m->offset)||*p!=' ')return 0;
    pf408_spaces(&p);
    if(!pf408_num(&p,16,&m->major)||*p++!=':'||!pf408_num(&p,16,&m->minor)||*p!=' ')return 0;
    pf408_spaces(&p);
    if(!pf408_num(&p,10,&m->inode)||(*p&&*p!=' '&&*p!='\t'))return 0;
    pf408_spaces(&p);m->path=p;return 1;
}
struct pf408_reader{int fd;unsigned char chunk[4096];size_t pos,end,total,limit;int eof,error,capped;};
static inline int pf408_next(struct pf408_reader*r,char*out,size_t cap,int*truncated){
    size_t n=0;int have=0;*truncated=0;
    if(cap<2)return -1;
    for(;;){
        if(r->pos==r->end){
            if(r->total>=r->limit){r->capped=1;return 0;}
            size_t want=r->limit-r->total;if(want>sizeof(r->chunk))want=sizeof(r->chunk);
            ssize_t k=read(r->fd,r->chunk,want);
            if(k<0&&errno==EINTR)k=read(r->fd,r->chunk,want);
            if(k<0){r->error=1;return -1;}
            if(!k){r->eof=1;out[n]=0;return have?1:0;}
            r->pos=0;r->end=(size_t)k;r->total+=(size_t)k;
        }
        unsigned char c=r->chunk[r->pos++];
        if(c=='\n'){out[n]=0;return 1;}
        have=1;if(n+1<cap)out[n++]=(char)c;else *truncated=1;
    }
}
static inline int pf408_path_prefix(const char*p,size_t pn,const char*q,size_t qn){
    if(!pn||!qn||qn>pn||memcmp(p,q,qn))return 0;
    return qn==1&&q[0]=='/' ? 1 : pn==qn||p[qn]=='/';
}
/* Capture only the already validated fixed diagnostic prefix at libc
 * initialization, never use getenv or copy environment data while protecting. */
static char pf408_prefix[1024];
static size_t pf408_prefix_len;
static unsigned pf408_prefix_once;
static inline void pf408_capture_prefix(void){
    unsigned expected=0;if(!__atomic_compare_exchange_n(&pf408_prefix_once,&expected,1,0,__ATOMIC_ACQ_REL,__ATOMIC_RELAXED))return;
    const char*q=getenv("WINEPREFIX");if(!q||q[0]!='/')return;
    size_t n=strnlen(q,sizeof(pf408_prefix));if(n<2||n>=sizeof(pf408_prefix))return;
    for(size_t i=0;i<n;i++)if((unsigned char)q[i]<33||(unsigned char)q[i]>126||q[i]=='\\')return;
    memcpy(pf408_prefix,q,n);pf408_prefix[n]=0;
    __atomic_store_n(&pf408_prefix_len,n,__ATOMIC_RELEASE);
}
static inline int pf408_private_path(const char*p){
    size_t qn=__atomic_load_n(&pf408_prefix_len,__ATOMIC_ACQUIRE);
    if(!qn||p[0]!='/')return 0;
    size_t pn=strnlen(p,1024);
    if(pn>=1024||!pf408_path_prefix(p,pn,pf408_prefix,qn))return 0;
    /* Reject path ambiguity and whitespace/escapes rather than guessing
     * mountpoint decoding. Never print this path. */
    if(strstr(p," (deleted)")||strstr(p,"/../")||strstr(p,"/./"))return 0;
    for(size_t i=0;i<pn;i++)if((unsigned char)p[i]<33||(unsigned char)p[i]>126||p[i]=='\\')return 0;
    return 1;
}
struct pf408_tok {const char*p;size_t n;};
static inline int pf408_token(const char **p,struct pf408_tok*t){
    pf408_spaces(p);t->p=*p;while(**p&&**p!=' '&&**p!='\t')++*p;t->n=(size_t)(*p-t->p);return t->n!=0;
}
static inline int pf408_option(struct pf408_tok t,const char*word){
    size_t at=0,n=strlen(word);
    while(at<t.n){size_t end=at;while(end<t.n&&t.p[end]!=',')end++;if(end-at==n&&!memcmp(t.p+at,word,n))return 1;at=end+1;}
    return 0;
}
struct pf408_mount {size_t best;unsigned matches;int device_match,noexec;};
static inline int pf408_mount_candidate(const char*line,const struct pf408_map*m,struct pf408_mount *best){
    const char*p=line;struct pf408_tok id,parent,dev,root,point,opts;
    if(!pf408_token(&p,&id)||!pf408_token(&p,&parent)||!pf408_token(&p,&dev)||!pf408_token(&p,&root)||!pf408_token(&p,&point)||!pf408_token(&p,&opts))return 0;
    if(point.p[0]!='/'||memchr(point.p,'\\',point.n))return 1; /* cannot safely resolve escaped mountpoint */
    size_t pn=strlen(m->path);
    if(!pf408_path_prefix(m->path,pn,point.p,point.n))return 1;
    const char*d=dev.p;uint64_t major,minor;
    if(!pf408_num(&d,10,&major)||*d++!=':'||!pf408_num(&d,10,&minor)||d!=dev.p+dev.n)return 0;
    if(point.n<best->best)return 1;
    if(point.n==best->best){if(best->matches<2)best->matches++;return 1;} /* stacked mount ambiguity */
    best->best=point.n;best->matches=1;best->device_match=(major==m->major&&minor==m->minor);best->noexec=pf408_option(opts,"noexec");
    return 1;
}
static inline void pf408_mount_report(const struct pf408_map*m){
    int fd=open("/proc/self/mountinfo",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0){pf408_msg("PF408_MOUNT status=unavailable");return;}
    struct pf408_reader r={.fd=fd,.limit=PF408_MOUNT_BYTES};struct pf408_mount best={0,0,0,0};char line[1024];int trunc,parsed=1,k;
    while((k=pf408_next(&r,line,sizeof(line),&trunc))>0){
        /* Prefix buffer may truncate a long optional tail; parse only if all six
         * mandatory initial tokens, including complete options, are present. */
        if(trunc){const char*p=line;struct pf408_tok t;int ok=1;for(int i=0;i<6;i++)if(!pf408_token(&p,&t)){ok=0;break;}if(!ok||!*p){parsed=0;continue;}}
        if(!pf408_mount_candidate(line,m,&best))parsed=0;
    }
    close(fd);
    if(k<0||r.error||r.capped||!r.eof||!parsed){pf408_msg("PF408_MOUNT status=partial_or_unparsed");return;}
    if(best.matches!=1||!best.device_match){pf408_msg("PF408_MOUNT status=ambiguous_or_device_mismatch");return;}
    struct pf408_buf b={{0},0};pf408_put(&b,"PF408_MOUNT status=matched");pf408_key(&b," noexec_option=",best.noexec,10);pf408_emit(&b);
}
static inline void pf408_failed_mprotect(const void *addr,unsigned long len,int prot,int real_errno){
    int incoming=errno;if(!pf408_take_failure())return;
    struct pf408_buf b={{0},0};pf408_put(&b,"PF408_MPROTECT_FAILED");pf408_key(&b," addr=",(uintptr_t)addr,16);pf408_key(&b," len=",len,16);pf408_key(&b," prot=",(unsigned)prot,16);pf408_key(&b," errno=",(unsigned)real_errno,10);pf408_emit(&b);
    uintptr_t a=(uintptr_t)addr,end;if(!pf408_range(a,len,&end)){pf408_msg("PF408_MAP status=range_invalid");errno=incoming;return;}
    int fd=open("/proc/self/maps",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0){pf408_msg("PF408_MAP status=unavailable");errno=incoming;return;}
    struct pf408_reader r={.fd=fd,.limit=PF408_MAP_BYTES};char line[1024];int trunc,k=0,matched=0,mount_checked=0,parse_bad=0;
    while(matched<4&&(k=pf408_next(&r,line,sizeof(line),&trunc))>0){
        struct pf408_map m;
        if(!pf408_parse_map(line,&m)){parse_bad=1;continue;}
        if(!pf408_overlap(a,end,m.lo,m.hi))continue;
        int private_path=!trunc&&m.inode!=0&&pf408_private_path(m.path);
        struct pf408_buf out={{0},0};pf408_put(&out,"PF408_MAP overlap");pf408_key(&out," lo=",m.lo,16);pf408_key(&out," hi=",m.hi,16);pf408_put(&out," perms=");pf408_put(&out,m.perms);pf408_key(&out," offset=",m.offset,16);pf408_key(&out," dev_major=",m.major,16);pf408_key(&out," dev_minor=",m.minor,16);pf408_key(&out," inode=",m.inode,10);pf408_key(&out," private_prefix=",private_path,10);pf408_emit(&out);
        matched++;
        if(private_path&&!mount_checked){mount_checked=1;pf408_mount_report(&m);}
    }
    close(fd);
    struct pf408_buf out={{0},0};pf408_put(&out,"PF408_MAP_SCAN");pf408_key(&out," matches=",matched,10);pf408_key(&out," partial=",r.capped||r.error||parse_bad||matched>=4||!r.eof,10);pf408_key(&out," mount_checked=",mount_checked,10);pf408_emit(&out);
    errno=incoming;
}
#endif
