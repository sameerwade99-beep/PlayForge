"""Add a separate directly-mounted library guest payload to reviewed PF354 guest; no APK."""
import gzip,hashlib,json,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
OLD_SHA="9d5163191728c7b5db5a71fa22cb184cd6ab6c8d2be7e9acb40c746897dc49d2"
OLD_BYTES=36460579
BOOT_SHA="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    if s.count(a)!=1:raise ValueError("ambiguous reviewed anchor: "+a[:160])
    return s.replace(a,b)
def transform(init,guest):
    # Data volume remains read-only, hash checked and extracted to guarded scratch. In this
    # separate route it contains ONLY the fixed control file and manifest, not the user's game.
    a="echo PF309_GAME_FILES_VERIFIED\n"
    init=once(init,a,a+'''test -f /newroot/home/pfprobe/pf309/pf355-manifest.tsv
test ! -L /newroot/home/pfprobe/pf309/pf355-manifest.tsv
test -f /newroot/home/pfprobe/pf309/pf355-entry.txt
test ! -L /newroot/home/pfprobe/pf309/pf355-entry.txt
test -s /pf355-fuse
test ! -e /newroot/pf355-fuse
test ! -e /newroot/pf355-manifest.tsv
test ! -e /newroot/pf355-entry.txt
/bin/busybox cp /pf355-fuse /newroot/pf355-fuse
/bin/busybox chmod 0755 /newroot/pf355-fuse
/bin/busybox cmp /pf355-fuse /newroot/pf355-fuse
/bin/busybox cp /newroot/home/pfprobe/pf309/pf355-manifest.tsv /newroot/pf355-manifest.tsv
/bin/busybox cp /newroot/home/pfprobe/pf309/pf355-entry.txt /newroot/pf355-entry.txt
/bin/busybox chmod 0444 /newroot/pf355-manifest.tsv /newroot/pf355-entry.txt
/bin/busybox cmp /newroot/home/pfprobe/pf309/pf355-manifest.tsv /newroot/pf355-manifest.tsv
/bin/busybox cmp /newroot/home/pfprobe/pf309/pf355-entry.txt /newroot/pf355-entry.txt
echo PF355_CONTROL_METADATA_ONLY
''')
    anchor='''  cd /home/pfprobe/pf309
  sha256sum -c /pf309-expected.sha256
  entry=$(cat /pf309-entry)
  executable="/home/pfprobe/pf309/$entry"
  test -f "$executable"
  cd "$(dirname "$executable")"'''
    replacement=r'''  cd /home/pfprobe/pf309
  sha256sum -c /pf309-expected.sha256
  test "$(cat /pf309-entry)" = Direct3D.exe
  test -s /pf355-manifest.tsv
  test -s /pf355-entry.txt
  /pf355-fuse --validate-manifest /pf355-manifest.tsv
  entry=$(cat /pf355-entry.txt)
  case "$entry" in *.[eE][xX][eE]) ;; *) exit 74 ;; esac
  awk -F '\t' -v expected="$entry" '$3==expected { count++ } END { exit(count==1?0:1) }' /pf355-manifest.tsv
  test ! -e /mnt/game355
  mkdir -m 0755 /mnt/game355
  test -c /dev/fuse
  pf355_port=
  pf355_tries=0
  while test "$pf355_tries" -lt 30; do
    for pf355_name in /sys/class/virtio-ports/*/name; do
      if test -f "$pf355_name" && test "$(cat "$pf355_name")" = playforge.read355; then
        pf355_dir=${pf355_name%/name}
        pf355_port=/dev/${pf355_dir##*/}
        break
      fi
    done
    if test -n "$pf355_port" && test -c "$pf355_port"; then break; fi
    pf355_tries=$((pf355_tries+1)); sleep 1
  done
  test -n "$pf355_port" && test -c "$pf355_port"
  /pf355-fuse "$pf355_port" > /tmp/pf355-fuse.log 2>&1 &
  pf355_pid=$!
  pf355_tries=0
  while ! grep -q ' /mnt/game355 fuse' /proc/mounts; do
    kill -0 "$pf355_pid"
    pf355_tries=$((pf355_tries+1)); test "$pf355_tries" -lt 30; sleep 1
  done
  awk '$2=="/mnt/game355" && $3 ~ /^fuse/ && $4 ~ /(^|,)ro(,|$)/ {found=1} END {exit(found?0:1)}' /proc/mounts
  echo PF355_DIRECT_SOURCE_MOUNT_READY
  executable="/mnt/game355/$entry"
  test -f "$executable"
  test -r "$executable"
  echo PF355_DIRECT_ENTRY_READY
  cd "$(dirname "$executable")"'''
    guest=once(guest,anchor,replacement)
    # This is not PF353's fixed diagnostic fixture, whose original gate stays unchanged in the old route.
    guest=once(guest,'  pf353_fixture_check "$executable"\n','  pf353_fixture=0\n')
    guest=once(guest,'  rm -rf "$capture"\n)',r'''  rm -rf "$capture"
  cd /home/pfprobe/pf309
  sha256sum -c /pf309-expected.sha256
  umount /mnt/game355
  wait "$pf355_pid" || :
  test ! -e /proc/"$pf355_pid"
  if grep -q ' /mnt/game355 fuse' /proc/mounts; then exit 74; fi
  echo PF355_DIRECT_SOURCE_UNMOUNTED
)''')
    for text in (init,guest):subprocess.run(["sh","-n"],input=text,text=True,check=True)
    for marker in ("PF309_TAMPER_REJECTED_BEFORE_EXTRACT","PF309_RAW_DISK_HASH_OK","PF309_DATA_DISK_READ_ONLY_OK","PF309_DISPOSABLE_GAME_STORAGE_OK","PF309_GAME_FILES_VERIFIED","PF355_CONTROL_METADATA_ONLY"):
        assert marker in init
    for marker in ("PF309_GUEST_PROFILE_OK","PF353_GAME_ACCELERATED_READY","PF355_DIRECT_SOURCE_MOUNT_READY","PF355_DIRECT_ENTRY_READY","PF355_DIRECT_SOURCE_UNMOUNTED","PF315_GUEST_SESSION_COMPLETE"):
        assert marker in guest
    return init,guest
