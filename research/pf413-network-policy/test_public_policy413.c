/* No network calls. All destinations are synthetic classification inputs. */
#include "public_policy413.h"
#include <assert.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
static struct pf413_policy p={.generation=7,.explicit_opt_in=1,.validated_network=1,.complete_route_snapshot=1,.vpn_absent=1,
 .local_count=3,.local={{0x0b162100u,24},{0x0c000001u,32},{0x0d000000u,8}}};
static enum pf413_result test(uint32_t ip,int port,int kind){
 struct sockaddr_in a={.sin_family=AF_INET,.sin_port=htons((uint16_t)port),.sin_addr.s_addr=htonl(ip)};
 return pf413_public_only(&p,7,kind,(const struct sockaddr*)&a,sizeof a);
}
int main(void){
 const uint32_t blocked[]={0,0x00ffffff,0x0a000000,0x0affffff,0x64400000,0x647fffff,
 0x7f000001,0x7fffffff,0xa9fe0000,0xa9feffff,0xac100000,0xac1fffff,
 0xc0000000,0xc00000ff,0xc0000200,0xc00002ff,0xc01fc400,0xc01fc4ff,
 0xc034c100,0xc034c1ff,0xc0586300,0xc05863ff,0xc0a80000,0xc0a8ffff,
 0xc0af3000,0xc0af30ff,0xc6120000,0xc613ffff,0xc6336400,0xc63364ff,
 0xcb007100,0xcb0071ff,0xe0000000,0xefffffff,0xf0000000,0xffffffff};
 for(size_t i=0;i<sizeof blocked/sizeof blocked[0];i++)assert(test(blocked[i],443,SOCK_STREAM)==PF413_DENY_SPECIAL);
 assert(test(0x0b162100,443,SOCK_STREAM)==PF413_DENY_LOCAL);
 assert(test(0x0b1621ff,443,SOCK_DGRAM)==PF413_DENY_LOCAL);
 assert(test(0x0c000001,443,SOCK_DGRAM)==PF413_DENY_LOCAL);
 assert(test(0x0dffffff,443,SOCK_STREAM)==PF413_DENY_LOCAL);
 assert(test(0x0b162200,443,SOCK_STREAM)==PF413_ALLOW_PUBLIC);
 assert(test(0x0c000002,27015,SOCK_DGRAM)==PF413_ALLOW_PUBLIC);
 assert(test(0x0e000001,0,SOCK_STREAM)==PF413_DENY_SHAPE);
 assert(test(0x0e000001,53,SOCK_DGRAM)==PF413_DENY_SHAPE);
 assert(test(0x0e000001,853,SOCK_STREAM)==PF413_DENY_SHAPE);
 assert(test(0x0e000001,443,SOCK_RAW)==PF413_DENY_SHAPE);
 struct sockaddr_in a={.sin_family=AF_INET,.sin_port=htons(443),.sin_addr.s_addr=htonl(0x0e000001)};
 struct sockaddr_in6 v6={0};v6.sin6_family=AF_INET6;v6.sin6_port=htons(443);
 assert(pf413_public_only(&p,7,SOCK_STREAM,(struct sockaddr*)&v6,sizeof v6)==PF413_DENY_SHAPE);
 assert(pf413_public_only(&p,7,SOCK_STREAM,(struct sockaddr*)&a,sizeof a-1)==PF413_DENY_SHAPE);
 assert(pf413_public_only(&p,8,SOCK_STREAM,(struct sockaddr*)&a,sizeof a)==PF413_DENY_STATE);
 assert(pf413_public_only(&p,0,SOCK_STREAM,(struct sockaddr*)&a,sizeof a)==PF413_DENY_STATE);
 p.explicit_opt_in=0;assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);p.explicit_opt_in=1;
 p.validated_network=0;assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);p.validated_network=1;
 p.complete_route_snapshot=0;assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);p.complete_route_snapshot=1;
 p.vpn_absent=0;assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);p.vpn_absent=1;
 p.local_count=0;assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);p.local_count=65;
 assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);p.local_count=1;
 p.local[0].bits=0;assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);
 p.local[0].bits=33;assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);
 p.local[0].bits=24;p.local[0].network=0x0b162101;
 assert(test(0x0e000001,443,SOCK_STREAM)==PF413_DENY_STATE);
 puts("PF413_PUBLIC_ONLY_IPV4_SPECIAL_LOCAL_ROUTE_GENERATION_DNS_RAW_AND_MALFORMED_NEGATIVES_PASS_NO_SOCKET_CALLS");
 return 0;
}
