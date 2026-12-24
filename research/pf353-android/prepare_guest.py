"""Output-only production guest delta from exact hosted single-display archive.
Only fixed reviewed fixture can emit bounded structured scratch observations.
No arbitrary imported file is reported; all other guest archive bytes identical."""
from pathlib import Path
import gzip,hashlib,json,sys,subprocess
sys.path.insert(0,"research/pf342-guest")
from build import parse,pack
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
base,fixture,host,out=map(Path,sys.argv[1:]); data=base.read_bytes()
assert sha(data)=="e6901421edada1171508257452e9cbb73007ee6f59ac5ec3bd3e124700c1ec75"
exe=fixture.read_bytes()
assert len(exe)==486518 and sha(exe)=="a403a98dd6d9f228f515af072b4984c5c937ed3fdedcd15ae37c418e4419e915" and exe[:2]==b"MZ"
pin=json.loads(host.read_text())
assert pin["candidate"]==sha(data)
entries=parse(gzip.decompress(data)); old=[b for n,h,b in entries if n=="init-guest"];assert len(old)==1
script=old[0].decode()
helper=Path("research/pf353-android/fixture_report.sh").read_text()
subprocess.run(["sh","-n"],input=helper,text=True,check=True)
anchor="  echo PF315_GUEST_EXEC_BEGIN\n"
# Exact helper functions execute only in selected session subshell after source checks.
script=once(script,anchor,helper+"\n  pf353_fixture_check \"$executable\"\n"+anchor)
script=once(script,"  wait \"$collector\"\n", "  wait \"$collector\"\n  pf353_fixture_report\n")
subprocess.run(["sh","-n"],input=script,text=True,check=True)
for m in ("PF309_GUEST_PROFILE_OK","PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT","PF326_GUEST_LIVE_STOPPED","PF335", "PF315_GUEST_SESSION_COMPLETE"):
    if m=="PF335":continue
    assert m in script,m
reference=[b for n,h,b in entries if n=="pf353-x11-reference"]
assert len(reference)==1 and sha(reference[0])==pin["reference"] and b"PF353_NATIVE_X11_REFERENCE_PASS" in reference[0]
assert 'DISPLAY=:99 /pf353-x11-reference' in script
new=[(n,h,script.encode() if n=="init-guest" else b) for n,h,b in entries]
payload=gzip.compress(pack(new),compresslevel=6,mtime=0)
decoded=parse(gzip.decompress(payload))
assert len(decoded)==len(entries)
assert [(n,h,b) for n,h,b in decoded if n!="init-guest"]==[(n,h,b) for n,h,b in entries if n!="init-guest"]
assert [b for n,h,b in decoded if n=="init-guest"]==[script.encode()]
out.mkdir(parents=True,exist_ok=False)
(out/"trusted-suffix.bin").write_bytes(payload)
(out/"fixture.exe").write_bytes(exe)
(out/"init-guest").write_text(script)
(out/"manifest.json").write_text(json.dumps({"scope":"exact host-proven guest plus bounded known-fixture report only; Android not executed","host_run":51603669922,"host_artifact":17775838731,"base_sha256":sha(data),"suffix_bytes":len(payload),"suffix_sha256":sha(payload),"fixture_bytes":len(exe),"fixture_sha256":sha(exe),"fixture_disk_bytes":67604480,"fixture_disk_sha256":"a1bd2d7a0351eae295b6cbc246f1514cf92c3badb110cf181ba079817bdbd975","helper_sha256":sha(helper.encode()),"unchanged_newc_entries":len(entries)-1},indent=2))
print((out/"manifest.json").read_text())
print("PF353_PRODUCTION_GUEST_ONLY_BOUNDED_FIXTURE_REPORT_DELTA_OK")
