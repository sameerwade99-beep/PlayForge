#!/usr/bin/env python3
"""PF360 app-only preflight: pinned PF356 payload plus one verified guest asset.
Retain exact old non-code bytes/compression, exact compiled resources/manifest,
and auditable symbolic DEX source-scoped delta. Never signs."""
import copy,difflib,hashlib,json,pathlib,re,shutil,sys,zipfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf356-socket-wait"))
from repack_unsigned356 import records,sha,item,dex,signer_meta,protected,manifest_tree,class_map
from dex_relocation360 import prove, method_blocks
NEW_ASSET="assets/library360/trusted-graphics.bin"
NEW_SHA="f03722724c99e537aa3910850de8cc09289f3e9ce07a343c90010320540f34cb"
NEW_BYTES=37094690
PKG="com/playforge/playforge/"
FILES=("FixedSession315.kt","MainActivity.kt","GameLibrary301.kt")
def verify_manifest(base,shell,aapt2,evidence):
    old,new=manifest_tree(base,aapt2),manifest_tree(shell,aapt2)
    def scrub(text,v):
        rows=text.splitlines(keepends=True)
        idx=[i for i,l in enumerate(rows) if re.search(r"A:\s+(?:android:|http://schemas\.android\.com/apk/res/android:)versionCode\(0x0101021b\)=",l)]
        assert len(idx)==1
        assert re.search(r"(?:0x"+format(v,"x")+r"|\b"+str(v)+r")\s*$",rows[idx[0]])
        rows[idx[0]]=re.sub(r"(?:0x"+format(v,"x")+r"|\b"+str(v)+r")(\s*)$",r"<VERSION>\1",rows[idx[0]])
        return "".join(rows)
    (evidence/"old-manifest.txt").write_text(old);(evidence/"new-manifest.txt").write_text(new)
    assert scrub(old,356)==scrub(new,360)
    print("PF360_MANIFEST_ONLY_VERSION_356_TO_360_OK")
def normalized_width(text):
    text=re.sub(r'(?m)^([ \t]*const-string)/jumbo(?=[ \t]+[vp][0-9]+,[ \t]*")',r'\1',text)
    text=re.sub(r'(?m)^([ \t]*goto)/(?:16|32)(?=[ \t]+:[A-Za-z0-9_]+[ \t]*$)',r'\1',text)
    return text
class Mapping:
    def __init__(self,old,new):
        x=old.split("\n");y=new.split("\n")
        self.old_count=len(x);self.new_count=len(y);self.delta=len(y)-len(x)
        self.map={}
        for tag,a,b,c,d in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
            if tag=="equal":
                for k in range(b-a):self.map[a+k+1]=c+k+1
    def shift(self,n):
        if n>self.old_count:return n+self.delta
        if n in self.map:return self.map[n]
        raise ValueError(("unmapped changed source line",n))
    def consecutive(self,start,repeat):
        v=self.shift(start)
        if repeat>1 and any(self.shift(start+i)!=v+i for i in range(repeat)):raise ValueError("source span crosses edit")
        return v

def source_maps(old,new):
    return {f:Mapping((old/f).read_text(),(new/f).read_text()) for f in FILES}

