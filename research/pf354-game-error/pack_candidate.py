"""Prepare a byte-pinned PF354 diagnostic-only guest candidate, not an APK."""
import gzip, hashlib, json, pathlib, subprocess, sys, tempfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse, pack
from prepare_capture import transform, kotlin
OLD_SHA="b14ac2dac55ebc15600dcc92ffd21cdec646f1427775c76d3b2ea5e9c9acaa29"
BOOT_SHA="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
FIXTURE_SHA="a403a98dd6d9f228f515af072b4984c5c937ed3fdedcd15ae37c418e4419e915"
def sha(b): return hashlib.sha256(b).hexdigest()
def check(ok, why):
    if not ok: raise ValueError(why)
def assemble(old, manifest, old_script, old_kotlin, reviewed_script, reviewed_kotlin):
    check(len(old)==36460106 and sha(old)==OLD_SHA,"old protected payload mismatch")
    check(manifest["trusted_sha256"]==OLD_SHA and manifest["trusted_bytes"]==len(old),"old manifest mismatch")
    n=manifest["bootstrap_bytes"]
    check(isinstance(n,int) and 0<n<len(old),"bootstrap length")
    prefix,suffix=old[:n],old[n:]
    check(sha(prefix)==BOOT_SHA and manifest["bootstrap_sha256"]==BOOT_SHA,"bootstrap mismatch")
    check(sha(suffix)==manifest["suffix_sha256"] and len(suffix)==manifest["suffix_bytes"],"suffix mismatch")
    entries=parse(gzip.decompress(suffix))
    check(sum(name=="init-guest" for name,h,b in entries)==1,"guest script uniqueness")
    source=next(b for name,h,b in entries if name=="init-guest")
    check(source==old_script,"exact script mismatch")
    new_script=transform(source.decode()).encode()
    check(new_script==reviewed_script,"reviewed diagnostic transform mismatch")
    expected=kotlin(old_kotlin.decode()).encode()
    check(expected==reviewed_kotlin,"reviewed Kotlin transform mismatch")
    subprocess.run(["sh","-n"],input=new_script,check=True)
    new_entries=[(name,h,new_script if name=="init-guest" else b) for name,h,b in entries]
    new_suffix=gzip.compress(pack(new_entries),compresslevel=6,mtime=0)
    actual=parse(gzip.decompress(new_suffix))
    check(len(actual)==len(entries),"archive entry count changed")
    original_rest=[(name,h,b) for name,h,b in entries if name!="init-guest"]
    check([(name,h,b) for name,h,b in actual if name!="init-guest"]==original_rest,"non-script bytes changed")
    before=next(h for name,h,b in entries if name=="init-guest")
    after=next(h for name,h,b in actual if name=="init-guest")
    check(all(x==y for i,(x,y) in enumerate(zip(before,after)) if i!=6),"script metadata changed")
    payload=prefix+new_suffix
    check(payload[:n]==prefix and payload[n:]==new_suffix,"bootstrap changed")
    old_pin=f'FixedProfile309.Pin({len(old)}L, "{OLD_SHA}")'
    new_pin=f'FixedProfile309.Pin({len(payload)}L, "{sha(payload)}")'
    text=expected.decode()
    check(text.count(old_pin)==1,"old Kotlin payload pin not unique")
    final=text.replace(old_pin,new_pin).encode()
    check(final.decode().replace(new_pin,old_pin)==text,"unexpected Kotlin pin change")
    evidence={"old_sha256":OLD_SHA,"new_sha256":sha(payload),"old_bytes":len(old),"new_bytes":len(payload),
        "bootstrap_sha256":BOOT_SHA,"bootstrap_bytes":n,"old_suffix_sha256":sha(suffix),"new_suffix_sha256":sha(new_suffix),
        "old_script_sha256":sha(source),"new_script_sha256":sha(new_script),"unchanged_entries":len(original_rest),
        "old_kotlin_sha256":sha(old_kotlin),"new_kotlin_sha256":sha(final),"scope":"diagnostics-only, no Android or game certification"}
    return payload,new_script,final,evidence
if __name__=="__main__":
    check(len(sys.argv)==5,"usage: old guest/ old source/ reviewed output/ destination")
    g,s,r,out=map(pathlib.Path,sys.argv[1:])
    old=(g/"trusted.bin").read_bytes()
    manifest=json.loads((g/"manifest.json").read_text())
    oldscript=(g/"init-guest").read_bytes()
    oldkotlin=(s/"LibraryVirgl353.kt").read_bytes()
    revision=(r/"init-guest").read_bytes()
    report=(r/"LibraryVirgl353.kt").read_bytes()
    inputs=(old,manifest,oldscript,oldkotlin,revision,report)
    result=assemble(*inputs)
    for idx in (0,2,3,4,5):
        bad=list(inputs)
        bad[idx]=bad[idx]+b"X"
        try: assemble(*bad)
        except (ValueError,AssertionError): pass
        else: raise AssertionError("tampered input accepted "+str(idx))
    check(sha((g/"fixture.exe").read_bytes())==FIXTURE_SHA,"fixed fixture mismatch")
    out.mkdir(parents=True,exist_ok=False)
    for name,data in zip(("trusted.bin","init-guest","LibraryVirgl353.kt"),result[:3]): (out/name).write_bytes(data)
    (out/"manifest.json").write_text(json.dumps(result[3],indent=2)+"\n")
    print("PF354_EXACT_BOOTSTRAP_SINGLE_SCRIPT_DELTA_OK",json.dumps(result[3],sort_keys=True))
    print("PF354_TAMPERED_INPUTS_REJECTED_5_OF_5")
