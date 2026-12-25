"""PF394 explicit high-contrast choices only; same defaults and branch semantics."""
import hashlib,pathlib,sys
p=pathlib.Path(sys.argv[1]);raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="d751116ae289ecf647d75e32dd2e49e9a06091d7448fe90fdc7c7200c528ca1d"
s=raw.decode()
def once(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
once('                            .setView(choices)','                            .setView(DirectChoiceStyle394.content(choices,listOf(normal,original,zink,desktop)))')
assert 'choices.check(normal.id)' in s and 'runDirectGame355(grant,docs,entry,false,false,false)' in s
p.write_text(s)
print("PF394_RADIO_CONTRAST_ONLY_SOURCE_PATCH_OK")
