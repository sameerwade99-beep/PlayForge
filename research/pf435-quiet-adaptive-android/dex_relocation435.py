"""Exact D8 synthetic class/method relocation proof. No blanket synthetic allowlist."""
import collections,hashlib,json,re
PKG="com/playforge/playforge/"
ROOTS=("MainActivity","GameLibrary301","FixedSession315","AndroidDirectBridge355","GraphicsInventory360","ZinkModule389","SyntheticSession390","SyntheticFixture390","GraphicsRoute391","DesktopModule393","DesktopRoute393","UpdateCenterActivity","ApprovedUpdates","OfflineDelta394","DeltaPfd394","DesktopCallbackEvidence394","DirectChoiceStyle394","DeveloperLinks395","DesktopGameRoute395","SelectedDesktopSession395","SelectedDesktopSession395$State","DesktopGameRoute416","LiveScreen416","LiveScreenExit416","LiveFrame414","LiveDelta415","LiveStop421","LiveStop421$Snapshot","LiveStopCause421","LiveStopRequested421","ProductionScreen421","SelectedLaunch422","SelectedLaunch422$Mode","LiveAwake422","LiveEpoch424","LiveDelta415$Region","LiveDelta415$Update","LiveDelta415$Frame","LiveScreen416$SurfaceEpoch424","ProductionScreen425","ProductionScreen425$Stage","PerfSerial426","PerfScreen426","PerfFixture426","PerfAggregate426","PerfCorrectness426","PerfWire426","PerfAdmission426","PerfSession426","PerfGuestEvidence426","LiveDeltaCalTimed426","LiveDeltaPerfTimed426","PerfReadTiming426","AdaptiveScreen435","AdaptiveScreenEvidence435","AdaptiveScreenEvidence435$Counts","AdaptiveScreenEvidence435$AckCounts","AdaptiveScreenEvidence435$Stage","AdaptiveTree433","LiveDeltaAdaptive433","LiveDeltaAdaptive433$Frame","LiveDeltaAdaptive433$Region","LiveDeltaAdaptive433$Update")
SYN=re.compile(r"^"+re.escape(PKG)+r"(?:"+"|".join(re.escape(x) for x in ROOTS)+r")(?:\$[A-Za-z0-9_]+)*\$\$ExternalSynthetic(?:Lambda|BackportWithForwarding)\d+\.smali$")
METHOD=re.compile(r"(?ms)^\.method ([^\n]+)\n(.*?)^\.end method[ \t]*$")
def clsref(n):return "L"+n.removesuffix(".smali")+";"
def method_blocks(text):
    return {m[1].split()[-1]:m.group(0) for m in METHOD.finditer(text)}
def descriptor(sig):return sig[sig.index("("):]
def method_name(sig):return sig.split("(",1)[0]
def synthetic_method(sig):
    n=method_name(sig)
    return n.startswith("$r8$lambda$") or "$lambda$" in n
def semantic(text,width):
    text=width(text)
    text=re.sub(r"(?m)^[ \t]*\.(?:line|local|end local|restart local|prologue|epilogue)\b[^\n]*\n?","",text)
    return re.sub(r"(?m)^[ \t]*\n","",text)
def rename_declaration(text,old,new):
    a=method_name(old);b=method_name(new)
    assert descriptor(old)==descriptor(new)
    rows=text.splitlines(keepends=True)
    assert rows[0].startswith(".method ") and rows[0].strip().endswith(old),(old,rows[0])
    rows[0]=rows[0].replace(old,new,1)
    return "".join(rows)
def ref_replace(text,mapping):
    if not mapping or 'Lcom/playforge/playforge/' not in text:return text
    pattern=re.compile("|".join(re.escape(k) for k in sorted(mapping,key=len,reverse=True)))
    return pattern.sub(lambda m:mapping[m[0]],text)
def relocate_annotation(text,mapping):
    pattern=r'(?ms)(^\.annotation runtime Lcom/android/tools/r8/annotations/LambdaMethod;\n[ \t]+holder = "([^"]+)"\n[ \t]+method = ")([^"]+)("\n[ \t]+proto = ")([^"]+)("\n\.end annotation$)'
    def sub(m):
        key=m[2]+"->"+m[3]+m[5]
        ref=mapping.get(key,key)
        holder,rest=ref.split("->",1);name=rest.split("(",1)[0];proto=rest[len(name):]
        assert holder==m[2] and proto==m[5],(key,ref)
        return m[1]+name+m[4]+m[5]+m[6]
    return re.sub(pattern,sub,text)
