#!/usr/bin/env python3
"""Host-only exact dual-source APK delta, secondary limited to approved Box64 entry."""
import hashlib,struct,sys,pathlib,zipfile,json
primary,secondary,target,out=map(pathlib.Path,sys.argv[1:5])
BOX="lib/arm64-v8a/libbox64.so"
BOX_SHA="53391471c5db00258c2f96924c9695947940f022dbafc6c96977e5a734eed466"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def dataoff(f,i):
    f.seek(i.header_offset);h=f.read(30)
    assert len(h)==30 and h[:4]==b"PK\x03\x04"
    name,extra=struct.unpack_from("<HH",h,26)
    return i.header_offset+30+name+extra
def equal(a,ao,b,bo,n):
    a.seek(ao);b.seek(bo)
    while n:
        k=min(n,1048576);x=a.read(k);y=b.read(k)
        if len(x)!=k or len(y)!=k or x!=y:return False
        n-=k
    return True
def copy(f,o,n,dst,digest=None):
    f.seek(o)
    while n:
        k=min(n,1048576);data=f.read(k);assert len(data)==k
        dst.write(data)
        if digest:digest.update(data)
        n-=k
sizes=[p.stat().st_size for p in (primary,secondary,target)]
hashes=[sha(p) for p in (primary,secondary,target)]
assert sizes==[92125187,14927199,92129374]
assert hashes==["2c790c4f8d8fdc0ea84cb9a2e0f8ca6e32531c4b6154dc64d9fcdb89d7a34c82","f9ba97abf0ca89bb61564fe7b0862e70b39871559bbe7024592b900c70e95b3f","427f47945c0b6f156626e857de60b6ba5a1ac3e5c6bac9875310af67ed7fbb0d"]
segments=[]
def add(k,o,n):
    if not n:return
    assert n>0 and o>=0
    if k!="S" and segments and segments[-1][0]==k and segments[-1][1]+segments[-1][2]==o:
        q,a,l=segments[-1];segments[-1]=(q,a,l+n)
    else:segments.append((k,o,n))
with zipfile.ZipFile(primary) as a,zipfile.ZipFile(secondary) as s,zipfile.ZipFile(target) as b,primary.open("rb") as af,secondary.open("rb") as sf,target.open("rb") as bf:
    ar={i.filename:i for i in a.infolist()};sr={i.filename:i for i in s.infolist()};br=sorted(b.infolist(),key=lambda i:i.header_offset)
    assert len(ar)==len(a.infolist()) and len(sr)==len(s.infolist()) and len({i.filename for i in br})==len(br)
    si=sr[BOX];bi=b.getinfo(BOX)
    assert si.file_size==bi.file_size==69186768 and si.compress_type==bi.compress_type==8
    with s.open(si) as f:assert hashlib.file_digest(f,"sha256").hexdigest()==BOX_SHA
    with b.open(bi) as f:assert hashlib.file_digest(f,"sha256").hexdigest()==BOX_SHA
    soff=dataoff(sf,si);sn=si.compress_size;bo=dataoff(bf,bi)
    assert sn==bi.compress_size and soff+sn<=sizes[1] and bo+sn<=sizes[2] and equal(sf,soff,bf,bo,sn)
    cursor=0
    for i in br:
        bo=dataoff(bf,i);n=i.compress_size;assert cursor<=bo and bo+n<=sizes[2]
        add("I",cursor,bo-cursor)
        ai=ar.get(i.filename)
        if i.filename==BOX:
            assert n==sn
            add("S",soff,sn)
        elif ai and ai.compress_size==n and ai.compress_type==i.compress_type and ai.CRC==i.CRC and n:
            ao=dataoff(af,ai)
            if equal(af,ao,bf,bo,n):add("C",ao,n)
            else:add("I",bo,n)
        else:add("I",bo,n)
        cursor=bo+n
    add("I",cursor,sizes[2]-cursor)
assert sum(n for k,o,n in segments)==sizes[2] and len(segments)<=8192
assert [(o,n) for k,o,n in segments if k=="S"]==[(soff,sn)]
with out.open("xb") as f,target.open("rb") as b:
    f.write(b"PFDELTA2");f.write(struct.pack(">QQQ",*sizes));f.write(b"".join(bytes.fromhex(h) for h in hashes));f.write(struct.pack(">I",len(segments)))
    for k,o,n in segments:
        f.write(k.encode());f.write(struct.pack(">Q",n))
        if k in ("C","S"):f.write(struct.pack(">Q",o))
        else:copy(b,o,n,f)
assert out.stat().st_size<=2*1024*1024,"dual patch exceeds helper bound"
reconstructed=out.with_suffix(".reconstructed.apk");h=hashlib.sha256();total=0;scount=0
with out.open("rb") as p,primary.open("rb") as a,secondary.open("rb") as s,reconstructed.open("xb") as dst:
    assert p.read(8)==b"PFDELTA2" and list(struct.unpack(">QQQ",p.read(24)))==sizes
    assert [p.read(32).hex() for _ in range(3)]==hashes
    count,=struct.unpack(">I",p.read(4));assert count==len(segments)
    for _ in range(count):
        k=p.read(1);n,=struct.unpack(">Q",p.read(8));assert 0<n<=sizes[2]-total
        if k in (b"C",b"S"):
            o,=struct.unpack(">Q",p.read(8));idx=0 if k==b"C" else 1
            assert n<=sizes[idx] and o<=sizes[idx]-n
            if k==b"S":
                assert (o,n)==(soff,sn);scount+=1;assert scount==1
            copy(a if idx==0 else s,o,n,dst,h)
        else:
            assert k==b"I";copy(p,p.tell(),n,dst,h)
        total+=n
    assert p.read(1)==b"" and total==sizes[2] and scount==1
assert reconstructed.stat().st_size==sizes[2] and h.hexdigest()==hashes[2] and sha(reconstructed)==hashes[2]
assert [sha(p) for p in (primary,secondary,target)]==hashes
print("PF407_BINARY_DUAL_EXACT_RECONSTRUCTION",json.dumps({"source_bytes":sizes[0],"secondary_bytes":sizes[1],"target_bytes":sizes[2],"source_sha256":hashes[0],"secondary_sha256":hashes[1],"target_sha256":hashes[2],"delta_bytes":out.stat().st_size,"patch_sha256":sha(out),"records":len(segments),"secondary_offset":soff,"secondary_length":sn,"secondary_count":scount,"copy_bytes":sum(n for k,o,n in segments if k=="C"),"insert_bytes":sum(n for k,o,n in segments if k=="I")}))
