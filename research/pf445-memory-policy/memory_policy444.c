#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/sysmacros.h>
#include <unistd.h>

/* Research-only classification of inert synthetic bytes. No byte is executed,
 * no fallback or modification of any executable, no RWX mapping, no paths logged. */
#define NAME "synthetic-memory-policy.bin"
#define MAX_BYTES (1024u*1024u)
#define MAX_SMAPS (4u*1024u*1024u)
static int same(const struct stat *a,const struct stat *b) {
    return a->st_dev==b->st_dev && a->st_ino==b->st_ino &&
           a->st_uid==b->st_uid && a->st_size==b->st_size &&
           S_ISREG(b->st_mode) && (b->st_mode&07777)==0600;
}
static int zeros(int fd,size_t size) {
    unsigned char buf[4096]; size_t off=0;
    while(off<size) {
        size_t n=size-off<sizeof(buf)?size-off:sizeof(buf);
        ssize_t r=pread(fd,buf,n,(off_t)off);
        if(r<0 && errno==EINTR)continue;
        if(r<=0)return 0;
        for(ssize_t i=0;i<r;i++)if(buf[i]!=0)return 0;
        off+=(size_t)r;
    }
    unsigned char x; return pread(fd,&x,1,(off_t)size)==0;
}
static int token(const char *s,const char *name) {
    while(*s) {
        while(*s==' '||*s=='\t')s++;
        size_t n=strcspn(s," \t\r\n");
        if(n==strlen(name)&&memcmp(s,name,n)==0)return 1;
        if(!n)break;
        s+=n;
    }
    return 0;
}
/* Bounded self only; a missing/malformed/partial observation is UNKNOWN, never
 * asserted policy. Do not expose raw mapping names, addresses or unrelated lines. */
