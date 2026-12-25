"""Exact D8 synthetic class/method relocation proof. No blanket synthetic allowlist."""
import collections,hashlib,json,re
PKG="com/playforge/playforge/"
ROOTS=("MainActivity","GameLibrary301","FixedSession315","AndroidDirectBridge355","GraphicsInventory360","ZinkModule389","SyntheticSession390","SyntheticFixture390")
SYN=re.compile(r"^com/playforge/playforge/(?:MainActivity|GameLibrary301|FixedSession315|AndroidDirectBridge355|GraphicsInventory360|ZinkModule389|SyntheticSession390|SyntheticFixture390)\$\$ExternalSyntheticLambda\d+\.smali$")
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
    # Match identical executable lambdas by exact mapped source debug sites first.
    # Never guess a pair where full source metadata is ambiguous.
    # The two identical prepared-launch dialog callbacks have distinct original
    # positive/neutral source call sites. Explicit map from actual line evidence.
    proto="(Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Lorg/json/JSONObject;Landroid/content/DialogInterface;I)V"
    for oo,nn in ((9,10),(10,11)):
        x=("GameLibrary301","handle$lambda$"+str(oo)+proto);y=("GameLibrary301","handle$lambda$"+str(nn)+proto)
        assert x in am and y in bm
        # Complete body including all referenced synthetic classes compared later.
        mm[x]=y;refs[mref(x)]=mref(y)
    for x,old in am.items():
        if x in mm or x[1].startswith("$r8$lambda$"):continue
        m=maps.get(x[0]+".kt")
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
        print("PF390_RELOCATION_ITERATION",iteration,added,len(cm),len(mm))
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
        # Exact named source-local debug ordinal relocation only; no instructions removed.
        if x[0]=="GameLibrary301":
            names=(method_name(x[1]),method_name(y[1]))
            ordinals={("handle$lambda$1","handle$lambda$2"):(1,2,6,2),
                      ("handle$lambda$2","handle$lambda$3"):(2,3,8,0),
                      ("handle$lambda$24","handle$lambda$25"):(20,21,4,0)}
            if names in ordinals:
                one,two,count,receiver=ordinals[names]
                before,n=re.subn(r'(?m)^([ \t]*\.(?:local|end local|restart local)[^\n]*"\$i\$a\$-[^"\n]*?GameLibrary301\$handle\$)'+str(one)+r'(\$[^"\n]*")',lambda m:m[1]+str(two)+m[2],before)
                assert n==count,(names,n,count)
                if receiver:
                    before,n=re.subn(r'(?m)^([ \t]*\.(?:local|end local|restart local)[^\n]*"\$this\$handle_u24lambda_u24)1(_u242[^"\n]*")',r'\g<1>2\2',before)
                    assert n==receiver,(names,n,receiver)
        ok=width(before)==width(after)
        if not ok:
            import difflib
            print("PF390_EXACT_METHOD_RELOCATION_DIFF",x,y,"\n"+"".join(difflib.unified_diff(width(before).splitlines(True),width(after).splitlines(True))))
            proof["failures"].append(("method",list(x),list(y)))
        proof["methods"].append({"old":list(x),"new":list(y),"normalized_full_sha256":digest(width(after)),"exact":ok})
    (evidence/"dex-relocation-proof.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    print("PF390_RELOCATION_AUDIT_COUNTS",json.dumps({k:len(v) for k,v in proof.items()},sort_keys=True))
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
) or all(ref in refs for ref in re.findall(r'Lcom/playforge/playforge/[^;]+;->[^\s,(]*\$lambda\$[^\s,(]*\([^\n ]*',v))}
        for x,y in pair_groups(ready,bm,mm,method_fp):
            mm[x]=y;refs[mref(x)]=mref(y);added+=1
        for x,y in pair_groups(ac,bc,cm,class_fp):
            cm[x]=y;refs[clsref(x)]=clsref(y);added+=1
        print("PF390_RELOCATION_ITERATION",iteration,added,len(cm),len(mm))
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
        ok=width(before)==width(after)
        if not ok:
            import difflib
            print("PF390_EXACT_METHOD_RELOCATION_DIFF",x,y,"\n"+"".join(difflib.unified_diff(width(before).splitlines(True),width(after).splitlines(True))))
            proof["failures"].append(("method",list(x),list(y)))
        proof["methods"].append({"old":list(x),"new":list(y),"normalized_full_sha256":digest(width(after)),"exact":ok})
    (evidence/"dex-relocation-proof.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    print("PF390_RELOCATION_AUDIT_COUNTS",json.dumps({k:len(v) for k,v in proof.items()},sort_keys=True))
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
