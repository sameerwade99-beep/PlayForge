/* Exact libslirp public ABI restricted local synthetic ARP and deny fixture.
 * No external endpoint, no game, no credentials. Host test runs only in a
 * loopback-only network namespace with syscall observation. */
#include <slirp/libslirp.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned replies, errors, pollfds, registered;
static const unsigned char mac[6]={0x52,0x54,0,0x12,0x34,0x56};
static const unsigned char gip[4]={10,0,2,15},vip[4]={10,0,2,2};
static slirp_ssize_t packet(const void *data,size_t n,void *opaque){
    (void)opaque;const unsigned char *p=data;
    if(n>=42 && !memcmp(p,mac,6) && p[12]==8 && p[13]==6 &&
       p[20]==0 && p[21]==2 && !memcmp(p+28,vip,4) &&
       !memcmp(p+32,mac,6) && !memcmp(p+38,gip,4)) replies++;
    else errors++;
    return (slirp_ssize_t)n;
}
static void guest_error(const char*m,void*o){(void)m;(void)o;errors++;}
static int64_t clock_ns(void*o){(void)o;return 0;}
static void *timer_new(SlirpTimerCb cb,void*co,void*o){(void)cb;(void)co;(void)o;return calloc(1,1);}
static void timer_free(void*t,void*o){(void)o;free(t);}
static void timer_mod(void*t,int64_t when,void*o){(void)t;(void)when;(void)o;}
static void reg(int f,void*o){(void)f;(void)o;registered++;}
static void unreg(int f,void*o){(void)f;(void)o;assert(registered>0);registered--;}
static void notify(void*o){(void)o;}
static int add(int f,int e,void*o){(void)f;(void)e;(void)o;return (int)pollfds++;}
static int events(int i,void*o){(void)i;(void)o;return 0;}
static void write16(unsigned char*p,unsigned v){p[0]=(unsigned char)(v>>8);p[1]=(unsigned char)v;}
static unsigned checksum(const unsigned char*p,size_t n){unsigned s=0;while(n>1){s+=((unsigned)p[0]<<8)|p[1];p+=2;n-=2;}if(n)s+=(unsigned)p[0]<<8;while(s>>16)s=(s&65535)+(s>>16);return (~s)&65535;}
int main(void){
    SlirpConfig cfg={0};cfg.version=4;cfg.restricted=1;cfg.in_enabled=true;
    assert(inet_pton(AF_INET,"10.0.2.0",&cfg.vnetwork)==1);
    assert(inet_pton(AF_INET,"255.255.255.0",&cfg.vnetmask)==1);
    assert(inet_pton(AF_INET,"10.0.2.2",&cfg.vhost)==1);
    assert(inet_pton(AF_INET,"10.0.2.15",&cfg.vdhcp_start)==1);
    assert(inet_pton(AF_INET,"10.0.2.3",&cfg.vnameserver)==1);
    cfg.disable_host_loopback=true;cfg.disable_dns=true;cfg.disable_dhcp=true;
    SlirpCb cb={.send_packet=packet,.guest_error=guest_error,.clock_get_ns=clock_ns,
        .timer_new=timer_new,.timer_free=timer_free,.timer_mod=timer_mod,
        .register_poll_fd=reg,.unregister_poll_fd=unreg,.notify=notify};
    Slirp*s=slirp_new(&cfg,&cb,NULL);assert(s);printf("PF413_SLIRP_ACTUAL_VERSION=%s\n",slirp_version_string());
    unsigned char arp[60]={0};memset(arp,255,6);memcpy(arp+6,mac,6);arp[12]=8;arp[13]=6;
    arp[15]=1;arp[16]=8;arp[18]=6;arp[19]=4;arp[21]=1;memcpy(arp+22,mac,6);memcpy(arp+28,gip,4);memcpy(arp+38,vip,4);
    slirp_input(s,arp,sizeof(arp));assert(replies==1&&errors==0);
    puts("PF413_SLIRP_SYNTHETIC_LOCAL_ARP_REPLY_EXACT");
    unsigned char udp[60]={0};udp[0]=0x52;udp[1]=0x55;memcpy(udp+2,vip,4);memcpy(udp+6,mac,6);udp[12]=8;udp[13]=0;
    unsigned char*ip=udp+14;ip[0]=0x45;write16(ip+2,29);ip[8]=64;ip[9]=17;memcpy(ip+12,gip,4);
    const unsigned char testnet[4]={203,0,113,1};memcpy(ip+16,testnet,4);write16(ip+10,checksum(ip,20));
    write16(ip+20,40000);write16(ip+22,7000);write16(ip+24,9);ip[28]=0x41;
    slirp_input(s,udp,sizeof(udp));uint32_t timeout=0;slirp_pollfds_fill(s,&timeout,add,NULL);slirp_pollfds_poll(s,0,events,NULL);
    assert(pollfds==0&&registered==0);slirp_cleanup(s);
    puts("PF413_SLIRP_RESTRICTED_TEST_NET_NO_HOST_SOCKET");
    return 0;
}
