"""Read only authenticated ZIP entries via HTTPS byte-range; verify every
extracted file against previously retained SHA-256 pins. Never download root
disk. If Range is unavailable, fail closed (no whole-archive fallback)."""
import hashlib,io,os,pathlib,re,sys,zipfile,requests,urllib.parse
repo,run,commit,artifact,size,digest,output,mode,pinsfile=sys.argv[1:]
size=int(size);out=pathlib.Path(output);pins=pathlib.Path(pinsfile)
token=os.environ["GH_TOKEN"]
api="https://api.github.com/repos/"+repo
headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json"}
def metadata(path):
    r=requests.get(api+path,headers=headers,timeout=(10,30));r.raise_for_status();return r.json()
r=metadata("/actions/runs/"+run);assert r["head_sha"]==commit and r["conclusion"]=="success"
a=metadata("/actions/artifacts/"+artifact)
assert a["workflow_run"]["id"]==int(run) and a["size_in_bytes"]==size and a["digest"]=="sha256:"+digest and not a["expired"]
r=requests.get(api+"/actions/artifacts/"+artifact+"/zip",headers=headers,allow_redirects=False,stream=True,timeout=(10,30))
assert r.status_code in (301,302,303,307,308),r.status_code
url=r.headers["Location"];r.close()
u=urllib.parse.urlparse(url);assert u.scheme=="https" and u.netloc and not u.username and not u.password
class Remote(io.RawIOBase):
    def __init__(self):self.pos=0;self.transferred=0
    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.pos
    def seek(self,o,w=io.SEEK_SET):
        p=o if w==0 else self.pos+o if w==1 else size+o
        if p<0:raise OSError("negative seek")
        self.pos=p;return p
    def read(self,n=-1):
        if n<0:n=size-self.pos
        n=min(n,size-self.pos)
        if n<=0:return b""
        assert n<=64*1024*1024 and self.transferred+n<=128*1024*1024,"byte bound"
        end=self.pos+n-1
        with requests.get(url,headers={"Range":f"bytes={self.pos}-{end}","Accept-Encoding":"identity"},allow_redirects=False,stream=True,timeout=(10,60)) as q:
            assert q.status_code==206,("range unsupported",q.status_code)
            assert q.headers.get("Content-Range")==f"bytes {self.pos}-{end}/{size}",q.headers.get("Content-Range")
            assert int(q.headers.get("Content-Length","-1"))==n
            b=q.raw.read(n+1)
            assert len(b)==n
        self.pos+=n;self.transferred+=n;return b
expected={}
for line in pins.read_text().splitlines():
    h,n=line.split("  ",1);n=n.removeprefix("./")
    assert re.fullmatch(r"[0-9a-f]{64}",h) and n not in expected
    expected[n]=h
remote=Remote()
with zipfile.ZipFile(remote) as z:
    names=z.namelist()
    if mode=="root":
        wanted={n:n for n in expected if n!="firmware/vgabios-virtio.bin"}
        assert "bzImage" in wanted and "root-bootstrap.cpio.gz" in wanted
    elif mode=="vgabios":
        matches=[n for n in names if n=="vgabios-virtio.bin" or n.endswith("/vgabios-virtio.bin")]
        assert len(matches)==1
        wanted={matches[0]:"firmware/vgabios-virtio.bin"}
    else:raise ValueError(mode)
    for member,dest in wanted.items():
        assert names.count(member)==1 and ".." not in pathlib.PurePosixPath(dest).parts
        info=z.getinfo(member);assert not info.is_dir() and 0<info.file_size<=64*1024*1024
        target=out/dest;target.parent.mkdir(parents=True,exist_ok=True)
        d=hashlib.sha256()
        with z.open(info) as f,target.open("xb") as g:
            while b:=f.read(1024*1024):d.update(b);g.write(b)
        assert target.stat().st_size==info.file_size and d.hexdigest()==expected[dest],dest
        print("PF386_EXACT_RANGE_MEMBER",dest,info.file_size,d.hexdigest())
print("PF386_RANGE_TRANSFER_BYTES",remote.transferred,"of_full",size)