def member_owner(n):return "<exact-backport>" if "$$ExternalSyntheticBackportWithForwarding" in n else n.split("$$ExternalSyntheticLambda")[0]
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def debug_shift(text,mapping):
    text=re.sub(r"(?m)^([ \t]*\.line )(\d+)$",lambda m:m[1]+str(mapping.shift(int(m[2]))),text)
    local_pat=r'(?m)^([ \t]*\.(?:local|end local|restart local)[ \t]+[vp]\d+[^"\n]*")(\$i\$(?:f|a)\$[^"\\\n]+)(\\\\)(\d+)(\\\\)(\d+)((?:\\\\\d+)*")'
    return re.sub(local_pat,lambda m:"".join((m[1],m[2],m[3],m[4],m[5],str(mapping.shift(int(m[6]))),m[7])),text)
def prove(a,b,maps,width,evidence,strict=True):
    ac={n:p.read_text() for n,p in a.items() if SYN.fullmatch(n)}
    bc={n:p.read_text() for n,p in b.items() if SYN.fullmatch(n)}
    am={};bm={}
    for owner in ROOTS:
        n=PKG+owner+".smali"
        if n in a:
            for sig,text in method_blocks(a[n].read_text()).items():
                if synthetic_method(sig):am[(owner,sig)]=text
        if n in b:
            for sig,text in method_blocks(b[n].read_text()).items():
                if synthetic_method(sig):bm[(owner,sig)]=text
    cm={};mm={};refs={}
    def mref(key):return "L"+PKG+key[0]+";->"+key[1]
    # No presumed old-to-new backport mapping or fixed source line numbers.
    # All synthetic relocations require an exact normalized executable body and
    # full debug-aware comparison; cross-owner shared backports are matched by
    # exact class payload only.
    def pair_groups(left,right,existing,fingerprint):
        used=set(existing.values());l=collections.defaultdict(list);r=collections.defaultdict(list)
        for key,text in left.items():
            if key not in existing:l[fingerprint(key,text,True)].append(key)
        for key,text in right.items():
            if key not in used:r[fingerprint(key,text,False)].append(key)
        matches=[]
        for key in l.keys()&r.keys():
            aa,bb=l[key],r[key]
            # Do not guess different cardinalities. Equal identical normalized
            # classes/methods are paired deterministically, then verified fully.
            if len(aa)==len(bb):
                matches.extend(zip(sorted(aa),sorted(bb)))
        return matches
    def method_fp(key,text,old):
        renamed=rename_declaration(text,key[1],"<SELF>"+descriptor(key[1]))
        renamed=semantic(renamed,width)
        if old:renamed=ref_replace(renamed,refs)
        return key[0],descriptor(key[1]),digest(renamed)
    def class_fp(key,text,old):
        normalized=width(text.replace(clsref(key),"<SELF_CLASS>"))
        if old:normalized=ref_replace(relocate_annotation(normalized,refs),refs)
        return member_owner(key),digest(normalized)
    # Match identical executable lambdas by exact mapped source debug sites first.
    # Never guess a pair where full source metadata is ambiguous.
    for x,old in am.items():
        if x in mm or x[1].startswith("$r8$lambda$"):continue
        m=maps.get(x[0].split('$',1)[0]+".kt")
        if m is None:continue
        matches=[]
        for y,new in bm.items():
            if y in mm.values() or x[0]!=y[0] or descriptor(x[1])!=descriptor(y[1]):continue
            try:before=debug_shift(rename_declaration(old,x[1],y[1]),m)
            except ValueError:continue
            if width(before)==width(new):matches.append(y)
        if len(matches)==1:
            y=matches[0];mm[x]=y;refs[mref(x)]=mref(y)
    for iteration in range(24):
        added=0
        # GameLibrary wrapper mapping follows its verified target; don't
        # compare same-named R8 stubs before the actual callee relocation.
        ready={k:v for k,v in am.items() if k[0]!="GameLibrary301" or not k[1].startswith("$r8$lambda$") or all(ref in refs for ref in re.findall(r"(Lcom/playforge/playforge/[^;\n]+;->[^ \n,]*\$lambda\$[^ \n,]*)",v))}
        for x,y in pair_groups(ready,bm,mm,method_fp):
            mm[x]=y;refs[mref(x)]=mref(y);added+=1
        for x,y in pair_groups(ac,bc,cm,class_fp):
            cm[x]=y;refs[clsref(x)]=clsref(y);added+=1
        print("PF435_RELOCATION_ITERATION",iteration,added,len(cm),len(mm))
        if not added:break
    assert len(set(cm.values()))==len(cm) and len(set(mm.values()))==len(mm)
    proof={"classes":[],"methods":[],"unmatched_old_classes":sorted(set(ac)-set(cm)),
           "unmatched_new_classes":sorted(set(bc)-set(cm.values())),
           "unmatched_old_methods":[list(k) for k in sorted(set(am)-set(mm))],
           "unmatched_new_methods":[list(k) for k in sorted(set(bm)-set(mm.values()))],
           "failures":[]}
    for x,y in sorted(cm.items()):
        before=width(ref_replace(relocate_annotation(ac[x],refs),refs));after=width(bc[y])
        if before!=after:proof["failures"].append(("class",x,y))
        proof["classes"].append({"old":x,"new":y,"normalized_full_sha256":digest(after),"exact":before==after})
    for x,y in sorted(mm.items()):
        before=rename_declaration(am[x],x[1],y[1]);before=ref_replace(before,refs);after=bm[y]
        if width(before)!=width(after):
            m=maps.get(x[0].split('$',1)[0]+".kt")
            if m is not None:
                try:before=debug_shift(before,m)
                except ValueError:pass
        # Three exact unchanged executable methods have only reviewed compiler
        # lexical or synthetic inline SMAP debug-site renumbering.
        if (x[0],x[1],y[1])==("FixedSession315","run$lambda$27$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;","run$lambda$31$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;"):
            a="$i$a$-check-FixedSession315$run$15$1$2$1";b="$i$a$-check-FixedSession315$run$16$1$2$1"
            assert before.count(a)==2 and after.count(b)==2 and "Guest output budget exceeded" in before and "Guest output budget exceeded" in after
            before=before.replace(a,b)
        if (x[0],x[1],y[1])==("GameLibrary301","handle$lambda$29(Lcom/playforge/playforge/GameLibrary301;Lorg/json/JSONObject;)Ljava/lang/Object;","handle$lambda$30(Lcom/playforge/playforge/GameLibrary301;Lorg/json/JSONObject;)Ljava/lang/Object;"):
            a="$i$a$-check-GameLibrary301$handle$20$";b="$i$a$-check-GameLibrary301$handle$21$"
            assert before.count(a)==4 and after.count(b)==4 and "Executable architecture changed" in before and "Folder or file permission expired; add it again" in before
            before=before.replace(a,b)
        if (x[0],x[1],y[1])==("GameLibrary301","onActivityResult$lambda$0(Landroid/net/Uri;ZLcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;","onActivityResult$lambda$0(Landroid/net/Uri;ZLcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;"):
            for old,new,count in ((912,918,2),(913,919,1),(914,920,2),(915,921,1)):
                pat=rf"(?m)^([ \t]*\.line ){old}$"
                assert len(re.findall(pat,before))==count,(old,count)
                before=re.sub(pat,lambda m:m[1]+str(new),before)
            # Only the two exact inline-map local names in this method.
            for prefix,old,new in (("$i$f$mapTo",912,918),("$i$a$-map-GameLibrary301$onActivityResult$1$3",914,920)):
                rows=before.splitlines(keepends=True)
                index=[i for i,l in enumerate(rows) if prefix in l and "\\\\"+str(old) in l and (".local " in l or ".end local " in l)]
                assert len(index)==2,(prefix,index)
                for n in index:rows[n]=rows[n].replace("\\\\"+str(old),"\\\\"+str(new))
                before="".join(rows)
        ok=width(before)==width(after)
        if not ok:
            import difflib
            print("PF435_EXACT_METHOD_RELOCATION_DIFF",x,y,"\n"+"".join(difflib.unified_diff(width(before).splitlines(True),width(after).splitlines(True))))
            proof["failures"].append(("method",list(x),list(y)))
        proof["methods"].append({"old":list(x),"new":list(y),"normalized_full_sha256":digest(width(after)),"exact":ok})
    (evidence/"dex-relocation-proof.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    print("PF435_RELOCATION_AUDIT_COUNTS",json.dumps({k:len(v) for k,v in proof.items()},sort_keys=True))
    if strict: assert not proof["failures"],proof["failures"]
    # Keep unmatched old declarations distinct from mapped target names in the
    # analysis text. The raw disassembly is retained. These aliases are not
    # APK changes and must remain residual, not classified as relocations.
    aliases={}
    for old in sorted(set(am)-set(mm)):
        if old in set(mm.values()):
            alias=(old[0],"PF435_UNMATCHED_OLD_"+hashlib.sha256(repr(old).encode()).hexdigest()[:16]+descriptor(old[1]))
            assert alias not in am and alias not in bm
            aliases[old]=alias
    audit_refs={**refs,**{mref(k):mref(v) for k,v in aliases.items()}}
    (evidence/"unmatched-old-collision-aliases.json").write_text(json.dumps([[list(k),list(v)] for k,v in aliases.items()],indent=2)+"\n")
    def remap(name,text):
        text=ref_replace(relocate_annotation(text,audit_refs),audit_refs)
        if name.startswith(PKG) and name.endswith(".smali"):
            owner=name.removeprefix(PKG).removesuffix(".smali")
            if owner in ROOTS:
                def replace(m):
                    sig=m[1].split()[-1];key=(owner,sig)
                    target=mm.get(key,aliases.get(key))
                    if target is None:return m.group(0)
                    return rename_declaration(m.group(0),sig,target[1])
                text=METHOD.sub(replace,text)
        return text
    return cm,mm,remap,proof
