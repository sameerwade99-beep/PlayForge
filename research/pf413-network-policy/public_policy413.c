#include "public_policy413.h"
#include <netinet/in.h>
#include <string.h>
/* Conservative union of IANA IPv4 special-purpose reservations (2026-12-08),
 * plus multicast and all future/reserved top blocks. Some IANA anycasts are
 * globally reachable; deliberately deny them for this first mode. */
static const struct pf413_cidr special[]={
 {0x00000000u,8},{0x0a000000u,8},{0x64400000u,10},{0x7f000000u,8},
 {0xa9fe0000u,16},{0xac100000u,12},{0xc0000000u,24},{0xc0000200u,24},
 {0xc01fc400u,24},{0xc034c100u,24},{0xc0586300u,24},{0xc0a80000u,16},
 {0xc0af3000u,24},{0xc6120000u,15},{0xc6336400u,24},{0xcb007100u,24},
 {0xe0000000u,4},{0xf0000000u,4}
};
static uint32_t mask(unsigned bits){return bits==32?UINT32_MAX:(UINT32_MAX<<(32-bits));}
static int contains(struct pf413_cidr c,uint32_t ip){return (ip&mask(c.bits))==c.network;}
enum pf413_result pf413_public_only(const struct pf413_policy *p,uint64_t generation,
                                  int socktype,const struct sockaddr *dst,socklen_t len){
    if(!p||!generation||generation!=p->generation||p->explicit_opt_in!=1||
       p->validated_network!=1||p->complete_route_snapshot!=1||p->vpn_absent!=1||
       !p->local_count||p->local_count>PF413_LOCAL_MAX)return PF413_DENY_STATE;
    /* A malformed or incomplete route snapshot invalidates the entire session,
     * not just one destination. Default 0/0 does not belong in local blocks. */
    for(size_t i=0;i<p->local_count;i++){
        struct pf413_cidr q=p->local[i];
        if(q.bits==0||q.bits>32||(q.network&mask(q.bits))!=q.network)return PF413_DENY_STATE;
    }
    if(!dst||len!=(socklen_t)sizeof(struct sockaddr_in)||
       (socktype!=SOCK_STREAM&&socktype!=SOCK_DGRAM))return PF413_DENY_SHAPE;
    struct sockaddr_in a;memcpy(&a,dst,sizeof a);
    if(a.sin_family!=AF_INET||a.sin_port==0)return PF413_DENY_SHAPE;
    /* Ordinary guest connections cannot issue raw DNS/DoT to resolvers. A
     * separate reviewed platform DNS broker is needed; not implemented here. */
    if(ntohs(a.sin_port)==53||ntohs(a.sin_port)==853)return PF413_DENY_SHAPE;
    uint32_t ip=ntohl(a.sin_addr.s_addr);
    for(size_t i=0;i<sizeof special/sizeof special[0];i++)if(contains(special[i],ip))return PF413_DENY_SPECIAL;
    for(size_t i=0;i<p->local_count;i++)if(contains(p->local[i],ip))return PF413_DENY_LOCAL;
    return PF413_ALLOW_PUBLIC;
}
