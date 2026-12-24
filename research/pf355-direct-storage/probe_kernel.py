"""Minimal offline capability probe using exact PF353 boot kernel/bootstrap, no game/root disk."""
import gzip,hashlib,pathlib,sys,subprocess
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
def sha(b):return hashlib.sha256(b).hexdigest()
base,dest=map(pathlib.Path,sys.argv[1:])
raw=base.read_bytes()
assert sha(raw)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
items=parse(gzip.decompress(raw))
candidates=[(n,h,b) for n,h,b in items if n in ("bin/busybox","./bin/busybox")]
assert len(candidates)==1
n,h,b=candidates[0]
assert b[:4]==b"\x7fELF" and h[1]&0o170000==0o100000
script=b'''#!/bin/busybox sh
B=/bin/busybox
$B mount -t proc proc /proc
$B mount -t sysfs sysfs /sys
$B mount -t devtmpfs devtmpfs /dev
echo PF355_EXACT_KERNEL_BOOT
$B uname -r
$B cat /proc/filesystems
for fs in fuse fuseblk 9p virtiofs; do
  if $B grep -qw "$fs" /proc/filesystems; then echo "PF355_KERNEL_FS $fs REGISTERED"; else echo "PF355_KERNEL_FS $fs NOT_REGISTERED"; fi
done
if test -c /dev/fuse; then echo PF355_FUSE_DEVICE_PRESENT; else echo PF355_FUSE_DEVICE_ABSENT; fi
if test -r /proc/config.gz; then
  $B zcat /proc/config.gz | $B grep -E '^CONFIG_(FUSE_FS|VIRTIO_FS|9P_FS|NET_9P|NET_9P_FD|VIRTIO_CONSOLE)=' || :
fi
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
if test -n "$port" && test -c "$port"; then
  echo PF355_VIRTIO_PORT_PRESENT
  if exec 3<> "$port"; then
    printf 'PF355_GUEST_HELLO\n' >&3
    response=$($B timeout 10 $B head -n 1 <&3) || response=
    if test "$response" = PF355_HOST_ACK; then echo PF355_VIRTIO_PRIVATE_ROUNDTRIP_OK; else echo PF355_VIRTIO_PRIVATE_ROUNDTRIP_UNVERIFIED; fi
  fi
else
  echo PF355_VIRTIO_PORT_NOT_REGISTERED
fi
echo PF355_EXACT_KERNEL_PROBE_COMPLETE
$B poweroff -f
'''
subprocess.run(["sh","-n"],input=script,check=True)
def header(i,mode):
    return [i,mode,0,0,1,0,0,0,0,0,0,0,0]
entries=[]
for i,dir in enumerate(("bin","proc","sys","dev"),1): entries.append((dir,header(i,0o40755),b""))
nh=h.copy();nh[0]=10
entries += [("bin/busybox",nh,b),("init",header(11,0o100755),script),("TRAILER!!!",header(12,0),b"")]
out=gzip.compress(pack(entries),compresslevel=6,mtime=0)
assert {n:b for n,_,b in parse(gzip.decompress(out))}["bin/busybox"]==b
dest.write_bytes(out)
print("PF355_MINIMAL_EXACT_BOOTSTRAP_BUSYBOX_PIN",sha(b))
