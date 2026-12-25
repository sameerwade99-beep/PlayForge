#!/usr/bin/env python3
"""Exact ZIP-aware binary copy/insert patch. Host verification only.
Source/target are already signed APKs. Never changes target bytes or signs anything."""
import hashlib,struct,sys,pathlib,zipfile,json
old,new,out=map(pathlib.Path,sys.argv[1:4])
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
oldsha,newsha=sha(old),sha(new);oldsize=old.stat().st_size;newsize=new.stat().st_size
segments=[]
def add(kind,offset,length):
    if not length:return
    assert length>0 and offset>=0
    if segments and segments[-1][0]==kind and segments[-1][1]+segments[-1][2]==offset:
        k,o,n=segments[-1];segments[-1]=(k,o,n+length)
    else:segments.append((kind,offset,length))
with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b,old.open("rb") as af,new.open("rb") as bf:
    ar={i.filename:i for i in a.infolist()};br=sorted(b.infolist(),key=lambda i:i.header_offset);cursor=0
    assert len(ar)==len(a.infolist()) and len({i.filename for i in br})==len(br)
    for i in br:
        bo=dataoff(bf,i);n=i.compress_size;assert cursor<=bo and bo+n<=newsize
        add("I",cursor,bo-cursor)
        ai=ar.get(i.filename)
        if ai and ai.compress_size==n and ai.compress_type==i.compress_type and ai.CRC==i.CRC and n:
            ao=dataoff(af,ai)
            if equal(af,ao,bf,bo,n):add("C",ao,n)
            else:add("I",bo,n)
        else:add("I",bo,n)
        cursor=bo+n
    add("I",cursor,newsize-cursor)
assert sum(n for k,o,n in segments)==newsize and len(segments)<=8192
def copy(f,o,n,dst,digest=None):
    f.seek(o)
    while n:
        k=min(n,1048576);data=f.read(k);assert len(data)==k
        dst.write(data)
        if digest:digest.update(data)
        n-=k
with out.open("wb") as f,new.open("rb") as b:
    f.write(b"PFDELTA1");f.write(struct.pack(">QQ",oldsize,newsize));f.write(bytes.fromhex(oldsha)+bytes.fromhex(newsha));f.write(struct.pack(">I",len(segments)))
    for k,o,n in segments:
        f.write(k.encode());f.write(struct.pack(">Q",n))
        if k=="C":f.write(struct.pack(">Q",o))
        else:copy(b,o,n,f)
# Independently read patch records and reconstruct real target into separate file.
reconstructed=out.with_suffix(".reconstructed.apk");h=hashlib.sha256();total=0
with out.open("rb") as p,old.open("rb") as a,reconstructed.open("wb") as dst:
    assert p.read(8)==b"PFDELTA1"
    s,t=struct.unpack(">QQ",p.read(16));assert (s,t)==(oldsize,newsize)
    assert p.read(32).hex()==oldsha and p.read(32).hex()==newsha
    count,=struct.unpack(">I",p.read(4));assert count==len(segments)
    for _ in range(count):
        k=p.read(1);n,=struct.unpack(">Q",p.read(8));assert n>0 and total+n<=newsize
        if k==b"C":
            o,=struct.unpack(">Q",p.read(8));assert o+n<=oldsize
            copy(a,o,n,dst,h)
        else:
            assert k==b"I";copy(p,p.tell(),n,dst,h)
        total+=n
    assert p.read(1)==b"" and total==newsize
assert reconstructed.stat().st_size==newsize and h.hexdigest()==newsha and sha(reconstructed)==newsha
print("PF389_BINARY_DELTA_EXACT_RECONSTRUCTION",json.dumps({"source_bytes":oldsize,"target_bytes":newsize,"delta_bytes":out.stat().st_size,"copy_bytes":sum(n for k,o,n in segments if k=="C"),"insert_bytes":sum(n for k,o,n in segments if k=="I"),"records":len(segments),"source_sha256":oldsha,"target_sha256":newsha,"patch_sha256":sha(out)}))
