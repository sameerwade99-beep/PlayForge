#!/usr/bin/env python3
"""Host experiment only: retain exact PF418 security gates and require approved root's own libcrypto."""
import hashlib,pathlib,sys
d=pathlib.Path(sys.argv[1])
p=d/"init-guest-original419";b=p.read_bytes()
assert len(b)==20446 and hashlib.sha256(b).hexdigest()=="5971ff86f5e5af407a51bbccf4317b2f7b7575c9537d15f22977c5a38c61de09"
guest=b.decode()
old='    command -v unshare >/dev/null && command -v readlink >/dev/null || screen_fail\n'
new='''    # Exact protected guest dependency already installed by authenticated Debian debootstrap.
    crypto_path=/usr/lib/x86_64-linux-gnu/libcrypto.so.3
    test -f "$crypto_path" && test ! -L "$crypto_path" || screen_fail
    case "$(stat -c '%u:%g:%a' "$crypto_path")" in 0:0:644|0:0:755) ;; *) screen_fail;; esac
    crypto_version=$(dpkg-query -W -f='@{Version}' libssl3:amd64) || screen_fail
    test "$crypto_version" = '3.0.20-1~deb12u2' || screen_fail
    crypto_digest=$(sha256sum "$crypto_path" | cut -d ' ' -f 1) || screen_fail
    test "@{#crypto_digest}" -eq 64 || screen_fail
    case "$crypto_digest" in *[!0-9a-f]*) screen_fail;; esac
    echo "PF419_LIBCRYPTO_PACKAGE=$crypto_version"
    echo "PF419_LIBCRYPTO_FILE_SHA=$crypto_digest"
    command -v unshare >/dev/null && command -v readlink >/dev/null || screen_fail
'''.replace('@{',chr(36)+'{')
assert guest.count(old)==1
guest=guest.replace(old,new)
assert guest.count("PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED")==1
assert guest.count("PF418_ROOT_SHM_ID_GONE")==1
assert guest.count("PF315_GUEST_PROCESS_EXIT=%s")==1
(d/"init-guest").write_text(guest)
