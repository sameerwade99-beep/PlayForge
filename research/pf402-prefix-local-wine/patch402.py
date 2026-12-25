#!/usr/bin/env python3
"""Select ONLY Wine11's genuine upstream Android WINEPREFIX socket-directory
branch in the two x86 Debian guest objects. No host mappings/policy changes."""
import pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1])
paths={"server/request.c":"432a5918892acc7fbe825f410776574be76dfeec","dlls/ntdll/unix/server.c":"258a959de72d9e049a2fe34256be7293e255aa63"}
for name,sha in paths.items():
    p=root/name
    assert subprocess.check_output(["git","hash-object",str(p)],text=True).strip()==sha
    s=p.read_text()
    marker="#ifdef __ANDROID__  /* there's no /tmp dir on Android */\n"
    assert s.count(marker)==1
    assert "%s/.wineserver" in s and "/tmp/.wine-%u" in s
    s=s.replace(marker,"#if 1  /* PF402: select existing upstream Android prefix-local server directory for Android-hosted x86 guest */\n")
    p.write_text(s)
print("PF402_TWO_EXACT_UPSTREAM_ANDROID_PREFIX_LOCAL_SERVER_BRANCHES_ONLY")
