"""Stage a read-only FUSE mount experiment on the same PF353 boot kernel."""
import gzip,hashlib,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
def sha(b):return hashlib.sha256(b).hexdigest()
base,helper,client,manifest,sums,dest=map(pathlib.Path,sys.argv[1:])
raw=base.read_bytes()
assert sha(raw)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
old=parse(gzip.decompress(raw))
choices=[(n,h,b) for n,h,b in old if n in ("bin/busybox","./bin/busybox")]
assert len(choices)==1
_,h,b=choices[0]
assert b[:4]==b"\x7fELF" and h[1]&0o170000==0o100000
init=b'''#!/bin/busybox sh
B=/bin/busybox
fail() { echo "PF355_ACTUAL_FUSE_FAILED $*"; $B poweroff -f; exit 1; }
$B mount -t proc proc /proc || fail proc
$B mount -t sysfs sysfs /sys || fail sys
$B mount -t devtmpfs devtmpfs /dev || fail dev
test -c /dev/fuse || fail fuse_device
echo PF355_FUSE_EXACT_KERNEL_READY
n=0
port=
while test "$n" -lt 15; do
  for f in /sys/class/virtio-ports/*/name; do
    if test -f "$f" && test "$($B cat "$f")" = playforge.read355; then
      p=${f%/name}; port=/dev/${p##*/}; break
    fi
  done
  if test -n "$port" && test -c "$port"; then break; fi
  n=$((n+1)); $B sleep 1
done
test -n "$port" && test -c "$port" || fail virtio
/pf355-fuse --validate-manifest /pf355-manifest.tsv || fail manifest
/pf355-fuse "$port" &
pid=$!
n=0
while test "$n" -lt 20; do
  if $B grep -q ' /mnt/game355 fuse' /proc/mounts; then break; fi
  kill -0 "$pid" 2>/dev/null || fail fuse_daemon
  n=$((n+1)); $B sleep 1
done
$B grep ' /mnt/game355 fuse' /proc/mounts || fail mount
echo PF355_FUSE_ACTUAL_READONLY_MOUNT_OK
$B ls -la /mnt/game355 /mnt/game355/data || fail listing
$B sha256sum -c /pf355-sums.txt || fail digest
echo PF355_FUSE_GUEST_FILE_SHA256_OK
/pf355-test success || fail unprivileged_reads
/pf355-test removed || fail detached_source
if $B head -c 1 /mnt/game355/data/large.rpf >/dev/null 2>&1; then fail returned_stale_data; fi
echo PF355_FUSE_GUEST_NO_STALE_READ_AFTER_DISCONNECT_OK
$B umount /mnt/game355 || fail unmount
wait "$pid" || :
echo PF355_ACTUAL_GUEST_FUSE_SOURCE_MOUNT_COMPLETE
$B poweroff -f
'''
subprocess.run(["sh","-n"],input=init,check=True)
def header(i,mode):return [i,mode,0,0,1,0,0,0,0,0,0,0,0]
entries=[]
for i,d in enumerate(("bin","proc","sys","dev","mnt","mnt/game355","etc","tmp"),1):
    entries.append((d,header(i,0o40755),b""))
nh=h.copy();nh[0]=20
entries.append(("bin/busybox",nh,b))
entries.append(("bin/sh",header(21,0o120777),b"busybox"))
entries.append(("etc/mtab",header(22,0o120777),b"/proc/mounts"))
for i,(name,file) in enumerate((("pf355-fuse",helper),("pf355-test",client),("pf355-manifest.tsv",manifest),("pf355-sums.txt",sums)),23):
    data=file.read_bytes()
    if name in ("pf355-fuse","pf355-test"):assert data[:4]==b"\x7fELF"
    entries.append((name,header(i,0o100755 if i<25 else 0o100644),data))
entries.extend([("init",header(30,0o100755),init),("TRAILER!!!",header(31,0),b"")])
out=gzip.compress(pack(entries),compresslevel=6,mtime=0)
assert {n:b for n,_,b in parse(gzip.decompress(out))}["bin/busybox"]==b
dest.write_bytes(out)
print("PF355_FUSE_GUEST_BOOTSTRAP_ASSEMBLED",sha(out))