static void meta(const char *name,const char *phase,const void *p,size_t size,const struct stat *file) {
    FILE *f=fopen("/proc/self/smaps","re");
    if(!f){printf("PF444_MAP case=%s phase=%s status=unavailable\n",name,phase);return;}
    uintptr_t a=(uintptr_t)p;unsigned long long z=(unsigned long long)a+size;
    char line[1024],perm[5]={0}; int found=0,selected=0,flag=0,bad=0,rd=0,wr=0,ex=0,me=0;
    unsigned long bytes=0;
    while(fgets(line,sizeof(line),f)) {
        size_t n=strlen(line);bytes+=n;
        if(bytes>MAX_SMAPS||!n||line[n-1]!='\n'){bad=1;break;}
        unsigned long long lo,hi,offset,ino;unsigned maj,min;char ps[5]={0};
        int exact=sscanf(line,"%llx-%llx %4s %llx %x:%x %llu",&lo,&hi,ps,&offset,&maj,&min,&ino)==7;
        if(exact) {
            if(selected)break;
            if(lo<hi && lo<z && hi>(unsigned long long)a) {
                selected=1;found++;
                if(lo>(unsigned long long)a||hi<z||strlen(ps)!=4)bad=1;
                if(file && (lo!=(unsigned long long)a||offset!=0||ino!=(unsigned long long)file->st_ino||
                  maj!=major(file->st_dev)||min!=minor(file->st_dev)||ps[3]!='p'))bad=1;
                if(!file && (ino!=0||ps[3]!='p'))bad=1;
                memcpy(perm,ps,sizeof(perm));
            }
        } else if(selected && !strncmp(line,"VmFlags:",8)) {
            if(flag++)bad=1;
            rd=token(line+8,"rd");wr=token(line+8,"wr");ex=token(line+8,"ex");me=token(line+8,"me");
        }
    }
    if(ferror(f))bad=1;
    fclose(f);
    if(found!=1||flag!=1||bad||rd!=(perm[0]=='r')||wr!=(perm[1]=='w')||ex!=(perm[2]=='x')) {
        printf("PF444_MAP case=%s phase=%s status=incomplete_or_ambiguous\n",name,phase);return;
    }
    printf("PF444_MAP case=%s phase=%s status=observed permissions=%s may_exec=%d\n",name,phase,perm,me);
}
static void context(void) {
    char b[160];int fd=open("/proc/self/attr/current",O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(fd<0){puts("PF444_CONTEXT status=unavailable");return;}
    ssize_t r=read(fd,b,sizeof(b));int closed=close(fd);
    if(r<=0||r>=(ssize_t)sizeof(b)||closed){puts("PF444_CONTEXT status=unavailable");return;}
    while(r>0&&(b[r-1]=='\n'||b[r-1]=='\0'))r--;
    if(r<1){puts("PF444_CONTEXT status=unavailable");return;}
    for(ssize_t i=0;i<r;i++) {
        unsigned char x=b[i];
        if(!((x>='a'&&x<='z')||(x>='A'&&x<='Z')||(x>='0'&&x<='9')||
             x=='_'||x==':'||x==','||x=='.'||x=='-')) {
            puts("PF444_CONTEXT status=unavailable");return;
        }
    }
    b[r]=0;printf("PF444_CONTEXT status=observed value=%s\n",b);
}
static int check_case(const char *name,int fd,size_t size,int dirty,const struct stat *file) {
    int flags=MAP_PRIVATE|(file?0:MAP_ANONYMOUS);
    int prot=PROT_READ|(dirty?PROT_WRITE:0);
    errno=0;void *p=mmap(NULL,size,prot,flags,fd,0);
    int maperr=errno;
    if(p==MAP_FAILED) {
        printf("PF444_CASE name=%s mmap_rc=-1 mmap_errno=%d mprotect=not_attempted\n",name,maperr);
        return 0;
    }
    if(dirty){volatile unsigned char *v=p;v[0]=0x5a;}
    meta(name,"before",p,size,file);
    errno=0;int rc=mprotect(p,size,PROT_READ|PROT_EXEC);int err=errno;
    printf("PF444_CASE name=%s mmap_rc=0 mmap_errno=0 mprotect_rc=%d mprotect_errno=%d bytes_never_executed=1\n",name,rc,err);
    meta(name,"after",p,size,file);
    errno=0;int un=munmap(p,size);int ue=errno;
    printf("PF444_UNMAP case=%s rc=%d errno=%d\n",name,un,ue);
    return un==0;
}
int main(int argc,char **argv) {
    (void)argv;
    if(argc!=1)return 20;
    if(setvbuf(stdout,NULL,_IOLBF,0))return 20;
    long page=sysconf(_SC_PAGESIZE);
    if(page<4096||page>65536||(page&(page-1)))return 21;
    size_t size=(0x72000u+(size_t)page-1u)&~((size_t)page-1u);
    if(size>MAX_BYTES||size<(size_t)page)return 21;
    struct stat cwd; if(stat(".",&cwd)||!S_ISDIR(cwd.st_mode)||cwd.st_uid!=getuid()||(cwd.st_mode&07777)!=0700)return 22;
    int fd=open(NAME,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);
    if(fd<0)return 23;
    int clean=0,readonly=-1,identified=0;struct stat original,again,identity;
    if(fstat(fd,&identity)||!S_ISREG(identity.st_mode)||identity.st_uid!=getuid()||(identity.st_mode&07777)!=0600)goto finish;
    identified=1;
    if(ftruncate(fd,(off_t)size)||fstat(fd,&original)||!S_ISREG(original.st_mode)||
       original.st_dev!=identity.st_dev||original.st_ino!=identity.st_ino||original.st_uid!=getuid()||original.st_size!=(off_t)size||(original.st_mode&07777)!=0600)goto finish;
    if(close(fd)){fd=-1;goto finish;}fd=-1;
    readonly=open(NAME,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if(readonly<0||fstat(readonly,&again)||!same(&original,&again)||!zeros(readonly,size))goto finish;
    struct statvfs fs;
    printf("PF444_POLICY_RESEARCH_ONLY_NO_WINE_NO_MAPPED_BYTE_EXECUTION page=%ld bytes=%zu uid=%lu\n",page,size,(unsigned long)getuid());
    context();
    if(!fstatvfs(readonly,&fs))
        printf("PF444_FILE_METADATA dev_major=%x dev_minor=%x inode=%llu mode=0600 noexec=%d\n",major(original.st_dev),minor(original.st_dev),(unsigned long long)original.st_ino,!!(fs.f_flag&ST_NOEXEC));
    else {int e=errno;printf("PF444_FILE_METADATA status=unavailable errno=%d\n",e);}
    /* These independent fixed inert observations are not fallback or loader paths. */
    int a=check_case("FILE_CLEAN_R_TO_RX",readonly,size,0,&original);
    int b=check_case("FILE_DIRTY_RW_TO_RX",readonly,size,1,&original);
    int c=check_case("ANON_DIRTY_RW_TO_RX",-1,size,1,NULL);
    if(a&&b&&c&&fstat(readonly,&again)==0&&same(&original,&again)&&zeros(readonly,size)) {
        puts("PF444_SYNTHETIC_FILE_BYTES_UNCHANGED");clean=1;
    }
finish:
    if(fd>=0&&close(fd))clean=0;
    if(readonly>=0&&close(readonly))clean=0;
    /* The filename is fixed inside our exclusively created private temp directory.
     * Refuse deletion if the original identity was replaced. */
    if(identified) {
        if(lstat(NAME,&again)||again.st_dev!=identity.st_dev||again.st_ino!=identity.st_ino||!S_ISREG(again.st_mode)||again.st_uid!=getuid()||
           (again.st_mode&07777)!=0600||unlink(NAME))clean=0;
        else puts("PF444_SYNTHETIC_FILE_REMOVED");
    } else clean=0;
    if(!clean)return 24;
    puts("PF444_POLICY_CLASSIFICATION_COMPLETE_NOT_GAME_OR_SELINUX_ATTRIBUTION");
    return 0;
}
