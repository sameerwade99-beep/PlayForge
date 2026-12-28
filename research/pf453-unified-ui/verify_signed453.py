#!/usr/bin/env python3
"""PF453 final signer output must preserve all reviewed unsigned ZIP members."""
import json,pathlib,sys,zipfile
from repack453 import entries,pin,encoded_sha,signature_entry,CHANGE
unsigned,signed,evidence,proof=map(pathlib.Path,sys.argv[1:5])
expected=json.loads((proof/'all-entry-pins.json').read_text())
oldproof=json.loads((proof/'retained-payload-proof.json').read_text())
assert set(oldproof['changes'])==CHANGE
assert oldproof['other_flutter']==11 and oldproof['native']==63 and oldproof['dex']==6
with zipfile.ZipFile(unsigned) as a,zipfile.ZipFile(signed) as b:
    ea,eb=entries(a),entries(b);assert ea==eb==set(expected)
    assert not any(signature_entry(n) for n in ea)
    for n in sorted(ea):
        assert pin(a,n)==expected[n]==pin(b,n),n
        assert encoded_sha(a,n)==encoded_sha(b,n),n
    (evidence/'all-entry-pins.json').write_text(json.dumps(expected,indent=2,sort_keys=True)+'\n')
(evidence/'retained-payload-proof.json').write_text(json.dumps(oldproof,indent=2,sort_keys=True)+'\n')
print('PF453_SIGNED_ALL_ENTRIES_AND_COMPRESSED_STREAMS_IDENTICAL_TO_REVIEWED_UNSIGNED', len(expected))
