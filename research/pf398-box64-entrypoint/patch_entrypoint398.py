#!/usr/bin/env python3
"""PF398 separate experimental Bionic build: enable authentic upstream x86 glibc
startup implementation as well as Android's existing Bionic guest entrypoint."""
import pathlib,hashlib,sys
f=pathlib.Path(sys.argv[1]);b=f.read_bytes()
assert hashlib.sha256(b).hexdigest()=="39b9e6ddf4e5e57e2041fffc27c4e9f9850fa5bf51798ec344620fbb8757fd6d"
old=b'    emu->quit = 1; // finished!\n}\n#else\nEXPORT int32_t my___libc_start_main('
new=b'    emu->quit = 1; // finished!\n}\n#endif\n#if !defined(ANDROID) || defined(PF398_ANDROID_GLIBC_GUEST_ENTRY)\nEXPORT int32_t my___libc_start_main('
assert b.count(old)==1
patched=b.replace(old,new)
assert patched.replace(new,old)==b
f.write_bytes(patched)
print("PF398_ONLY_UPSTREAM_64BIT_ENTRYPOINT_PREPROCESSOR_SCOPE_CHANGED")