def main():
    old,helper,old_evidence,out=map(pathlib.Path,sys.argv[1:])
    source=(old/"trusted.bin").read_bytes();meta=json.loads((old/"manifest.json").read_text())
    if len(source)!=OLD_BYTES or sha(source)!=OLD_SHA:raise ValueError("PF354 trusted payload changed")
    prefix=source[:meta["bootstrap_bytes"]];suffix=source[len(prefix):]
    assert sha(prefix)==BOOT_SHA and sha(suffix)==meta["new_suffix_sha256"]
    entries=parse(gzip.decompress(suffix))
    assert sum(n=="init" for n,h,b in entries)==sum(n=="init-guest" for n,h,b in entries)==1
    original={n:b for n,h,b in entries if n!="TRAILER!!!"}
    assert "pf355-fuse" not in original
    helper_bytes=helper.read_bytes()
    proof=[row.split()[0] for row in old_evidence.read_text().splitlines() if row.split()[-1].endswith("/pf355-fuse")]
    assert len(proof)==1 and sha(helper_bytes)==proof[0],"helper differs from actual guest-tested FUSE binary"
    a,b=transform(original["init"].decode(),original["init-guest"].decode())
    changed={"init":a.encode(),"init-guest":b.encode()}
    h0=next(h for n,h,b in entries if n=="pf353-x11-reference").copy()
    h0[0]=max(h[0] for n,h,b in entries)+1
    assert h0[1]&0o170000==0o100000
    new=[(n,h,changed.get(n,b)) for n,h,b in entries[:-1]]+[("pf355-fuse",h0,helper_bytes),entries[-1]]
    packed=gzip.compress(pack(new),compresslevel=6,mtime=0)
    decoded=parse(gzip.decompress(packed))
    assert [(n,h,b) for n,h,b in decoded if n not in ("init","init-guest","pf355-fuse")]==[(n,h,b) for n,h,b in entries if n not in ("init","init-guest")]
    assert [(n,b) for n,h,b in decoded if n in changed]==[(n,changed[n]) for n,h,b in entries if n in changed]
    assert next(b for n,h,b in decoded if n=="pf355-fuse")==helper_bytes
    candidate=prefix+packed
    assert candidate[:len(prefix)]==prefix
    out.mkdir(parents=True,exist_ok=False)
    (out/"trusted-direct.bin").write_bytes(candidate)
    (out/"init").write_text(a);(out/"init-guest").write_text(b)
    (out/"pf355-fuse").write_bytes(helper_bytes)
    (out/"manifest.json").write_text(json.dumps({"scope":"separate direct source guest only, no APK/device proof","prior_sha":OLD_SHA,"trusted_bytes":len(candidate),"trusted_sha256":sha(candidate),"bootstrap_sha256":BOOT_SHA,"old_suffix_sha256":sha(suffix),"new_suffix_sha256":sha(packed),"helper_sha256":sha(helper_bytes),"unchanged_entries":len(entries)-2,"changed_scripts":{n:sha(v) for n,v in changed.items()}},indent=2)+"\n")
    print("PF355_SEPARATE_GUEST_SOURCE_MOUNT_DELTA_OK", (out/"manifest.json").read_text())
if __name__=="__main__":main()
