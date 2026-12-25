#!/usr/bin/env python3
"""Minimal Android-only PF356 packaging preflight. Reuse every non-code signed PF355 payload byte.
No signing, no external native source, no Flutter code compilation. Strict source and DEX
class comparison, exact manifest/version boundary, resources and all non-code data preserved."""
import copy, hashlib, json, pathlib, re, shutil, subprocess, sys, zipfile

def records(z):
    infos=[i for i in z.infolist() if not i.is_dir()]
    assert len(infos)==len({i.filename for i in infos}), "Duplicate APK ZIP entries"
    for i in infos:
        p=pathlib.PurePosixPath(i.filename)
        assert not p.is_absolute() and ".." not in p.parts and "\\" not in i.filename
    return {i.filename:i for i in infos}

def sha(z,n):
    with z.open(n) as stream: return hashlib.file_digest(stream,"sha256").hexdigest()

def item(z,n):
    i=z.getinfo(n);return (i.file_size,sha(z,n),i.compress_type)

def dex(n): return re.fullmatch(r"classes(?:[2-9]|[1-9][0-9]+)?\.dex",n) is not None
def signer_meta(n):
    return re.fullmatch(r"META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))",n,re.I) is not None

def protected(n):
    return n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","assets/pf343/","lib/arm64-v8a/")) and n!="lib/arm64-v8a/libapp.so"

def stage_flutter(base,destination):
    with zipfile.ZipFile(base) as z:
        r=records(z)
        assets=[n for n in r if n.startswith("assets/flutter_assets/")]
        assert assets and "assets/flutter_assets/AssetManifest.bin" in r
        for n in assets:
            p=destination/n.removeprefix("assets/")
            p.parent.mkdir(parents=True,exist_ok=True)
            with z.open(n) as src,p.open("wb") as out:shutil.copyfileobj(src,out)
            with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==sha(z,n)
        for n in r:
            if re.fullmatch(r"lib/(?:armeabi-v7a|arm64-v8a|x86|x86_64)/libapp\.so",n):
                p=destination/n.split("/")[1]/"app.so"
                p.parent.mkdir(parents=True,exist_ok=True)
                with z.open(n) as src,p.open("wb") as out:shutil.copyfileobj(src,out)
        print("PF356_FLUTTER_COMPILED_ASSETS_REUSED count="+str(len(assets)))

def manifest_tree(apk,aapt2):
    return subprocess.check_output([aapt2,"dump","xmltree","--file","AndroidManifest.xml",str(apk)],text=True)

def verify_manifest(base,shell,aapt2,evidence):
    old=manifest_tree(base,aapt2);new=manifest_tree(shell,aapt2)
    def scrub(text,v):
        lines=text.splitlines(keepends=True)
        ix=[i for i,line in enumerate(lines) if re.search(r"A:\s+(?:android:|http://schemas\.android\.com/apk/res/android:)versionCode\(0x0101021b\)=",line)]
        assert len(ix)==1,(ix,text[:300])
        line=lines[ix[0]]
        assert re.search(r"(?:0x"+format(v,"x")+r"|\b"+str(v)+r")\s*$",line),line
        lines[ix[0]]=re.sub(r"(?:0x"+format(v,"x")+r"|\b"+str(v)+r")(\s*)$",r"<VERSION>\1",line)
        return "".join(lines)
    (evidence/"old-manifest.txt").write_text(old);(evidence/"new-manifest.txt").write_text(new)
    old_normalized=scrub(old,355);new_normalized=scrub(new,356)
    if old_normalized!=new_normalized:
        import difflib
        (evidence/"manifest-difference.txt").write_text("".join(difflib.unified_diff(old_normalized.splitlines(keepends=True),new_normalized.splitlines(keepends=True))))
        raise AssertionError("AndroidManifest XML tree changes beyond versionCode")
    print("PF356_MANIFEST_ONLY_VERSION_355_TO_356_OK")

def class_map(apk,work,baksmali):
    result={}
    with zipfile.ZipFile(apk) as z:
        ns=sorted(n for n in records(z) if dex(n))
        assert ns and "classes.dex" in ns
        for n in ns:
            source=work/n;out=work/(n+".smali")
            source.write_bytes(z.read(n))
            subprocess.run(["java","-cp",baksmali,"org.jf.baksmali.Main","disassemble","--sequential-labels","--use-locals","-o",str(out),str(source)],check=True)
            for p in sorted(out.rglob("*.smali")):
                k=p.relative_to(out).as_posix()
                assert k not in result,("duplicate DEX class",k)
                result[k]=p
    return result