def exact_debug_remap(x,y,maps):
    try:
        sx=re.search(r'(?m)^\.source "([^"]+)"$',x);sy=re.search(r'(?m)^\.source "([^"]+)"$',y)
        if not sx or not sy or sx[1]!=sy[1]:return False
        source=sx[1];primary=maps.get(source)
        smap_pat=r'(?m)^([ \t]*value = )("SMAP\\n[^\n]*")$'
        mx=re.search(smap_pat,x);my=re.search(smap_pat,y)
        if bool(mx)!=bool(my):return False
        if mx:
            original=json.loads(mx[2]);actual=json.loads(my[2])
            rows=original.splitlines(keepends=True)
            assert rows[0]=="SMAP\n"
            prim_name=rows[1].strip();pmap=maps.get(prim_name)
            out=[];files={};cur=None;in_files=False;in_lines=False
            for raw in rows:
                line=raw.rstrip("\n");end="\n" if raw.endswith("\n") else ""
                if line.startswith("*S "):files={};cur=None;in_files=False;in_lines=False
                elif line=="*F":in_files=True;in_lines=False
                elif line=="*L":in_files=False;in_lines=True
                elif line.startswith("*"):in_files=False;in_lines=False
                elif in_files:
                    f=re.fullmatch(r"(?:\+ )?(\d+) (.+)",line)
                    if f:files[int(f[1])]=f[2]
                elif in_lines:
                    m=re.fullmatch(r"(\d+)(?:#(\d+))?(?:,(\d+))?:(\d+)(?:,(\d+))?",line)
                    assert m,line
                    start=int(m[1]);out_start=int(m[4]);repeat=int(m[3]) if m[3] else 1
                    if m[2]:cur=int(m[2])
                    assert cur in files
                    sm=maps.get(files[cur]);base=bool(pmap and sm is pmap and start==1 and out_start==1 and repeat in (sm.old_count,sm.old_count-1))
                    if base:repeat+=sm.delta
                    else:
                        if sm:start=sm.consecutive(start,repeat)
                        if pmap:out_start=pmap.shift(out_start)
                    line=str(start)+("#"+m[2] if m[2] else "")+(","+str(repeat) if m[3] or base else "")+":"+str(out_start)+(","+m[5] if m[5] else "")
                out.append(line+end)
            if "".join(out)!=actual:return False
            x=x[:mx.start(2)]+'"<EXACT_SOURCE_MAP>"'+x[mx.end(2):]
            y=y[:my.start(2)]+'"<EXACT_SOURCE_MAP>"'+y[my.end(2):]
        if primary:
            x=re.sub(r"(?m)^([ \t]*\.line )(\d+)$",lambda m:m[1]+str(primary.shift(int(m[2]))),x)
            local_pat=r'(?m)^([ \t]*\.(?:local|end local|restart local)[ \t]+[vp]\d+[^"\n]*")(\$i\$(?:f|a)\$[^"\\\n]+)(\\\\)(\d+)(\\\\)(\d+)((?:\\\\\d+)*")'
            x=re.sub(local_pat,lambda m:"".join((m[1],m[2],m[3],m[4],m[5],str(primary.shift(int(m[6]))),m[7])),x)
        return normalized_width(x)==normalized_width(y)
    except (AssertionError,ValueError,KeyError,IndexError,TypeError):
        return False

def methods(s):
    result={}
    for m in re.finditer(r"(?ms)^\.method ([^\n]+)\n(.*?)^\.end method\s*$",s):
        key=m[1].split()[-1]
        assert key not in result,key
        body=normalized_width(m[2])
        # Only for scoped changed method semantic comparison; exact raw diff
        # for every changed class is separately retained.
        body=re.sub(r"(?m)^[ \t]*\.(?:line|local|end local|restart local|prologue|epilogue)\b[^\n]*\n?","",body)
        body=re.sub(r"(?m)^[ \t]*\n","",body)
        result[key]=body
    return result

def field_lines(s):
    return {l.strip() for l in s.splitlines() if l.startswith(".field ")}
def methods_delta(x,y):
    a,b=methods(x),methods(y)
    return sorted(n for n in set(a)|set(b) if a.get(n)!=b.get(n))
def stem(name):
    return name.removeprefix(PKG).removesuffix(".smali") if name.startswith(PKG) else ""
