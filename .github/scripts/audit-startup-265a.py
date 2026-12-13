#!/usr/bin/env python3
"""Read-only startup contract audit against the signed 264A payload and retained build evidence."""
import hashlib,json,pathlib,re,subprocess,sys,tempfile,zipfile
root,report=map(pathlib.Path,sys.argv[1:])
report.mkdir(parents=True,exist_ok=True)
evidence=root/"wine263a-candidate"
pins=json.loads((evidence/"263a-manifest.json").read_text())
data=json.loads((evidence/"264a-data-pins.json").read_text())
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def zsha(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
apk=root/"PlayForge-preview-264.apk"
assert sha(apk)=="db1bcfa01bedb344db5605067b3fb8450e86e42ec4df75159f27f20113738daa"
patch=(evidence/"262c/262c-complete.patch").read_text()
assert 'return build_path_and_exec( pid, ntdll_dir, "libplayforge_wineserver260.so", argv );' in patch
assert 'wineloader = build_path( ntdll_dir, "libplayforge_wine260.so" );' in patch
assert "PF262C_DATA_ROOT" in patch
native="lib/arm64-v8a/"
pre_asset="assets/diagnostic/wine263/preloader.bin"
data_asset="assets/diagnostic/wine263/windows-data.zip"
loader=native+"libplayforge_wine260.so"
server_expected=native+"libplayforge_wineserver260.so"
server_original=native+"libplayforge_native_wineserver.so"
# The unmodified upstream preloader_exec constructs argv[1] + "-preloader".
pre_expected=loader+"-preloader"
with zipfile.ZipFile(apk) as z:
    names=z.namelist()
    assert len(names)==len(set(names))
    for group,base in (("native",native),("assets","assets/diagnostic/wine263/")):
        for name,pin in pins[group].items():
            p=base+name
            assert names.count(p)==1 and z.getinfo(p).file_size==pin["bytes"]
            assert zsha(z,p)==pin["sha256"],p
    assert len(pins["native"])==27 and len(pins["assets"])==2
    assert server_original in names and server_expected not in names
    assert pre_expected not in names and pre_asset in names
    original_sha=zsha(z,server_original)
    candidate=evidence/"262c/candidate/libplayforge_wineserver260.so"
    candidate_sha=sha(candidate)
    assert original_sha=="dc0c55d60f867edd24766cf5c4c7b7f368a61118a356875d05ce9532e23e02d7"
    assert candidate_sha==original_sha, "Server bytes differ; review before any future integration"
    assert data["archive"]["sha256"]==zsha(z,data_asset)
    assert data["files"]==841 and data["pe"]==754 and data["bytes"]==1052255674
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td)/"preloader.inert"
        p.write_bytes(z.read(pre_asset))
        p.chmod(0o600)
        assert sha(p)==pins["assets"]["preloader.bin"]["sha256"]
        elf=subprocess.check_output(["readelf","-W","-h","-l","-d","-r",str(p)],text=True)
        assert "DYN" in elf and "AArch64" in elf and "(NEEDED)" not in elf
        (report/"preloader-elf.txt").write_text(elf)
    result={"scope":"Read-only package and source audit. No native, PE, WineBoot or preloader execution. No changes to policy or gate.",
        "apk_sha256":sha(apk),"native_verified":27,"assets_verified":2,
        "server":{"original":server_original,"requested":server_expected,"requested_present":False,"original_sha256":original_sha,"candidate_sha256":candidate_sha,"byte_identical":True,"runtime_protocol_not_tested":True},
        "preloader":{"requested":pre_expected,"requested_present":False,"inert_asset":pre_asset,"asset_present":True,"runtime_not_tested":True},
        "data":{"archive_sha256":data["archive"]["sha256"],"files":841,"pe":754,"bytes":data["bytes"],"device_staging_not_repeated":True},
        "blockers":["expected WineServer filename absent","expected executable preloader absent","WineBoot authorization hold","runtime preloader reservation and server handshake unverified","AMD64 translation on Android unverified"],
        "decision":"Do not mark startup ready; do not copy or execute inert preloader or activate alternate server."}
    (report/"startup-contract.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PF265A_APK_PINS_OK")
    print("PF265A_WINESERVER_BYTES_IDENTICAL")
    print("PF265A_WINESERVER_EXPECTED_PATH_ABSENT")
    print("PF265A_PRELOADER_EXPECTED_PATH_ABSENT")
    print("PF265A_PRELOADER_INERT_METADATA_OK")
    print("PF265A_STARTUP_BLOCKED")
    print("PF265A_READ_ONLY_AUDIT_COMPLETE")
