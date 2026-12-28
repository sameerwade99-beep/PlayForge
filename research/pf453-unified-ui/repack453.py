#!/usr/bin/env python3
"""PF453 UI-only retained APK packaging: exactly kernel and typed manifest version."""
import copy, hashlib, json, pathlib, re, shutil, struct, subprocess, sys, zipfile
from typing import BinaryIO
UI='assets/flutter_assets/kernel_blob.bin'
MAN='AndroidManifest.xml'
BASE_SHA='ee182e3ce35b8a8621f5f28a4cf67b653b8b02f94c786d492c8ee181424777b5'
BASE_KERNEL_SHA='88184a01ac2e1f640fb8499ba6d3ff72d3eda253cf8d8007421001895e5e00b2'
CHANGE={UI,MAN}
def digest(f: BinaryIO, limit=None):
    h=hashlib.sha256()
    while limit is None or limit:
        b=f.read(1048576 if limit is None else min(limit,1048576))
        if not b:
            assert limit in (None,0)
            break
        h.update(b)
        if limit is not None: limit-=len(b)
    return h.hexdigest()
def file_sha(p):
    with p.open('rb') as f:return digest(f)
def entries(z):
    names=[i.filename for i in z.infolist() if not i.is_dir()]
    assert len(set(names))==len(names)
    return set(names)
def pin(z,n):
    with z.open(n) as f:return {'bytes':z.getinfo(n).file_size,'sha256':digest(f),'compression':z.getinfo(n).compress_type}
def encoded_sha(z,n):
    i=z.getinfo(n); f=z.fp; f.seek(i.header_offset); h=f.read(30)
    assert len(h)==30 and h[:4]==b'PK\x03\x04'
    name,extra=struct.unpack_from('<HH',h,26)
    f.seek(i.header_offset+30+name+extra)
    return digest(f,i.compress_size)
def signature_entry(n):
    return bool(re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))',n,re.I))
