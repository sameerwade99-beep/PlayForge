#!/bin/sh
# Root only, inside the reporter's distinct mount namespace.
set -eu
test "$#" -eq 3
test "$(id -u)" = 0
test "$(readlink /proc/self/ns/mnt)" != "$3"
test -d /run/pf416-hidden && test ! -L /run/pf416-hidden
test "$(stat -c '%u:%g:%a' /run/pf416-hidden)" = 0:0:0
for path416 in /mnt/game355 /home/pfprobe; do
    test -d "$path416" && test ! -L "$path416"
    mount --bind /run/pf416-hidden "$path416"
    mount -o remount,bind,ro,nosuid,nodev,noexec "$path416"
    test "$(stat -c '%d:%i' "$path416")" = "$(stat -c '%d:%i' /run/pf416-hidden)"
    awk -v p="$path416" '$2==p && $4 ~ /(^|,)ro(,|$)/ {ok=1} END{exit(ok?0:1)}' /proc/mounts
done
setpriv --reuid=1001 --regid=1001 --clear-groups --no-new-privs /bin/sh -c '
    test "$(id -u)" = 1001 && test "$(id -g)" = 1001 &&
    ! test -r /mnt/game355 && ! test -x /mnt/game355 &&
    ! test -r /home/pfprobe && ! test -x /home/pfprobe
'
echo PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED
exec setpriv --reuid=1001 --regid=1001 --clear-groups --no-new-privs --bounding-set=-all --inh-caps=-all --ambient-caps=-all env -i PATH=/usr/bin:/bin HOME=/run/pf416-screen-home LC_ALL=C DISPLAY=:99 /pf416-capture "$1" "$2"
