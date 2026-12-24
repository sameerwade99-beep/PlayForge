#!/usr/bin/env python3
"""Apply precise PF348 archival change and renderer-only comparisons to exact legacy gate."""
import hashlib, pathlib, re, sys
FINISH_BLOB="8a1e5addbc6df4b689488b71d797196a300ecf3d"
ADDON_BLOB="8f81a9ccae943fc7c01f859048f0f81b0de3c1cc"
PIN="1038288c87904bb43b4acdb89862771af058f5a43190ce9fce64993413e20e43"
SIZE=575088
RENDERER="lib/arm64-v8a/libvirglrende256.so"
ORIGINAL_ASSERT='        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n'
# Same loop remains mandatory; exact old and new renderer provenance checked.
REPLACEMENT=f'''        if n=="{RENDERER}":
            import os,pathlib
            original=(pathlib.Path(os.environ["RUNNER_TEMP"])/"pf348-renderer-evidence"/"original-renderer-pin.txt").read_text().strip()
            assert len(original)==64 and original!="{PIN}"
            assert digest(old,n)==original,n
            assert new.getinfo(n).file_size=={SIZE} and digest(new,n)=="{PIN}",n
        else:
    {ORIGINAL_ASSERT}'''
def blob(s):
    return hashlib.sha1(f"blob {len(s)}\0".encode()+s).hexdigest()
def one(s,a,b,n=1):
    if s.count(a)!=n: raise ValueError((a,s.count(a),n))
    return s.replace(a,b)
def patch_block(s,tag,marker):
    # Exact tagged heredoc, not any unrelated historic comparison.
    pat=re.compile(r"(<<'"+tag+r"'\n)(.*?)(\n"+tag+r"\n)",re.S)
    matches=list(pat.finditer(s))
    assert len(matches)==1,tag
    m=matches[0]; body=m.group(2)
    assert '"lib/arm64-v8a/libvirgl"' in body
    assert 'assert old.namelist().count(n)==new.namelist().count(n)==1,n' in body
    a='with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:'
    body=one(body,a,a+f'\n    assert "{RENDERER}" in protected(old) and "{RENDERER}" in protected(new)')
    body=one(body,ORIGINAL_ASSERT,REPLACEMENT)
    body=one(body,marker,marker+"_EXCEPT_PINNED_PF348_TRACE_RENDERER")
    compile(body,tag,"exec")
    return s[:m.start(2)]+body+s[m.end(2):]
def transform(f,a):
    assert blob(f)==FINISH_BLOB and blob(a)==ADDON_BLOB
    f=f.decode();a=a.decode()
    old='cp "$RUNNER_TEMP/integrate-preview-218.py" "$RUNNER_TEMP/preview216/214-interactive-stream-proof.json" "$dest/"'
    new='''cp "$RUNNER_TEMP/integrate-preview-218.py" "$dest/"
mkdir -p "$dest/pf348-history216"
cp "$RUNNER_TEMP/pf348-history216/"{original216.log,signed347.log,manifest.json,verify.py,SHA256SUMS} "$dest/pf348-history216/"'''
    f=one(f,old,new)
    assert "preview216/" not in f
    old='gh api "repos/$repo/contents/.github/scripts/verify-preview-338-addon.sh?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/verify-preview-338-addon.sh"'
    new='test -s "$RUNNER_TEMP/verify-preview-338-addon.sh"\nsha256sum -c "$RUNNER_TEMP/pf348-finish-patched.sha256"'
    f=one(f,old,new)
    for tag,marker in [
       ("PY329","PF329_APK_PRESERVED_328_ENGINE_GRAPHICS_AND_SIGNING_OK"),
       ("PY330","PF330_APK_PRESERVED_329_ENGINE_GRAPHICS_AND_SIGNING_OK"),
       ("PY331","PF331_APK_PRESERVED_330_ENGINE_GRAPHICS_AND_SIGNING_OK"),
       ("PY334","PF334_SIGNED_APK_PRESERVES_331_AND_ADDS_ONLY_REVIEWED_OPTIONAL_GUEST"),
       ("PY335","PF335_SIGNED_APK_PRESERVES_334_ALL_PROTECTED_INPUTS"),
    ]:f=patch_block(f,tag,marker)
    a=patch_block(a,"PY","PF339_SIGNED_APK_PRESERVES_335_ALL_PROTECTED_INPUTS_AND_EXACT_SERIALIZED_PAYLOAD")
    assert f.count("EXCEPT_PINNED_PF348_TRACE_RENDERER")==5 and a.count("EXCEPT_PINNED_PF348_TRACE_RENDERER")==1
    return f,a
if __name__=="__main__":
    f,a=map(pathlib.Path,sys.argv[1:3])
    nf,na=transform(f.read_bytes(),a.read_bytes())
    f.write_text(nf);a.write_text(na)
    print("PF348_LEGACY_FINISH_SIX_EXACT_RENDERER_DELTAS_AND_ARCHIVAL_COPY_PATCHED")