def verify_legacy_default_constructor(x,y):
    a,b=methods(x),methods(y)
    common="Lcom/playforge/playforge/FixedSession315;-><init>"
    for name,loc,mask,reg,first,second in (("runPreparedGame317",22,"4000",20,4,21),("testFixedProfile309",25,"7e00",23,7,24)):
        sig=next(k for k in a if k.startswith(name+"("))
        old,new=a[sig],b[sig]
        def one(src,dst):
            nonlocal old
            assert old.count(src)==1,(name,src)
            old=old.replace(src,dst)
        one("    .locals "+str(loc),"    .locals "+str(loc+1))
        one("    const/16 v"+str(reg)+", 0x"+mask,"    const v"+str(reg+1)+", 0x"+format(int(mask,16)|0x8000,"x"))
        one("    const/16 v"+str(reg+1)+", 0x0","    const/16 v"+str(reg+2)+", 0x0")
        anchor="    const/16 v"+str(reg-1)+", 0x0"
        following="\n    move-object v7, v4" if name=="testFixedProfile309" else "\n    move-object/from16 v14, p1"
        one(anchor+following,anchor+"\n    const/16 v"+str(reg)+", 0x0"+following)
        one("    invoke-direct/range {v"+str(first)+" .. v"+str(second)+"}, "+common,
            "    invoke-direct/range {v"+str(first)+" .. v"+str(second+1)+"}, "+common)
        one("AndroidDirectBridge355;ILkotlin/jvm/internal/DefaultConstructorMarker;)V",
            "AndroidDirectBridge355;ZILkotlin/jvm/internal/DefaultConstructorMarker;)V")
        if name=="testFixedProfile309":
            one("    nop\n    :pswitch_data_0","    :pswitch_data_0")
        assert old==new,("legacy path changed beyond false default",name)
    sig="gameLibrary301_delegate$lambda$0(Lcom/playforge/playforge/MainActivity;)Lcom/playforge/playforge/GameLibrary301;"
    old,new=a[sig],b[sig]
    assert old.count("check-cast v6, Lkotlin/jvm/functions/Function3;")==1
    old=old.replace("check-cast v6, Lkotlin/jvm/functions/Function3;","check-cast v6, Lkotlin/jvm/functions/Function4;")
    target="Lcom/playforge/playforge/GameLibrary301;-><init>(Landroid/app/Activity;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function4;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function3;)V"
    assert old.count(target)==1
    assert old.replace(target,target.replace("Function3;)V","Function4;)V"))==new
    print("PF360_LEGACY_FIXED_SESSION_DEFAULT_FALSE_EXACT")
def approved_new_delegate(name,text):
    # Generated D8 wrappers are individually identified by exact holder, method and proto.
    p=r'(?ms)^\.annotation runtime Lcom/android/tools/r8/annotations/LambdaMethod;\n[ \t]+holder = "([^"]+)"\n[ \t]+method = "([^"]+)"\n[ \t]+proto = "([^"]+)"\n\.end annotation$'
    m=re.search(p,text)
    if not m:return False
    owner=stem(name).split("$$ExternalSyntheticLambda")[0]
    if m[1]!="L"+PKG+owner+";":return False
    allowed={
      ("GameLibrary301","handle$lambda$13","(Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Lorg/json/JSONObject;Landroid/content/DialogInterface;I)V"),
      ("GameLibrary301","handle$lambda$14","(Landroid/widget/CheckBox;Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Lorg/json/JSONObject;Landroid/content/DialogInterface;I)V"),
      ("GameLibrary301","handle$lambda$13$0","(Lorg/json/JSONObject;Lcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;"),
      ("GameLibrary301","handle$lambda$14$0","(Lorg/json/JSONObject;Lcom/playforge/playforge/GameLibrary301;Z)Ljava/lang/Object;"),
      ("GraphicsInventory360","digest$lambda$0","(B)Ljava/lang/CharSequence;")}
    if (owner,m[2],m[3]) not in allowed:return False
    if '.source "D8$$SyntheticClass"' not in text:return False
    calls=re.findall(r'(?m)^[ \t]*invoke-[^\n]*, (L[^;]+;->[^\n]+)$',text)
    targets=[c for c in calls if c.startswith(m[1]+"->")]
    # R8 may wrap the lambda target with its generated static bridge, but exact
    # executing owner/prototype and no unrelated method invocation are mandatory.
    assert len(targets)==1 and targets[0][len(m[1])+2:].endswith(m[3]),targets
    assert all(c.startswith(m[1]+"->") or c.startswith(("Ljava/lang/Object;-><init>()V","Ljava/lang/Byte;->byteValue()B")) for c in calls),calls
    return True
