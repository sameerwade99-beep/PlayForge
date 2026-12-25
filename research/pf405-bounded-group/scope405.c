/* PF405 upstream-kernel self-restriction only. No Android policy relaxation. */
#define _GNU_SOURCE
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <linux/audit.h>
#include <linux/sched.h>
#if defined(__aarch64__)
#define PF_ARCH AUDIT_ARCH_AARCH64
#elif defined(__x86_64__) && !defined(__ILP32__)
#define PF_ARCH AUDIT_ARCH_X86_64
#else
#error unsupported architecture
#endif
#define DENY(n,e) BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(n),0,1),BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|(e))
int pf405_filter(void){
    struct sock_filter b[]={
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
       BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,PF_ARCH,1,0),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
#if defined(__x86_64__)
       BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,0x40000000U,0,1),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
#endif
       DENY(SYS_setsid,EPERM),DENY(SYS_setpgid,EPERM),DENY(SYS_unshare,EPERM),DENY(SYS_setns,EPERM),
#ifdef SYS_clone3
       DENY(SYS_clone3,ENOSYS),
#endif
       DENY(SYS_ptrace,EPERM),DENY(SYS_process_vm_writev,EPERM),
#ifdef SYS_pidfd_getfd
       DENY(SYS_pidfd_getfd,EPERM),
#endif
       BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,SYS_clone,0,3),
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,args[0])),
       BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,CLONE_PARENT|CLONE_NEWNS|CLONE_NEWCGROUP|CLONE_NEWUTS|CLONE_NEWIPC|CLONE_NEWUSER|CLONE_NEWPID|CLONE_NEWNET,0,1),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW),
    };
    struct sock_fprog p={.len=(unsigned short)(sizeof(b)/sizeof(*b)),.filter=b};
    if(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0))return -1;
    if(prctl(PR_GET_NO_NEW_PRIVS,0,0,0,0)!=1){errno=EPERM;return -1;}
    return prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p);
}

/* Protect anchor and guardian against directed or group-wide signaling by
 * fixed guest children. Existing kernel policy remains fully in force. */
#define CHECK_TARGET(n) \
 BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(n),0,8), \
 BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,args[0])), \
 BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(uint32_t)anchor,4,0), \
 BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(uint32_t)guardian,3,0), \
 BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,0,2,0), \
 BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,0x80000000U,1,0), \
 BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW), \
 BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM), \
 BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS)
int pf405_protect(int anchor,int guardian){
    if(anchor<=1||guardian<=1||anchor==guardian){errno=EINVAL;return -1;}
    struct sock_filter b[]={
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
       BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,PF_ARCH,1,0),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
       BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
#if defined(__x86_64__)
       BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,0x40000000U,0,1),
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
#endif
       CHECK_TARGET(SYS_kill),CHECK_TARGET(SYS_tkill),CHECK_TARGET(SYS_tgkill),
       CHECK_TARGET(SYS_rt_sigqueueinfo),CHECK_TARGET(SYS_rt_tgsigqueueinfo),
#ifdef SYS_pidfd_send_signal
       DENY(SYS_pidfd_send_signal,EPERM),
#endif
       BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW),
    };
    struct sock_fprog p={.len=(unsigned short)(sizeof(b)/sizeof(*b)),.filter=b};
    return prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p);
}
