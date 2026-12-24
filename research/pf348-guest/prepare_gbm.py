"""PF348 isolated GBM variant and append-only standalone PF251B guest.
No Wine disk, Android packaging, renderer policy change, or APK."""
import gzip, hashlib, pathlib, subprocess, sys, zipfile
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"pf342-guest"))
from build import parse,pack
SOURCE="ae52d41e6716638b6ad5d046d1a55ae7a2ce954c224c13c429b7a766cbad27dd"
FIXTURE="7c5daa738d1104f74394a1f1bada517ebacf3fea85a0bf3cc2c7b20ddcdac787"
KERNEL="83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd"
INITRAMFS="248de8bf6ea71b9159c90f999400aa61b314f56179b5becee00a9e7976a4d406"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(p,msg):
    if not p: raise ValueError(msg)
def one(s,a,b):
    need(s.count(a)==1,"expected one exact anchor "+repr(a))
    return s.replace(a,b,1)
def transform(dst):
    source=(HERE.parent/"pf348-virgl-output-layout"/"probe.c").read_bytes()
    need(sha(source)==SOURCE,"source must match prior 7/7 control")
    s=source.decode()
    s=one(s,"#include <stdio.h>", "#include <stdio.h>\n#include <gbm.h>\n#include <fcntl.h>\n#include <unistd.h>")
    s=one(s,"EGLDisplay d=eglGetDisplay(EGL_DEFAULT_DISPLAY); EGLint a,b,n=0; EGLConfig c;",'''int fd=open("/dev/dri/renderD128",O_RDWR);
    if(fd<0){perror("render node");return 2;}
    struct gbm_device *gbm=gbm_create_device(fd);
    if(!gbm){close(fd);return 2;}
    EGLDisplay d=eglGetPlatformDisplay(EGL_PLATFORM_GBM_KHR,gbm,NULL);
    EGLint a,b,n=0; EGLConfig c;''')
    s=one(s,"EGL_SURFACE_TYPE,EGL_PBUFFER_BIT","EGL_SURFACE_TYPE,EGL_WINDOW_BIT")
    s=one(s,"    const EGLint pa[]={EGL_WIDTH,N,EGL_HEIGHT,N,EGL_NONE};\n","")
    s=one(s,"    EGLSurface s=eglCreatePbufferSurface(d,c,pa);\n","")
    s=one(s,"s==EGL_NO_SURFACE || ctx==EGL_NO_CONTEXT || !eglMakeCurrent(d,s,s,ctx)","ctx==EGL_NO_CONTEXT || !eglMakeCurrent(d,EGL_NO_SURFACE,EGL_NO_SURFACE,ctx)")
    s=one(s,"    eglDestroySurface(d,s);eglDestroyContext(d,ctx);eglTerminate(d);","    eglDestroyContext(d,ctx);eglTerminate(d);gbm_device_destroy(gbm);close(fd);")
    start="    printf(\"PF348_RENDERER"
    s=one(s,start,'''    const char *renderer=(const char*)glGetString(GL_RENDERER);
    if(!renderer || strncmp(renderer,"virgl",5)!=0){
        printf("PF348_GBM_RENDERER_REJECTED %s\\n",renderer?renderer:"NULL");return 3;
    }
'''+start)
    # Only context setup/lifetime and renderer identity differ from validated control.
    dst.write_text(s)
    print("PF348_GBM_SOURCE_TRANSFORMED",sha(dst.read_bytes()))
def stage(archive,binary,output):
    need(sha(archive.read_bytes())==FIXTURE,"standalone guest artifact pin")
    output.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        raw=z.read("initramfs.gz")
        need(sha(raw)==INITRAMFS and sha(z.read("kernel"))==KERNEL,"boot file pins")
        for n in ("kernel","firmware/bios-256k.bin","firmware/linuxboot_dma.bin","firmware/vgabios-virtio.bin","firmware/kvmvapic.bin"):
            p=output/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
    entries=parse(gzip.decompress(raw))
    initnames=[n for n,_,_ in entries if n in ("init","./init")]
    need(len(initnames)==1,"exact original init")
    initname=initnames[0];old=[b for n,_,b in entries if n==initname][0]
    anchor=b"  echo PF250_RGBA_END\n"
    # Original generator indent is two spaces. Execute after exact original draw evidence.
    add=b'''  echo PF348_GBM_BEGIN
  /graphics/loader --library-path "$LD_LIBRARY_PATH" /bin/pf348-gbm || {
    rc=$?; echo "PF348_GBM_FAILED rc=$rc"; exit "$rc";
  }
  echo PF348_GBM_END
'''
    new=one(old,anchor,anchor+add)
    need(new.replace(add,b"",1)==old,"original init altered")
    subprocess.run(["/bin/sh","-n"],input=new,check=True)
    drawname=[n for n,_,_ in entries if n in ("bin/draw","./bin/draw")]
    need(len(drawname)==1,"previous known executable")
    drawname=drawname[0]
    target=drawname.replace("draw","pf348-gbm")
    need(not any(n==target for n,_,_ in entries),"unique probe name")
    ino=max(h[0] for _,h,_ in entries)+1
    data=binary.read_bytes()
    need(data[:6]==b"\x7fELF\x02\x01","ELF64")
    output_entries=[]
    for n,h,b in entries:
        output_entries.append((n,h,new if n==initname else b))
        if n==drawname:
            nh=h.copy();nh[0]=ino
            need(nh[4]==1 and (nh[1]&0o170000)==0o100000,"regular executable")
            output_entries.append((target,nh,data))
    result=gzip.compress(pack(output_entries),compresslevel=6,mtime=0)
    actual=parse(gzip.decompress(result))
    unchanged=lambda e:[(n,h,b) for n,h,b in e if n not in (initname,target)]
    need(unchanged(actual)==unchanged(entries),"unrelated standalone guest objects changed")
    need([b for n,_,b in actual if n==target]==[data],"exact guest probe binary")
    need([b for n,_,b in actual if n==initname]==[new],"exact init delta")
    (output/"initramfs.gz").write_bytes(result)
    (output/"init-original.sh").write_bytes(old)
    (output/"init-new.sh").write_bytes(new)
    print("PF348_STANDALONE_ADDITIVE_GUEST_READY",sha(result))
if __name__=="__main__":
    if sys.argv[1]=="source": transform(pathlib.Path(sys.argv[2]))
    elif sys.argv[1]=="stage": stage(*map(pathlib.Path,sys.argv[2:5]))
    else: raise SystemExit("unknown operation")
