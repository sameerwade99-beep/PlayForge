/* PlayForge PF355: read-only FUSE view of an approved manifest over private VirtIO serial.
 * No host paths in the protocol, no network, no write RPC. Standalone guest prototype. */
#define _GNU_SOURCE
#define FUSE_USE_VERSION 31
#define _FILE_OFFSET_BITS 64
#include <fuse3/fuse.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>
#define MAX_FILES 10000
#define MAX_NODES 50000
#define MAX_TOTAL (128ULL*1024*1024*1024)
#define MAX_READ (1024U*1024)
#define MAGIC 0x50463535U
struct node { char *path; unsigned id; uint64_t size; int dir; };
static struct node nodes[MAX_NODES];
static unsigned num_nodes, num_files;
static uint64_t aggregate;
static int port_fd=-1, broken;
static int lookup(const char *path) {
    for(unsigned i=0;i<num_nodes;i++) if(!strcmp(nodes[i].path,path)) return (int)i;
    return -1;
}
static int conflict(const char *path) {
    for(unsigned i=0;i<num_nodes;i++) if(!strcasecmp(nodes[i].path,path)) return (int)i;
    return -1;
}
static int valid(const char *s) {
    size_t n=strlen(s);
    if(!n||n>4096||s[0]=='/'||s[n-1]=='/')return 0;
    for(const unsigned char *p=(const unsigned char*)s;*p;p++)if(*p<32||*p==127||*p=='\\'||*p==':')return 0;
    const char *p=s;
    while(*p){
        const char *end=strchr(p,'/'); if(!end)end=p+strlen(p);
        size_t k=(size_t)(end-p);
        if(!k||k>255||(k==1&&*p=='.')||(k==2&&p[0]=='.'&&p[1]=='.')||end[-1]=='.'||end[-1]==' ')return 0;
        p=*end?end+1:end;
    }
    return 1;
}
static int add(const char *path,int dir,unsigned id,uint64_t size) {
    int old=conflict(path);
    if(old>=0)return dir&&nodes[old].dir&&!strcmp(path,nodes[old].path)?0:-1;
    if(num_nodes>=MAX_NODES)return -1;
    char *copy=strdup(path);if(!copy)return -1;
    nodes[num_nodes++]=(struct node){copy,id,size,dir};
    return 0;
}
static int load_manifest(const char *path) {
    FILE *f=fopen(path,"re");if(!f)return -1;
    char line[8192], full[4098];
    int rc=-1;
    if(add("/",1,0,0))goto end;
    while(fgets(line,sizeof line,f)){
        char *nl=strchr(line,'\n');if(!nl||nl[1])goto end;*nl=0;
        char *tab=strchr(line,'\t');if(!tab)goto end;*tab++=0;
        char *name=strchr(tab,'\t');if(!name)goto end;*name++=0;
        if(!valid(name)||num_files>=MAX_FILES)goto end;
        if(!line[0]||strspn(line,"0123456789")!=strlen(line)||!tab[0]||strspn(tab,"0123456789")!=strlen(tab))goto end;
        errno=0;char *ep=NULL;unsigned long id=strtoul(line,&ep,10);
        if(errno||!ep||*ep||id==0||id>0x7fffffffUL)goto end;
        errno=0;unsigned long long size=strtoull(tab,&ep,10);
        if(errno||!ep||*ep||size>MAX_TOTAL-aggregate)goto end;
        for(unsigned i=0;i<num_nodes;i++)if(!nodes[i].dir&&nodes[i].id==(unsigned)id)goto end;
        snprintf(full,sizeof full,"/%s",name);
        for(char *p=full+1;*p;p++)if(*p=='/'){*p=0;if(add(full,1,0,0))goto end;*p='/';}
        if(add(full,0,(unsigned)id,size))goto end;
        aggregate+=size;num_files++;
    }
    if(num_files&&!ferror(f))rc=0;
end:fclose(f);return rc;
}
static void be32(unsigned char *p,uint32_t v){p[0]=v>>24;p[1]=v>>16;p[2]=v>>8;p[3]=v;}
static uint32_t get32(const unsigned char *p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static int io_all(int fd,void *buf,size_t n,int wr) {
    unsigned char *p=buf;
    while(n){ssize_t k=wr?write(fd,p,n):read(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=(size_t)k;}
    return 0;
}
static int request(unsigned int id,uint64_t offset,unsigned count,char *dst){
    if(broken||port_fd<0||!count||count>MAX_READ)return -EIO;
    unsigned char hdr[24],rsp[12];
    be32(hdr,MAGIC);be32(hdr+4,1);be32(hdr+8,id);
    be32(hdr+12,(uint32_t)(offset>>32));be32(hdr+16,(uint32_t)offset);be32(hdr+20,count);
    if(io_all(port_fd,hdr,sizeof hdr,1)||io_all(port_fd,rsp,sizeof rsp,0)||
        get32(rsp)!=MAGIC||get32(rsp+4)!=0||get32(rsp+8)!=count||io_all(port_fd,dst,count,0)){
        broken=1;return -EIO;
    }
    return (int)count;
}
static void *initialize(struct fuse_conn_info *conn,struct fuse_config *cfg){
    conn->max_read=MAX_READ;cfg->kernel_cache=0;cfg->auto_cache=0;cfg->direct_io=1;
    cfg->entry_timeout=0;cfg->attr_timeout=0;cfg->negative_timeout=0;
    return NULL;
}
static int attrs(const char *path,struct stat *st,struct fuse_file_info *fi){
    (void)fi;int i=lookup(path);if(i<0)return -ENOENT;
    memset(st,0,sizeof *st);st->st_ino=(ino_t)i+1;
    st->st_uid=1000;st->st_gid=1000;
    st->st_mode=nodes[i].dir?(S_IFDIR|0555):(S_IFREG|0444);
    st->st_nlink=nodes[i].dir?2:1;st->st_size=(off_t)nodes[i].size;
    return 0;
}
static int readdir_ro(const char *path,void *buf,fuse_fill_dir_t fill,off_t off,
                     struct fuse_file_info *fi,enum fuse_readdir_flags flags){
    (void)fi;(void)flags;
    int dir=lookup(path);if(dir<0)return -ENOENT;if(!nodes[dir].dir)return -ENOTDIR;
    if(off<0)return -EINVAL;
    off_t pos=0;
    if(off<=pos&&fill(buf,".",NULL,pos+1,0))return 0;
    pos++;
    if(off<=pos&&fill(buf,"..",NULL,pos+1,0))return 0;
    pos++;
    size_t plen=strlen(path);
    for(unsigned i=1;i<num_nodes;i++){
        const char *n=nodes[i].path;
        if(strncmp(n,path,plen))continue;
        const char *child;
        if(!strcmp(path,"/"))child=n+1;
        else {if(n[plen]!='/')continue;child=n+plen+1;}
        if(!*child||strchr(child,'/'))continue;
        if(off<=pos&&fill(buf,child,NULL,pos+1,0))return 0;
        pos++;
    }
    return 0;
}
static int open_ro(const char *path,struct fuse_file_info *fi){
    int i=lookup(path);if(i<0)return -ENOENT;if(nodes[i].dir)return -EISDIR;
    if((fi->flags&O_ACCMODE)!=O_RDONLY||(fi->flags&(O_TRUNC|O_APPEND)))return -EROFS;
    if(broken)return -EIO;
    fi->fh=(uint64_t)i+1;fi->direct_io=1;fi->keep_cache=0;
    return 0;
}
static int read_ro(const char *path,char *buf,size_t count,off_t offset,struct fuse_file_info *fi){
    int i=lookup(path);if(i<0)return -ENOENT;if(nodes[i].dir)return -EISDIR;
    if(!fi||fi->fh!=(uint64_t)i+1||offset<0||count>MAX_READ)return -EINVAL;
    if(broken)return -EIO;
    uint64_t at=(uint64_t)offset;if(at>=nodes[i].size||count==0)return 0;
    if(count>nodes[i].size-at)count=(size_t)(nodes[i].size-at);
    return request(nodes[i].id,at,(unsigned)count,buf);
}
static int access_ro(const char *path,int mask){
    int i=lookup(path);if(i<0)return -ENOENT;
    if(mask&W_OK)return -EROFS;
    return 0;
}
static const struct fuse_operations ops={.init=initialize,.getattr=attrs,.readdir=readdir_ro,.open=open_ro,.read=read_ro,.access=access_ro};
static int verify_port(const char *arg){
    if(strncmp(arg,"/dev/vport",10)||strspn(arg+10,"0123456789p")!=strlen(arg+10)||!arg[10])return -1;
    char path[256],name[128];
    if(snprintf(path,sizeof path,"/sys/class/virtio-ports/%s/name",arg+5)>=(int)sizeof path)return -1;
    FILE *f=fopen(path,"re");if(!f)return -1;
    int ok=fgets(name,sizeof name,f)&&!strcmp(name,"playforge.read355\n");fclose(f);
    return ok?0:-1;
}
int main(int argc,char **argv){
    if(argc==3&&!strcmp(argv[1],"--validate-manifest"))return load_manifest(argv[2])?2:0;
    if(argc!=2||verify_port(argv[1])||load_manifest("/pf355-manifest.tsv")){fprintf(stderr,"PF355_FUSE_INVALID_SOURCE\n");return 2;}
    struct stat st;
    if(lstat("/mnt/game355",&st)||!S_ISDIR(st.st_mode)){fprintf(stderr,"PF355_FUSE_INVALID_MOUNT\n");return 2;}
    port_fd=open(argv[1],O_RDWR|O_CLOEXEC|O_NOFOLLOW);
    if(port_fd<0){perror("PF355_FUSE_PORT");return 2;}
    if(fstat(port_fd,&st)||!S_ISCHR(st.st_mode)){close(port_fd);return 2;}
    char *args[]={"pf355-fuse","-f","-s","-o","ro,allow_other,default_permissions,nodev,nosuid,max_read=1048576","/mnt/game355",NULL};
    int rc=fuse_main(6,args,&ops,NULL);
    close(port_fd);
    for(unsigned i=0;i<num_nodes;i++)free(nodes[i].path);
    return rc;
}
