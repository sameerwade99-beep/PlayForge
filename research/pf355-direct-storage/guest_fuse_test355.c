/* Validate actual guest access as the unprivileged Wine user: no game code, only synthetic files. */
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <grp.h>
int main(int argc,char **argv){
    if(argc!=2)return 2;
    if(setgroups(0,NULL)||setgid(1000)||setuid(1000)){perror("guest uid");return 2;}
    if(!strcmp(argv[1],"success")){
        int f=open("/mnt/game355/data/large.rpf",O_RDONLY);
        if(f<0){perror("read source");return 3;}
        unsigned char got[400];
        off_t start=1048576-99;
        if(pread(f,got,sizeof got,start)!=(ssize_t)sizeof got)return 4;
        for(unsigned i=0;i<sizeof got;i++)if(got[i]!=(unsigned char)((start+i)*19))return 5;
        struct stat st;if(fstat(f,&st)||st.st_size!=2097152+777)return 6;
        close(f);
        f=open("/mnt/game355/data/empty.rpf",O_RDONLY);
        if(f<0||read(f,got,1)!=0)return 7;
        close(f);
        f=open("/mnt/game355/GTA5.exe",O_WRONLY|O_TRUNC);
        if(f>=0){close(f);return 8;}
        if(errno!=EROFS&&errno!=EACCES&&errno!=EPERM)return 9;
        if(open("/mnt/game355/unapproved.exe",O_RDONLY)>=0||errno!=ENOENT)return 10;
        f=open("/mnt/game355/generated.tmp",O_CREAT|O_WRONLY,0600);
        if(f>=0){close(f);return 11;}
        if(errno!=EROFS&&errno!=EACCES&&errno!=EPERM)return 12;
        puts("PF355_FUSE_GUEST_UID1000_RANDOM_READ_AND_WRITE_REJECTION_OK");
        return 0;
    }
    if(!strcmp(argv[1],"removed")){
        int f=open("/mnt/game355/failure.rpf",O_RDONLY);
        if(f<0 && errno==EIO){puts("PF355_FUSE_GUEST_SOURCE_REMOVED_REJECTED");return 0;}
        if(f<0)return 13;
        unsigned char b=0;
        ssize_t n=read(f,&b,1);
        int e=errno;close(f);
        if(n>=0||e!=EIO)return 14;
        puts("PF355_FUSE_GUEST_SOURCE_REMOVED_REJECTED");
        return 0;
    }
    return 2;
}