def scoped_semantic(name,x,y):
    n=stem(name)
    source_x=re.search(r'(?m)^\.source "([^"]+)"$',x) if x else None
    source_y=re.search(r'(?m)^\.source "([^"]+)"$',y) if y else None
    sources={m[1] for m in (source_x,source_y) if m}
    # The parser is entirely new and generated nested classes must point back to
    # that exact source (or inlined Kotlin SMAP naming it).
    if "$ExternalSyntheticLambda" in n:
        ok=all(approved_new_delegate(name,z) for z in (x,y) if z)
        return ok,{"exact_requested_delegate":n,"methods":methods_delta(x,y)}
    if n=="GraphicsInventory360" or n.startswith(("GraphicsInventory360$","GraphicsInventory360-")):
        return bool(y) and ("GraphicsInventory360.kt" in y), "new approved report parser"
    expected={
      "MainActivity":("MainActivity.kt",("runDirectGame355","configureFlutterEngine","onCreate","access$runDirectGame355","gameLibrary301_delegate$lambda$0","runPreparedGame317","testFixedProfile309")),
      "GameLibrary301":("GameLibrary301.kt",("<init>","onMethodCall","handle","launchDirectGame355","runDirectGame355","access$getRunDirectGame355","$r8$lambda$MzWE5YPILqNMsxMb7XgE-hlegXM","$r8$lambda$m9L57druGd02LN9YSIEHpov8HLA")),
      "FixedSession315":("FixedSession315.kt",("<init>","run","access$getGraphicsDiagnostic360","access$getTrustedPin"))
    }
    for root,(src,prefixes) in expected.items():
        if n==root:
            if sources!={src}:return False,"unexpected source"
            delta=methods_delta(x,y)
            changed_fields=field_lines(x)^field_lines(y)
            exact_names={"MainActivity":{"runDirectGame355","access$runDirectGame355","gameLibrary301_delegate$lambda$0","runPreparedGame317","testFixedProfile309"},"GameLibrary301":{"<init>","handle","handle$lambda$13","handle$lambda$14","handle$lambda$13$0","handle$lambda$14$0","$r8$lambda$MzWE5YPILqNMsxMb7XgE-hlegXM","$r8$lambda$m9L57druGd02LN9YSIEHpov8HLA"},"FixedSession315":{"<init>","run"}}[root]
            if not all(key.split("(",1)[0] in exact_names for key in delta):
                return False,{"unexpected_methods":delta,"field_delta":sorted(changed_fields)}
            if root=="MainActivity":
                if changed_fields:return False,{"unexpected_fields":sorted(changed_fields)}
                verify_legacy_default_constructor(x,y)
            if root=="GameLibrary301" and not all("runDirectGame355:" in f for f in changed_fields):
                return False,{"unexpected_fields":sorted(changed_fields)}
            if root=="FixedSession315" and not all("graphicsDiagnostic360:" in f for f in changed_fields):
                return False,{"unexpected_fields":sorted(changed_fields)}
            return True,{"scoped_root_methods":delta,"field_delta":sorted(changed_fields)}
        if n.startswith((root+"$",root+"-")):
            # Require direct semantic association with changed call chain,
            # not all lambdas or all classes in a package.
            both=x+"\n"+y
            if root=="MainActivity":
                ok="runDirectGame355" in both and ("MainActivity.kt" in both)
            elif root=="GameLibrary301":
                ok=("runDirectGame355" in both or "graphicsChoice" in both or "Graphics inventory only" in both) and ("GameLibrary301.kt" in both)
            else:
                ok=("graphicsDiagnostic360" in both or "PF360_" in both or "GraphicsInventory360" in both) and ("FixedSession315.kt" in both)
            return ok, {"scoped_nested_class":root,"methods":methods_delta(x,y)}
    return False,"outside exact modified source scope"

