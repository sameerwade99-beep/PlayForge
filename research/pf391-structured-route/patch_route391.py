"""PF391 exact signed PF390 source replay. Only synthetic GPU evidence scope.
Legacy route, protected native engine, guard, storage and all other source unchanged."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1])
p=root/"FixedSession315.kt";raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="2452a1a82e5a87ebc119b4b91ed04c8604354846c5df8c321f65f662599c34ea"
for name,digest in (("LibraryVirgl353.kt","73011eff255192892e2f06ce806599b7ccf4880cc3ed04d88ec0817448d1d1da"),
                    ("GraphicsInventory360.kt","87bee92129436f2c2956f812863450da10067dc55a13c42ec8968d5d65bb9a72"),
                    ("ZinkModule389.kt","2faeeef4f04c5c285525989776094e4bdb17d90d88703c967e251a3ef423775d")):
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
s=raw.decode()
def once(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
once('            val serial = if (imported == null) raw else LibraryOutput318.evidence(raw)',
     '            val serial = if (imported == null) raw else LibraryOutput318.evidence(raw)\n            val routeSerial391 = if (graphicsDiagnostic360) GraphicsRoute391.scope(serial,zinkModule!=null) else serial')
once('check(ZinkModule389.actualHardware(raw,serial))','check(ZinkModule389.actualHardware(raw,routeSerial391))')
once('                LibraryVirgl353.requireRoute(serial)','                LibraryVirgl353.requireRoute(routeSerial391)\n                if(graphicsDiagnostic360)phases.add("PF391_ANDROID_STRUCTURED_GPU_ROUTE_EVIDENCE_OK")')
p.write_text(s)
print("PF391_ONLY_SYNTHETIC_ROUTE_SCOPE_SOURCE_PATCH_OK")
