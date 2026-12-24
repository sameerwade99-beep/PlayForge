"""Extend exact previous FUSE probe with Wine Win64 and mmap execution in disposable root snapshot."""
import gzip,pathlib,subprocess,sys,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
root,helper,test,manifest,sums,dest=map(pathlib.Path,sys.argv[1:])
base=dest.with_suffix(".base.gz")
subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name("stage_fuse355.py")),str(root),str(helper),str(test),str(manifest),str(sums),str(base)],check=True)
entries=parse(gzip.decompress(base.read_bytes()))
init=next(b for n,h,b in entries if n=="init")
anchor=b"/pf355-test success || fail unprivileged_reads\n"
assert init.count(anchor)==1
extra=b'''# Run the real approved Wine 11 root in QEMU's disposable overlay; original root never modified.
$B mkdir -p /wine-root
$B mount -t ext4 /dev/sda /wine-root || fail wine_root_mount
test -x /wine-root/github/home/wine-wow64/bin/wine || fail wine_binary
test -d /wine-root/home/pfprobe/prefix || fail wine_prefix
$B mkdir -p /wine-root/mnt/game355
for n in dev proc sys; do $B mount -o bind /$n /wine-root/$n || fail root_bind; done
$B mount -o bind /mnt/game355 /wine-root/mnt/game355 || fail game_bind
$B chroot /wine-root /usr/bin/setpriv --reuid=1000 --regid=1000 --clear-groups /usr/bin/env -i HOME=/home/pfprobe PATH=/usr/bin:/bin GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 /usr/bin/Xvfb :99 -screen 0 640x480x24 -nolisten tcp >/tmp/pf355-xvfb.log 2>&1 &
xp=$!
n=0
while ! test -S /wine-root/tmp/.X11-unix/X99; do
  n=$((n+1)); test "$n" -lt 45 || fail wine_xvfb; $B sleep 1
done
wine_cmd() {
  $B timeout -k 10 240 $B chroot /wine-root /usr/bin/setpriv --reuid=1000 --regid=1000 --clear-groups /usr/bin/env -i HOME=/home/pfprobe USER=pfprobe LOGNAME=pfprobe PATH=/github/home/wine-wow64/bin:/usr/bin:/bin LC_ALL=C WINEPREFIX=/home/pfprobe/prefix WINEDEBUG=-all,err+all WINEDLLOVERRIDES=mscoree,mshtml= DISPLAY=:99 GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 "$@"
}
wine_cmd /github/home/wine-wow64/bin/wine --version || fail wine_version
wine_cmd /github/home/wine-wow64/bin/wine /mnt/game355/DirectRead355.exe > /tmp/pf355-wine.log 2>&1
wrc=$?
$B cat /tmp/pf355-wine.log
echo "PF355_WIN64_SOURCE_PROCESS_EXIT=$wrc"
test "$wrc" = 0 || fail direct_wine
$B tr -d '\\015' < /tmp/pf355-wine.log > /tmp/pf355-wine-normalized.log
for marker in PF355_WIN64_SOURCE_RANDOM_READ_OK PF355_WIN64_SOURCE_MAPPING_READ_OK PF355_WIN64_SOURCE_WRITE_REJECTED PF355_WIN64_DIRECT_SOURCE_EXEC_OK; do
  $B grep -Fx "$marker" /tmp/pf355-wine-normalized.log || fail wine_marker
done
wine_cmd /github/home/wine-wow64/bin/wineserver -w || fail wineserver
echo PF355_WINE11_FROM_FUSE_DIRECT_OK
kill "$xp" 2>/dev/null || :
wait "$xp" 2>/dev/null || :
$B umount /wine-root/mnt/game355 || fail wine_game_unbind
for n in sys proc dev; do $B umount /wine-root/$n || fail root_unbind; done
$B umount /wine-root || fail wine_root_unmount
'''
# Replace only the earlier Linux UID1000 fixture call; Wine now exercises that same user itself.
newinit=init.replace(anchor,extra)
subprocess.run(["sh","-n"],input=newinit,check=True)
out=gzip.compress(pack([(n,h,newinit if n=="init" else b) for n,h,b in entries]),compresslevel=6,mtime=0)
assert [(n,h,b) for n,h,b in parse(gzip.decompress(out)) if n!="init"]==[(n,h,b) for n,h,b in entries if n!="init"]
dest.write_bytes(out)
print("PF355_DIRECT_WINE_BOOTSTRAP_EXACT_DELTA",hashlib.sha256(out).hexdigest())
