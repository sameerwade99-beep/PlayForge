from pathlib import Path
import re, sys
root=Path(sys.argv[1])
for label,code in (("root",0),("nested",23)):
    lines=(root/(label+".log")).read_text(errors="replace").replace("\r","").splitlines()
    assert lines.count("PF318_GUEST_LOG_BYTES=8192")==1, label
    prefixes=[l for l in lines if l.startswith("PF318_APP_LOG: ")]
    assert "PF318_APP_LOG: PF318_FIXTURE_STDOUT" in prefixes, label
    assert "PF318_APP_LOG: PF318_FIXTURE_STDERR" in prefixes, label
    assert "PF318_APP_LOG: PF315_GUEST_PROCESS_EXIT=99" in prefixes, label
    assert [l for l in lines if l.startswith("PF315_GUEST_PROCESS_EXIT=")] == [f"PF315_GUEST_PROCESS_EXIT={code}"]
    assert lines.index("PF315_GUEST_WINESERVER_DRAINED") < lines.index("PF318_GUEST_LOG_BYTES=8192") < lines.index("PF315_GUEST_SESSION_COMPLETE")
    assert sum(len(l.encode())+1 for l in prefixes) < 18000
    print(f"PF318A_BOUNDED_WINE_OUTPUT_OK {label} exit={code}")
assert "PF318_GUEST_LOG_BYTES=" not in (root/"tampered.log").read_text(errors="replace")
print("PF318A_WINE_DIAGNOSTIC_OUTPUT_HOST_OK")
