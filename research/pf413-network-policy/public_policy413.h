/* PF413 source-only public IPv4 egress predicate.
 * Not a network backend. Calls no system networking functions.
 * All addresses in policy CIDRs are host-order u32; socket destinations
 * are checked after translation by the eventual backend. */
#ifndef PF413_PUBLIC_POLICY_H
#define PF413_PUBLIC_POLICY_H
#include <stddef.h>
#include <stdint.h>
#include <sys/socket.h>
#define PF413_LOCAL_MAX 64
struct pf413_cidr { uint32_t network; unsigned bits; };
struct pf413_policy {
    uint64_t generation;
    unsigned explicit_opt_in, validated_network, complete_route_snapshot, vpn_absent;
    size_t local_count;
    struct pf413_cidr local[PF413_LOCAL_MAX];
};
enum pf413_result { PF413_DENY_STATE=0,PF413_DENY_SHAPE,PF413_DENY_SPECIAL,PF413_DENY_LOCAL,PF413_ALLOW_PUBLIC };
enum pf413_result pf413_public_only(const struct pf413_policy *p, uint64_t generation,
                                  int socktype, const struct sockaddr *dst, socklen_t len);
#endif
