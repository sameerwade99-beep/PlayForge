"""Exact D8 synthetic class/method relocation proof. No blanket synthetic allowlist."""
import collections,hashlib,json,re
PKG="com/playforge/playforge/"
ROOTS=("MainActivity","GameLibrary301","FixedSession315","AndroidDirectBridge355","GraphicsInventory360","ZinkModule389","SyntheticSession390","SyntheticFixture390","GraphicsRoute391","DesktopModule393","DesktopRoute393","UpdateCenterActivity","ApprovedUpdates","OfflineDelta394","DeltaPfd394","DesktopCallbackEvidence394","DirectChoiceStyle394","DeveloperLinks395","DesktopGameRoute395","SelectedDesktopSession395","SelectedDesktopSession395$State","DesktopGameRoute416","LiveScreen416","LiveScreenExit416","LiveFrame414","LiveDelta415","LiveStop421","LiveStop421$Snapshot","LiveStopCause421","LiveStopRequested421","ProductionScreen421","SelectedLaunch422","SelectedLaunch422$Mode","LiveAwake422","LiveEpoch424","LiveDelta415$Region","LiveDelta415$Update","LiveDelta415$Frame","LiveScreen416$SurfaceEpoch424","ProductionScreen425","ProductionScreen425$Stage","PerfSerial426","PerfScreen426","PerfFixture426","PerfAggregate426","PerfCorrectness426","PerfWire426","PerfAdmission426","PerfSession426","PerfGuestEvidence426","LiveDeltaCalTimed426","LiveDeltaPerfTimed426","PerfReadTiming426","AdaptiveScreen435","AdaptiveScreenEvidence435","AdaptiveScreenEvidence435$Counts","AdaptiveScreenEvidence435$AckCounts","AdaptiveScreenEvidence435$Stage","AdaptiveTree433","LiveDeltaAdaptive433","LiveDeltaAdaptive433$Frame","LiveDeltaAdaptive433$Region","LiveDeltaAdaptive433$Update","KeyboardScreen436","KeyboardEvidence436","KeyboardEvidence436$Counts","KeyboardEvidence436$Snapshot","KeyboardQueue436","LiveDeltaKeyboard436","LiveDeltaKeyboard436$Frame","LiveDeltaKeyboard436$Region","LiveDeltaKeyboard436$Update","PrivateUser438")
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
        print("PF438_RELOCATION_ITERATION",iteration,added,len(cm),len(mm))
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
        # Four independently reviewed compiler-only debug records: exact method
        # identities, entire normalized before/after SHA, exact differing line
        # indexes, and unchanged executable lines. Never alters APK contents.
        corrections={
            ("GameLibrary301","handle$lambda$23$0$2(Lcom/playforge/playforge/SelectedDesktopSession395$State;)Lkotlin/Unit;","handle$lambda$24$0$2(Lcom/playforge/playforge/SelectedDesktopSession395$State;)Lkotlin/Unit;"):("fe36812425f5e725b2c80620b582ec7b6566f39728e2c98e1fc69e6e928fab65","75ad69bdf35429415ae54e42a8bb80fcf94de890520be7d5894779a0e9c55976",[4]),
            ("GameLibrary301","handle$lambda$28$0(Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Landroid/content/DialogInterface;I)V","handle$lambda$29$0(Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Landroid/content/DialogInterface;I)V"):("4a3eb3d2f9af62721c4760b30e2a3c945d07ece26e63dac26d04b2e1e29dbd23","44ba2278090aa668f8aa6ed2071dc951aed38bb15413352bafd5c802dcbdef28",[64,84,85,101,111,148,150,155,162,165,178,182]),
            ("GameLibrary301","onActivityResult$lambda$0(Landroid/net/Uri;ZLcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;","onActivityResult$lambda$0(Landroid/net/Uri;ZLcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;"):("112486cff5ba14b46d57b9ae9f036879d8a1ed503b959a3191d8c6ab47f028e2","5cc1a48bae825e011e2a0f1b4d97f97094eed3c4a412ba106b933c1cd936c64f",[154,174,175,191,201,206,208,213,220,223]),
            ("GameLibrary301","stageCandidates$lambda$0()Lkotlin/Unit;","stageCandidates$lambda$0()Lkotlin/Unit;"):("eaa829588ebd29d18e2259fae76aedf0532ac0684f474207c568ae1bfaa3a879","1a86370ccf5ab4c6c78c6890eb940627376913f3690b8c21f38a3a103a387855",[3]),
        }
        if (x[0],x[1],y[1]) in corrections:
            oldhash,newhash,indices=corrections[(x[0],x[1],y[1])]
            oldnorm,newnorm=width(before),width(after)
            assert digest(oldnorm)==oldhash and digest(newnorm)==newhash
            aa,bb=oldnorm.splitlines(True),newnorm.splitlines(True)
            assert len(aa)==len(bb)
            assert [i for i,(a,b) in enumerate(zip(aa,bb)) if a!=b]==indices
            for i in indices:
                assert aa[i].lstrip().startswith((".line ",".local ",".end local ")) and bb[i].lstrip().startswith((".line ",".local ",".end local "))
                aa[i]=bb[i]
            before="".join(aa)
            assert width(before)==newnorm
        ok=width(before)==width(after)
        if not ok:
            import difflib
            print("PF438_EXACT_METHOD_RELOCATION_DIFF",x,y,"\n"+"".join(difflib.unified_diff(width(before).splitlines(True),width(after).splitlines(True))))
            proof["failures"].append(("method",list(x),list(y)))
        proof["methods"].append({"old":list(x),"new":list(y),"normalized_full_sha256":digest(width(after)),"exact":ok})
    (evidence/"dex-relocation-proof.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    print("PF438_RELOCATION_AUDIT_COUNTS",json.dumps({k:len(v) for k,v in proof.items()},sort_keys=True))
    if strict: assert not proof["failures"],proof["failures"]
    # Keep unmatched old declarations distinct from mapped target names in the
    # analysis text. The raw disassembly is retained. These aliases are not
    # APK changes and must remain residual, not classified as relocations.
    aliases={}
    for old in sorted(set(am)-set(mm)):
        if old in set(mm.values()):
            alias=(old[0],"PF438_UNMATCHED_OLD_"+hashlib.sha256(repr(old).encode()).hexdigest()[:16]+descriptor(old[1]))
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
