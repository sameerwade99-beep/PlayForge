#define _GNU_SOURCE
#include <assert.h>
#include <sys/mman.h>
#include <stdio.h>
#include <unistd.h>
#include "pf408_locale.h"
#include "pf408_mprotect_diag.h"
static void locale_test(void){
    assert(!setenv("LC_ALL","C",1)&&setlocale(LC_ALL,"C"));
    assert(pf406_global_c_verified());
    errno=EINTR;char *native=nl_langinfo(CODESET);int expected_errno=errno;
    assert(native&&strcmp(native,"ANSI_X3.4-1968")==0);
    errno=EINTR;char *mapped=pf408_guest_nl_langinfo(14);
    assert(mapped&&!strcmp(mapped,native)&&errno==expected_errno);
    char ascii[]="ASCII",utf8[]="UTF-8";
    assert(!strcmp(pf408_normalize_codeset(ascii,1),"ANSI_X3.4-1968"));
    assert(pf408_normalize_codeset(ascii,0)==ascii&&pf408_normalize_codeset(utf8,1)==utf8);
    assert(!setenv("LC_ALL","POSIX",1)&&setlocale(LC_ALL,"C")&&pf406_global_c_verified());
    assert(!strcmp(pf408_guest_nl_langinfo(14),"ANSI_X3.4-1968"));
    assert(setlocale(LC_ALL,"C.UTF-8")&&!pf406_global_c_verified());
    native=nl_langinfo(CODESET);assert(native&&!strcmp(native,"UTF-8"));
    assert(!strcmp(pf408_guest_nl_langinfo(14),native));
    errno=0;assert(!pf408_guest_nl_langinfo(1)&&errno==ENOTSUP);
    puts("PF408_REAL_HOST_CODESET_AND_C_ONLY_ALIAS_SEMANTICS_OK");
}
static void parser_test(void){
    struct pf408_map m;
    assert(pf408_parse_map("1000-2000 r-xp 00000100 08:01 123 /data/user/0/test/prefix/drive_c/windows/system32/ntdll.dll",&m));
    assert(m.lo==0x1000&&m.hi==0x2000&&m.offset==0x100&&m.major==8&&m.minor==1&&m.inode==123&&!strcmp(m.perms,"r-xp"));
    uintptr_t end;
    assert(pf408_range(0x1800,0x100,&end)&&end==0x1900&&pf408_overlap(0x1800,end,m.lo,m.hi));
    assert(!pf408_overlap(0x2000,0x2100,m.lo,m.hi)&&!pf408_overlap(0x800,0x1000,m.lo,m.hi));
    assert(!pf408_range(UINTPTR_MAX-3,4,&end)&&!pf408_range(0x1000,0,&end));
    struct pf408_map bad;
    assert(!pf408_parse_map("fffffffffffffffff-2000 r-xp 0 08:01 2 /x",&bad));
    assert(!pf408_parse_map("2000-1000 r-xp 0 08:01 2 /x",&bad));
    assert(!pf408_parse_map("1000-2000 q-xp 0 08:01 2 /x",&bad));
    assert(!pf408_parse_map("1000-2000 r-xp 0 08:01",&bad));
    assert(!setenv("WINEPREFIX","/data/user/0/test/prefix",1));
    pf408_capture_prefix();assert(pf408_private_path(m.path));
    assert(!pf408_private_path("/data/user/0/test/prefix-other/a"));
    assert(!pf408_private_path("/data/user/0/test/prefix/x (deleted)"));
    assert(!pf408_private_path("/data/user/0/test/prefix/../x"));
    assert(!pf408_private_path("/data/user/0/test/prefix/with space"));
    struct pf408_mount b={0,0,0,0};
    assert(pf408_mount_candidate("1 0 8:1 / / rw,relatime - ext4 /dev/a rw",&m,&b)&&b.best==1&&b.device_match&&!b.noexec);
    assert(pf408_mount_candidate("2 1 8:1 / /data rw,noexec,relatime - ext4 /dev/a rw",&m,&b)&&b.best==5&&b.device_match&&b.noexec);
    assert(pf408_mount_candidate("3 2 8:1 / /data/user rw,noexecfoo,relatime - ext4 /dev/a rw",&m,&b)&&b.best==10&&b.device_match&&!b.noexec);
    assert(pf408_mount_candidate("4 2 9:1 / /data/user/0 rw,noexec - ext4 /dev/b rw",&m,&b)&&b.best==12&&!b.device_match&&b.noexec);
    assert(pf408_mount_candidate("5 2 8:1 / /data/user/0 rw - ext4 /dev/a rw",&m,&b)&&b.matches==2);
    int fd[2];assert(!pipe(fd));assert(write(fd[1],"abcdefghijkl\n",13)==13);close(fd[1]);
    struct pf408_reader r={.fd=fd[0],.limit=32};char line[8];int trunc;
    assert(pf408_next(&r,line,sizeof(line),&trunc)==1&&trunc&&!strcmp(line,"abcdefg"));
    assert(pf408_next(&r,line,sizeof(line),&trunc)==0&&r.eof);close(fd[0]);
    assert(!pipe(fd));assert(write(fd[1],"abcdefghijkl\n",13)==13);close(fd[1]);
    struct pf408_reader q={.fd=fd[0],.limit=4};
    assert(pf408_next(&q,line,sizeof(line),&trunc)==0&&q.capped&&!q.eof);close(fd[0]);
    puts("PF408_MAP_PARSER_OVERFLOW_OVERLAP_PRIVATE_PATH_MOUNT_AMBIGUITY_AND_SCAN_BOUNDS_OK");
}
int main(int argc,char **argv){
    (void)argv;
    if(argc==1){locale_test();parser_test();return 0;}
    assert(argc==2);pf408_capture_prefix();
    /* Actual host EINVAL from unaligned own code address; no successful
     * protection change and not an Android policy/SELinux simulation. */
    uintptr_t a=(uintptr_t)(void*)&main|1u;
    int ret=mprotect((void*)a,1,PROT_READ);
    int saved=errno;
    assert(ret==-1&&saved==EINVAL);
    pf408_failed_mprotect((void*)a,1,PROT_READ,saved);
    assert(errno==saved&&ret==-1);
    puts("PF408_ACTUAL_HOST_FAILED_MPROTECT_ERRNO_PRESERVED_NO_CHANGE");
    return 0;
}