def audit_dex(base,shell,work,evidence,baksmali):
    olddir=work/"old-dex";newdir=work/"new-dex";olddir.mkdir();newdir.mkdir()
    a=class_map(base,olddir,baksmali);b=class_map(shell,newdir,baksmali)
    families=("FixedSession315","AndroidDirectBridge355","GuestRead355")
    def family(n):
        for f in families:
            if n.startswith("com/playforge/playforge/"):
                stem=n.removeprefix("com/playforge/playforge/").removesuffix(".smali")
                if stem==f or stem.startswith(f+"$") or stem.startswith(f+"-"):return f
        return None
    def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    added=sorted(set(b)-set(a));removed=sorted(set(a)-set(b));changed=sorted(n for n in set(a)&set(b) if h(a[n])!=h(b[n]))
    report={"old_classes":len(a),"new_classes":len(b),"added":added,"removed":removed,"changed":changed}
    (evidence/"dex-class-delta.json").write_text(json.dumps(report,indent=2)+"\n")
    print("PF356_DEX_CLASS_DELTA",json.dumps(report,sort_keys=True))
    unexpected=[n for n in added+removed+changed if family(n) is None]
    # Generated BuildConfig may explicitly expose versionCode. Verify only that field changes.
    bc="com/playforge/playforge/BuildConfig.smali"
    if bc in unexpected and bc in changed:
        x=a[bc].read_text();y=b[bc].read_text()
        assert x!=y
        assert re.sub(r"(\.field [^\n]* VERSION_CODE:I = )0x163\b",r"\g<1>0x164",x)==y
        unexpected.remove(bc)
    # D8 can widen the encoding of a literal/branch as the global DEX string
    # index/offset table moves. Compare the complete symbolic operand text:
    # only these encoding-width suffixes are equivalent, never a changed operand,
    # added/removed class, reordered instruction, metadata or branch target.
    def normalized_width(text):
        text=re.sub(r'(?m)^([ \t]*const-string)/jumbo(?=[ \t]+[vp][0-9]+,[ \t]*")',r'\1',text)
        text=re.sub(r'(?m)^([ \t]*goto)/(?:16|32)(?=[ \t]+:[A-Za-z0-9_]+[ \t]*$)',r'\1',text)
        return text
    import difflib
    equivalent=[]
    remaining=[]
    diagnostics={}
    for n in unexpected:
        if n not in changed:remaining.append(n);continue
        x=a[n].read_text();y=b[n].read_text()
        delta="".join(difflib.unified_diff(x.splitlines(keepends=True),y.splitlines(keepends=True),fromfile="PF355/"+n,tofile="PF356/"+n))
        eq=normalized_width(x)==normalized_width(y)
        diagnostics[n]={"encoding_width_only":eq,"exact_diff":delta}
        print("PF356_DEX_UNEXPECTED_RAW_CLASS",n,"encoding_width_only="+str(eq))
        print(delta[:12000])
        if eq:equivalent.append(n)
        else:remaining.append(n)
    (evidence/"dex-encoding-difference-proof.json").write_text(json.dumps(diagnostics,indent=2)+"\n")
    report["symbolic_encoding_width_only"]=equivalent
    report["unexpected_semantic_or_other_changes"]=remaining
    (evidence/"dex-class-delta.json").write_text(json.dumps(report,indent=2)+"\n")
    assert not remaining,("Unexpected DEX class changes",remaining)
    if equivalent:print("PF356_DEX_WIDTH_ONLY_EQUIVALENCE_OK",json.dumps(equivalent))
    assert set(family(n) for n in added+removed+changed if family(n))==set(families)
    bridge="\n".join(p.read_text() for n,p in b.items() if family(n)=="AndroidDirectBridge355")
    assert "PF356_ANDROID_DIRECT_TRANSPORT" in bridge
    assert "Landroid/system/Os;->poll" in bridge
    fixed=b["com/playforge/playforge/FixedSession315.smali"].read_text()
    assert "diagnosticReport356" in fixed
    assert "awaitHeader356" in b["com/playforge/playforge/GuestRead355.smali"].read_text()
    print("PF356_DEX_ONLY_REVIEWED_KOTLIN_CLASS_DELTA_OK")

