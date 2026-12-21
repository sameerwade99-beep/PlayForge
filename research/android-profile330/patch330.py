from pathlib import Path
import hashlib,sys
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
def sha(b): return hashlib.sha256(b).hexdigest()
prior=(base/"assets/library328/trusted.bin").read_bytes()
assert len(prior)==23092341 and sha(prior)=="78b9bd037482e2c862260ac15d55f072bde58b248d08dde8edf48234f5252179"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert sha(suffix)=="b36dfa2ed8bb7f9a4e1a9402b9a597d693d63ec3735989a5f5a74fbdab241824" and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert sha(prefix)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
assert prefix==(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert sha(reviewed)=="beea7b8a661e2ffc9d17ec06202a7a9b0aa814104f91d94e3504fe0640d1b860"
payload=prefix+reviewed
assets=base/"assets/library330"
assets.mkdir()
(assets/"trusted.bin").write_bytes(payload)
source=base/"kotlin/com/playforge/playforge/FixedSession315.kt"
s=source.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
replace('FixedProfile309.Pin(23092341L, "78b9bd037482e2c862260ac15d55f072bde58b248d08dde8edf48234f5252179")',f'FixedProfile309.Pin({len(payload)}L, "{sha(payload)}")')
replace('else "library328/trusted.bin"','else "library330/trusted.bin"')
source.write_text(s)
print("PF330_ANDROID_REVIEWED_PAYLOAD_PIN",len(payload),sha(payload))