def version_axml(data):
    # Validate binary XML structure and a single root attribute by Android resource ID.
    kind,hs,total=struct.unpack_from('<HHI',data)
    assert kind==3 and hs==8 and total==len(data)
    offset=hs; resource_map=None; roots=0; matches=[]
    while offset<total:
        typ,head,size=struct.unpack_from('<HHI',data,offset)
        assert 8<=head<=size and offset+size<=total
        if typ==0x0180:
            assert resource_map is None and head==8 and (size-head)%4==0
            resource_map=struct.unpack_from('<'+'I'*((size-head)//4),data,offset+head)
        if typ==0x0102:
            roots+=1
            assert resource_map is not None and head==16 and size>=36
            _,_,start,stride,count,_,_,_=struct.unpack_from('<IIHHHHHH',data,offset+16)
            assert start>=20 and stride==20 and 16+start+stride*count<=size
            for a in range(count):
                at=offset+16+start+stride*a
                ns,name,raw,sz,res0,dt,value=struct.unpack_from('<IIIHBBI',data,at)
                if name<len(resource_map) and resource_map[name]==0x0101021b:
                    assert roots==1 and ns!=0xffffffff and raw==0xffffffff and sz==8 and res0==0 and dt in (0x10,0x11) and value==452
                    matches.append(at+16)
        offset+=size
    assert offset==total and roots>0 and len(matches)==1
    x=matches[0]; out=bytearray(data);struct.pack_into('<I',out,x,453)
    assert out[:x]==data[:x] and out[x+4:]==data[x+4:] and out[x:x+4]==struct.pack('<I',453)
    return bytes(out)
def xmltree(apk,aapt2):
    return subprocess.check_output([aapt2,'dump','xmltree','--file',MAN,str(apk)],text=True)
def scrub(text,v):
    rows=[re.sub(r' \(line=[0-9]+\)$','',x) for x in text.splitlines()]
    idx=[i for i,l in enumerate(rows) if re.search(r'A:\s+(?:android:|http://schemas\.android\.com/apk/res/android:)versionCode\(0x0101021b\)=',l)]
    assert len(idx)==1 and re.search(r'(?:0x'+format(v,'x')+r'|\b'+str(v)+r')\s*$',rows[idx[0]])
    rows[idx[0]]=re.sub(r'(?:0x'+format(v,'x')+r'|\b'+str(v)+r')\s*$','<VERSION>',rows[idx[0]])
    return rows
def verify(base,candidate,bundle,evidence,aapt2,oldpins):
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(candidate) as b:
        old=entries(a);new=entries(b); retain={n for n in old if n not in CHANGE and not signature_entry(n)}
        assert new-{n for n in new if signature_entry(n)}==retain|CHANGE
        assert oldpins=={n:pin(a,n) for n in old}
        assert pin(a,UI)['sha256']==BASE_KERNEL_SHA
        proof={}
        for n in sorted(retain):
            p=pin(a,n); assert p==pin(b,n),n
            assert encoded_sha(a,n)==encoded_sha(b,n),n
            proof[n]=p
        assert b.read(MAN)==version_axml(a.read(MAN))
        assert pin(b,UI)['sha256']==file_sha(bundle/'kernel_blob.bin')
        oldtree,newtree=xmltree(base,aapt2),xmltree(candidate,aapt2)
        assert scrub(oldtree,452)==scrub(newtree,453)
        (evidence/'old-manifest.txt').write_text(oldtree)
        (evidence/'new-manifest.txt').write_text(newtree)
        proof.update({n:pin(b,n) for n in CHANGE})
        proof.update({n:pin(b,n) for n in new if signature_entry(n)})
        (evidence/'all-entry-pins.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
        changes={n:{'old':pin(a,n),'new':pin(b,n)} for n in CHANGE}
        result={'all_retained_raw_streams':len(retain),'dex':sum(bool(re.fullmatch(r'classes(?:[0-9]+)?\.dex',n)) for n in retain),'native':sum(n.startswith('lib/') for n in retain),'other_flutter':sum(n.startswith('assets/flutter_assets/') for n in retain),'changes':changes}
        assert result['other_flutter']==11
        (evidence/'retained-payload-proof.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
        print('PF453_ONLY_KERNEL_BLOB_AND_TYPED_VERSION; retained raw streams',len(retain), 'dex',result['dex'],'native',result['native'])
def repack(base,bundle,candidate,evidence,aapt2,oldpins):
    assert file_sha(base)==BASE_SHA and not candidate.exists()
    with zipfile.ZipFile(base) as a:
        old=entries(a)
        files={'assets/flutter_assets/'+str(f.relative_to(bundle)):f for f in bundle.rglob('*') if f.is_file()}
        expected={n for n in old if n.startswith('assets/flutter_assets/')}
        assert set(files)==expected and len(expected)==12,(sorted(set(files)-expected),sorted(expected-set(files)))
        assert oldpins=={n:pin(a,n) for n in old}
        assert {n for n,f in files.items() if file_sha(f)!=pin(a,n)['sha256']}=={UI}
        new_manifest=version_axml(a.read(MAN))
        manifest_info=copy.copy(a.getinfo(MAN));kernel_info=copy.copy(a.getinfo(UI))
        remove=sorted(CHANGE|{n for n in old if signature_entry(n)})
    shutil.copyfile(base,candidate)
    subprocess.run(['zip','-qd',str(candidate)]+remove,check=True)
    with zipfile.ZipFile(candidate,'a',allowZip64=True) as out:
        for i in (manifest_info,kernel_info):
            i.extra=b'';i.flag_bits=0;i._compresslevel=1
        out.writestr(manifest_info,new_manifest)
        with (bundle/'kernel_blob.bin').open('rb') as inp,out.open(kernel_info,'w') as dst:
            shutil.copyfileobj(inp,dst,1048576)
    with zipfile.ZipFile(candidate) as z,candidate.open('rb') as f:
        f.seek(z.start_dir-16);assert f.read(16)!=b'APK Sig Block 42'
    verify(base,candidate,bundle,evidence,aapt2,oldpins)
if __name__=='__main__':
    mode=sys.argv[1];base,bundle,candidate,evidence=map(pathlib.Path,sys.argv[2:6]);aapt2=sys.argv[6];oldpins=json.loads(pathlib.Path(sys.argv[7]).read_text())
    if mode=='repack':repack(base,bundle,candidate,evidence,aapt2,oldpins)
    elif mode=='verify':verify(base,candidate,bundle,evidence,aapt2,oldpins)
    else:raise ValueError(mode)