def repack(base,shell,candidate,evidence,aapt2,work,baksmali):
    verify_manifest(base,shell,aapt2,evidence)
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(shell) as b:
        ar,br=records(a),records(b)
        resources=[n for n in ar if n=="resources.arsc" or n.startswith("res/")]
        assert "resources.arsc" in resources
        assert set(resources)=={n for n in br if n=="resources.arsc" or n.startswith("res/")},"Resource name set changed"
        changed=[n for n in resources if ar[n].file_size!=br[n].file_size or sha(a,n)!=sha(b,n)]
        assert not changed,("Resource table or compiled resources changed",changed)
        print("PF356_RESOURCE_BYTES_EXACT_FOR_DEX_LINKAGE count="+str(len(resources)))
    audit_dex(base,shell,work,evidence,baksmali)
    # v2 APK signing block and any v1 certificate entries are not copied to unsigned candidate.
    # Every other non-code entry retains original uncompressed bytes and compression method.
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(shell) as b,zipfile.ZipFile(candidate,"w",allowZip64=True) as out:
        ar,br=records(a),records(b)
        for n,i in ar.items():
            if dex(n) or n=="AndroidManifest.xml" or signer_meta(n):continue
            info=copy.copy(i);info.extra=b"";info.flag_bits=0;info._compresslevel=1
            with a.open(n) as src,out.open(info,"w") as dst:shutil.copyfileobj(src,dst,1024*1024)
        for n in sorted(n for n in br if dex(n) or n=="AndroidManifest.xml"):
            info=copy.copy(br[n]);info.extra=b"";info.flag_bits=0
            with b.open(n) as src,out.open(info,"w") as dst:shutil.copyfileobj(src,dst,1024*1024)
    verify_retained(base,candidate,evidence,shell)

def verify_retained(base,candidate,evidence,shell=None):
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(candidate) as b:
        ar,br=records(a),records(b)
        remain={n for n in ar if not dex(n) and n!="AndroidManifest.xml" and not signer_meta(n)}
        actual={n for n in br if not dex(n) and n!="AndroidManifest.xml" and not signer_meta(n)}
        assert actual==remain,("Non-code entry inventory changed",sorted(actual-remain),sorted(remain-actual))
        assert not any(signer_meta(n) for n in br),"Unexpected signing META-INF in unsigned candidate"
        pins={}
        for n in sorted(remain):
            v=item(a,n);w=item(b,n)
            assert v==w,("Retained APK entry changed",n)
            pins[n]={"bytes":v[0],"sha256":v[1],"compression":v[2]}
        assert sum(protected(n) for n in remain)==296
        assert "assets/library355/trusted-direct.bin" in pins
        assert pins["assets/library355/trusted-direct.bin"]["sha256"]=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
        assert any(x.startswith("assets/flutter_assets/") for x in remain)
        if shell:
            with zipfile.ZipFile(shell) as s:
                sr=records(s)
                code={n for n in br if n=="AndroidManifest.xml" or dex(n)}
                assert code=={n for n in sr if n=="AndroidManifest.xml" or dex(n)}
                for n in code:assert b.getinfo(n).file_size==s.getinfo(n).file_size and sha(b,n)==sha(s,n),n
        report={"unchanged_noncode_entries":len(remain),"unchanged_protected_count":296,
                "unchanged_flutter_assets":sum(n.startswith("assets/flutter_assets/") for n in remain),
                "unchanged_native_libraries":sum(n.startswith("lib/") for n in remain),
                "retained":pins}
        (evidence/"retained-payload-proof.json").write_text(json.dumps(report,indent=2)+"\n")
        print("PF356_ALL_NONCODE_BYTES_UNCHANGED",json.dumps({k:v for k,v in report.items() if k!="retained"},sort_keys=True))

if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="stage-flutter":stage_flutter(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]))
    elif mode=="repack":
        base,shell,candidate,evidence,work=map(pathlib.Path,sys.argv[2:7])
        repack(base,shell,candidate,evidence,sys.argv[7],work,sys.argv[8])
    elif mode=="verify":
        verify_retained(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]),pathlib.Path(sys.argv[4]),pathlib.Path(sys.argv[5]))
    else:raise ValueError(mode)
