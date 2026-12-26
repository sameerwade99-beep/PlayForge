#!/usr/bin/env python3
"""Exact PF424 source replay: only live explicit production capsule and aggregate validator."""
import hashlib,pathlib,sys
k,t=map(pathlib.Path,sys.argv[1:]);draft=pathlib.Path(__file__).resolve().parent
def edit(n,pin,fn):
    p=k/n;s=p.read_text();assert hashlib.sha256(s.encode()).hexdigest()==pin,n;p.write_text(fn(s))
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def fixed(s):
    s=once(s,'val productionPin421=if(screenMode416)FixedProfile309.Pin(22818L,"88e82e3f137aaa44cd1f4d835f3647d2fe32133340434c59287f778854905b33") else null','val productionPin425=if(screenMode416)FixedProfile309.Pin(24277L,"e4948a02322e4d075c0246e665afc260c69d3e061d56001c2d0433aac16cbbe0") else null')
    # All other uses of the retained production variable are exact, including
    # space guard, verified staging, boot ordering, and final file verification.
    assert s.count("productionPin421")==5
    s=s.replace("productionPin421","productionPin425")
    assert s.count("production421")==6
    s=s.replace("production421","production425")
    s=once(s,'library421/production-screen-delta.bin','library425/production-screen-delta.bin')
    s=once(s,'PF421_ANDROID_EXACT_ADDITIVE_PRODUCTION_CAPSULE_OK','PF425_ANDROID_EXACT_REPLACEMENT_PRODUCTION_CAPSULE_OK')
    assert s.index('out.write(actual)')<s.index('if(capsule416!=null)capsule416.inputStream()')<s.index('if(production425!=null)production425.inputStream()')
    return s
edit("FixedSession315.kt","0d2a56f75ff511271bea86b18c34910b13cf508b0d82f975dc67991075a3f78d",fixed)
edit("LiveScreen416.kt","a9bc75b44fcbf65d5bb51fe02d8d5fd26a656cce00ed1a9baa0e120afe7f5eb4",lambda s:once(s,'ProductionScreen421.verify(raw,verified.get())','ProductionScreen425.verify(raw,verified.get())'))
for n,d in (("ProductionScreen425.kt",k),("ProductionScreen425Test.kt",t)):
    p=d/n;assert not p.exists();p.write_bytes((draft/n).read_bytes())
print("PF425_EXACT_PF424_EXPLICIT_LIVE_PRODUCTION_REPLACEMENT_AGGREGATE_ONLY")