def audit_dex(base,shell,work,evidence,baksmali,oldsrc,newsrc):
    a_dir=work/"old-dex";b_dir=work/"new-dex";a_dir.mkdir();b_dir.mkdir()
    a=class_map(base,a_dir,baksmali);b=class_map(shell,b_dir,baksmali)
    maps=source_maps(oldsrc,newsrc)
    raw_added=sorted(set(b)-set(a));raw_removed=sorted(set(a)-set(b))
    raw_changed=sorted(n for n in set(a)&set(b) if a[n].read_bytes()!=b[n].read_bytes())
    cm,mm,remap,relocation=prove(a,b,maps,normalized_width,evidence)
    aa=set(a)-set(cm);bb=set(b)-set(cm.values())
    added=sorted(bb-aa);removed=sorted(aa-bb)
    changed=sorted(n for n in aa&bb if a[n].read_bytes()!=b[n].read_bytes() or remap(n,a[n].read_text())!=b[n].read_text())
    result={"old_classes":len(a),"new_classes":len(b),"raw_added":raw_added,"raw_removed":raw_removed,"raw_changed":raw_changed,"added":added,"removed":removed,"changed":changed,
            "exact_relocated_synthetic_classes":len(cm),"exact_relocated_synthetic_methods":len(mm),"reference_relocation_only":[],
            "encoding_width_only":[],"exact_source_debug_remap_only":[],"scoped_semantic":{},"unexpected":{}}
    delta_dir=evidence/"class-diffs";delta_dir.mkdir()
    for n in added+removed+changed:
        raw_x=a[n].read_text() if n in aa else "";y=b[n].read_text() if n in bb else ""
        x=remap(n,raw_x) if raw_x else ""
        delta="".join(difflib.unified_diff(x.splitlines(keepends=True),y.splitlines(keepends=True),fromfile="PF356-remapped/"+n,tofile="PF360/"+n))
        safe=hashlib.sha256(n.encode()).hexdigest()[:16]
        (delta_dir/(safe+".diff")).write_text(delta)
        if x and y and x==y:
            result["reference_relocation_only"].append(n);continue
        if x and y and normalized_width(x)==normalized_width(y):
            result["encoding_width_only"].append(n);continue
        if x and y and exact_debug_remap(x,y,maps):
            result["exact_source_debug_remap_only"].append(n);continue
        if n==PKG+"BuildConfig.smali" and x and y and re.sub(r"(\\.field [^\\n]* VERSION_CODE:I = )0x164\\b",r"\\g<1>0x168",x)==y:
            result["scoped_semantic"][n]="exact versionCode field only";continue
        ok,why=scoped_semantic(n,x,y)
        if ok:result["scoped_semantic"][n]=why
        else:result["unexpected"][n]=why
    (evidence/"dex-class-delta.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("PF360_DEX_SUMMARY",json.dumps({k:result[k] for k in ("old_classes","new_classes","added","removed","changed","exact_relocated_synthetic_classes","exact_relocated_synthetic_methods","reference_relocation_only","exact_source_debug_remap_only","scoped_semantic","unexpected")},sort_keys=True))
    assert not result["unexpected"],result["unexpected"]
    for root in ("MainActivity","GameLibrary301","FixedSession315","GraphicsInventory360"):
        assert any(stem(n)==root for n in result["scoped_semantic"]),root
    fixed=b[PKG+"FixedSession315.smali"].read_text()
    assert "library360/trusted-graphics.bin" in fixed and "library355/trusted-direct.bin" in fixed
    assert "PLAYFORGE_PF348_TRACE" in fixed and "GraphicsInventory360" in fixed
    assert "PF360_ANDROID_SYNTHETIC_GRAPHICS_INVENTORY_OK" in fixed
    print("PF360_STRICT_SCOPED_DEX_DELTA_OK")

def verify_retained(base,candidate,shell,evidence):
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(candidate) as b,zipfile.ZipFile(shell) as s:
        ar,br,sr=records(a),records(b),records(s)
        retain={n for n in ar if not dex(n) and n!="AndroidManifest.xml" and not signer_meta(n)}
        actual={n for n in br if not dex(n) and n!="AndroidManifest.xml" and not signer_meta(n)}
        assert actual==retain|{NEW_ASSET} and NEW_ASSET not in ar
        assert not any(signer_meta(n) for n in br)
        pins={}
        for n in sorted(retain):
            v=item(a,n);assert item(b,n)==v,("changed protected or other retained",n)
            pins[n]={"bytes":v[0],"sha256":v[1],"compression":v[2]}
        assert sum(protected(n) for n in retain)==296
        assert len(retain)==542
        assert sum(n.startswith("lib/") for n in retain)==62
        assert sum(n.startswith("assets/flutter_assets/") for n in retain)==12
        new=item(b,NEW_ASSET)
        assert new[:2]==(NEW_BYTES,NEW_SHA) and new==item(s,NEW_ASSET)
        assert protected(NEW_ASSET)
        code={n for n in br if dex(n) or n=="AndroidManifest.xml"}
        assert code=={n for n in sr if dex(n) or n=="AndroidManifest.xml"}
        for n in code:assert item(b,n)==item(s,n),("changed compiled code",n)
        report={"unchanged_noncode_entries":len(retain),"unchanged_protected_count":296,"unchanged_flutter_assets":12,"unchanged_native_libraries":62,"new_asset":{"name":NEW_ASSET,"bytes":new[0],"sha256":new[1],"compression":new[2]},"retained":pins}
        (evidence/"retained-payload-proof.json").write_text(json.dumps(report,indent=2)+"\n")
        print("PF360_ALL_RETAINED_BYTES_AND_ONE_ADDITIVE_GUEST_OK",json.dumps({k:v for k,v in report.items() if k!="retained"},sort_keys=True))

def repack(base,shell,candidate,evidence,work,aapt2,baksmali,oldsrc,newsrc):
    verify_manifest(base,shell,aapt2,evidence)
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(shell) as b:
        ar,br=records(a),records(b)
        resources={n for n in ar if n=="resources.arsc" or n.startswith("res/")}
        assert resources=={n for n in br if n=="resources.arsc" or n.startswith("res/")} and len(resources)==58
        assert all(ar[n].file_size==br[n].file_size and sha(a,n)==sha(b,n) for n in resources)
        assert NEW_ASSET not in ar and item(b,NEW_ASSET)[:2]==(NEW_BYTES,NEW_SHA)
    print("PF360_RESOURCE_LINKAGE_58_EXACT")
    audit_dex(base,shell,work,evidence,baksmali,oldsrc,newsrc)
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(shell) as b,zipfile.ZipFile(candidate,"w",allowZip64=True) as out:
        ar,br=records(a),records(b)
        for src,names in ((a,[n for n in ar if not dex(n) and n!="AndroidManifest.xml" and not signer_meta(n)]),(b,sorted(n for n in br if dex(n) or n in ("AndroidManifest.xml",NEW_ASSET)))):
            for n in names:
                i=copy.copy(src.getinfo(n));i.extra=b"";i.flag_bits=0;i._compresslevel=1
                with src.open(n) as inp,out.open(i,"w") as dst:shutil.copyfileobj(inp,dst,1024*1024)
    verify_retained(base,candidate,shell,evidence)

if __name__=="__main__":
    if sys.argv[1]=="repack":
        base,shell,candidate,evidence,work=map(pathlib.Path,sys.argv[2:7])
        repack(base,shell,candidate,evidence,work,sys.argv[7],sys.argv[8],pathlib.Path(sys.argv[9]),pathlib.Path(sys.argv[10]))
    elif sys.argv[1]=="verify":
        base,candidate,shell,evidence=map(pathlib.Path,sys.argv[2:6]);verify_retained(base,candidate,shell,evidence)
    else:raise ValueError(sys.argv[1])
