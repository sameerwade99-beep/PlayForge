"""Exact D8 synthetic class/method relocation proof. No blanket synthetic allowlist."""
import collections,hashlib,json,re
PKG="com/playforge/playforge/"
ROOTS=("MainActivity","GameLibrary301","FixedSession315","GraphicsInventory360","ZinkModule389")
SYN=re.compile(r"^com/playforge/playforge/(?:MainActivity|GameLibrary301|FixedSession315|GraphicsInventory360|ZinkModule389)\$\$ExternalSyntheticLambda\d+\.smali$")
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
def member_owner(n):return n.split("$$ExternalSyntheticLambda")[0]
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
    # Two identical source lambdas have equal executable bodies but different
    # source call sites. Exact line-map disambiguation avoids lexical 11-before-7.
    for old_name,new_name in (("run$lambda$5","run$lambda$7"),("run$lambda$9","run$lambda$11")):
        proto="(Lcom/playforge/playforge/FixedSession315;JLjava/io/File;)Lkotlin/Unit;"
        x=("FixedSession315",old_name+proto);y=("FixedSession315",new_name+proto)
        assert x in am and y in bm
        renamed=rename_declaration(am[x],x[1],y[1])
        assert width(debug_shift(renamed,maps["FixedSession315.kt"]))==width(bm[y]),(x,y,"exact source-site mapping")
        mm[x]=y;refs[mref(x)]=mref(y)
    for iteration in range(24):
        added=0
        for x,y in pair_groups(am,bm,mm,method_fp):
            mm[x]=y;refs[mref(x)]=mref(y);added+=1
        for x,y in pair_groups(ac,bc,cm,class_fp):
            cm[x]=y;refs[clsref(x)]=clsref(y);added+=1
        print("PF389_RELOCATION_ITERATION",iteration,added,len(cm),len(mm))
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
            m=maps.get(x[0]+".kt")
            if m is not None:
                try:before=debug_shift(before,m)
                except ValueError:pass
        # Exact two output-loop debug-local ordinal increments from the new
        # preceding diagnostic check. All instructions/remaining metadata equal.
        ordinal_pairs={
            ("run$lambda$18$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;","run$lambda$20$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;"):2,
            ("run$lambda$18(Ljava/lang/Process;Ljava/util/concurrent/atomic/AtomicBoolean;Lcom/playforge/playforge/LibraryLive328;Ljava/io/ByteArrayOutputStream;)V","run$lambda$20(Ljava/lang/Process;Ljava/util/concurrent/atomic/AtomicBoolean;Lcom/playforge/playforge/LibraryLive328;Ljava/io/ByteArrayOutputStream;)V"):4}
        if x[0]=="FixedSession315" and (x[1],y[1]) in ordinal_pairs:
            before,count=re.subn(r'(?m)^([ \t]*\.(?:local|end local|restart local)[^\n]*"\$i\$a\$-[^"\n]*?FixedSession315\$run\$)14(\$[^"\n]*")',r'\g<1>15\2',before)
            assert count==ordinal_pairs[(x[1],y[1])],count
        ok=width(before)==width(after)
        if not ok:
            import difflib
            print("PF389_EXACT_METHOD_RELOCATION_DIFF",x,y,"\n"+"".join(difflib.unified_diff(width(before).splitlines(True),width(after).splitlines(True))))
            proof["failures"].append(("method",list(x),list(y)))
        proof["methods"].append({"old":list(x),"new":list(y),"normalized_full_sha256":digest(width(after)),"exact":ok})
    (evidence/"dex-relocation-proof.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    print("PF389_RELOCATION_AUDIT_COUNTS",json.dumps({k:len(v) for k,v in proof.items()},sort_keys=True))
    if strict: assert not proof["failures"],proof["failures"]
    def remap(name,text):
        text=ref_replace(relocate_annotation(text,refs),refs)
        if name.startswith(PKG) and name.endswith(".smali"):
            owner=name.removeprefix(PKG).removesuffix(".smali")
            if owner in ROOTS:
                def replace(m):
                    sig=m[1].split()[-1];key=(owner,sig)
                    if key not in mm:return m.group(0)
                    return rename_declaration(m.group(0),sig,mm[key][1])
                text=METHOD.sub(replace,text)
        return text
    return cm,mm,remap,proof
