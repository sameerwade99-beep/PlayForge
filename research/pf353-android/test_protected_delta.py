"""Replay exact historical transformations and strict direct additive verifier."""
import ast,hashlib,io,json,pathlib,re,sys,zipfile,warnings
import protected_delta as p
f,a,previous=map(pathlib.Path,sys.argv[1:])
ff,aa=p.patch_finish(f.read_bytes(),a.read_bytes())
assert ff.count("pf353_additions=")==14 and aa.count("pf353_additions=")==1
def block(text,tag):
    return re.search(r"<<'"+tag+r"'\n(.*?)\n"+tag+r"\n",text,re.S).group(1)
def z(entries,duplicate=None):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as w:
        for n,v in entries.items():w.writestr(n,v)
        if duplicate:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore");w.writestr(duplicate,entries[duplicate])
    b.seek(0);return zipfile.ZipFile(b)
def pin(v):return (len(v),hashlib.sha256(v).hexdigest())
add={n:("new "+n).encode() for n in p.PINS}
pins={n:pin(v) for n,v in add.items()}
base={"assets/diagnostic/old.bin":b"old","lib/arm64-v8a/libvirglrende256.so":b"renderer","assets/library338/trusted.bin":b"existing","assets/pf343/guest.bin":b"existing Wine guest"}
def reject(fn):
    try:fn()
    except (AssertionError,KeyError):return
    raise AssertionError("expected rejection")
cases=0
for tag,oldscript,newscript in [(t,f.read_text(),ff) for t in p.TAGS]+[("PY",a.read_text(),aa)]:
    orig=block(oldscript,tag)
    updated=block(newscript,tag)
    # Reversibility: strip only the three exact-addition checks and set subtraction.
    injection=updated[updated.index("    pf353_additions="):updated.index("    pf353_additions=")+0] # remove via AST positions below
    t=ast.parse(updated)
    w=[x for x in t.body if isinstance(x,ast.With) and any(isinstance(y,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="pf353_additions" for k in y.targets) for y in x.body)]
    assert len(w)==1,tag
    rows=w[0].body
    i=next(i for i,x in enumerate(rows) if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=="pf353_additions" for y in x.targets))
    assert isinstance(rows[i+1],ast.Assert) and isinstance(rows[i+2],ast.For),tag
    lines=updated.splitlines(keepends=True)
    recovered="".join(lines[:rows[i].lineno-1]+lines[rows[i+2].end_lineno:]).replace("(protected(new)-set(pf353_additions))","protected(new)")
    assert recovered==orig,tag
    # Same real injection on synthetic zip additions, all three are required.
    testrows=ast.parse(p.trim_historical(orig,pins))
    ww=next(x for x in testrows.body if isinstance(x,ast.With) and any(isinstance(y,ast.Assign) and any(isinstance(k,ast.Name) and k.id=="pf353_additions" for k in y.targets) for y in x.body))
    ii=next(i for i,x in enumerate(ww.body) if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=="pf353_additions" for y in x.targets))
    code=compile(ast.Module(body=ww.body[ii:ii+3],type_ignores=[]),tag,"exec")
    def execute(old,new,duplicate=None):
        with z(old) as a,z(new,duplicate) as b:exec(code,{"old":a,"new":b})
    execute(base,{**base,**add});cases+=1
    for n in add:
        reject(lambda:execute(base,{**base,**{k:v for k,v in add.items() if k!=n}}));cases+=1
        reject(lambda:execute(base,{**base,**add,n:b"wrong"}));cases+=1
        reject(lambda:execute({**base,n:add[n]},{**base,**add}));cases+=1
        reject(lambda:execute(base,{**base,**add},n));cases+=1
    print("PF353_HISTORICAL_INJECTION_REPLAY",tag,13)
with z(base) as a,z({**base,**add}) as b:assert p.direct(a,b,pins)["unchanged_protected_count"]==len(base)
cases+=1
for n in base:
    for changed in ({**base,**add,n:b"modified"},{**{k:v for k,v in base.items() if k!=n},**add}):
        with z(base) as a,z(changed) as b:reject(lambda:p.direct(a,b,pins));cases+=1
for n in add:
    for changed in ({**base,**add,n:b"modified"},{**base,**{k:v for k,v in add.items() if k!=n}}):
        with z(base) as a,z(changed) as b:reject(lambda:p.direct(a,b,pins));cases+=1
with z(base) as a,z({**base,**add,"assets/library353/extra.bin":b"extra"}) as b:reject(lambda:p.direct(a,b,pins));cases+=1
with z(base) as a,z({**base,**add},next(iter(add))) as b:reject(lambda:p.direct(a,b,pins));cases+=1
oldsrc=previous.read_text();newsrc=p.patch_pf349(oldsrc,pins)
scope={"__name__":"test"}
exec(newsrc,scope)
old={**base,"lib/arm64-v8a/libvirglrende256.so":b"oldrenderer","assets/pf343/guest.bin":b"oldguest"}
changed={k:(pin(old[k]),pin(base[k])) for k in ("lib/arm64-v8a/libvirglrende256.so","assets/pf343/guest.bin")}
with z(old) as a,z({**base,**add}) as b:assert scope["compare"](a,b,changed)["unchanged_protected_count"]==len(base)-2
cases+=1
with z(old) as a,z({**base,**add,"assets/diagnostic/old.bin":b"wrong"}) as b:reject(lambda:scope["compare"](a,b,changed));cases+=1
assert cases==214,cases
print("PF353_ALL_HISTORICAL_AND_DIRECT_ADDITIVE_CONTROLS_PASS",cases)
